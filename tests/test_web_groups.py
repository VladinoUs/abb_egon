"""WEB group tests based on the observed ABB config and state protocol."""
import types
import unittest
import test_reconnect as fixture

CONFIG = '''<egon_data><elements>
<element id="2" type="SIG" name="HDO"/>
<element id="3" type="TEMP" name="Tank"/>
<element id="6" type="ACT" name="Gate"/>
<element id="12" type="SW" name="Pool light"/>
<element id="13" type="SW" name="Terrace light"/>
<element id="28" type="TEMP" name="Room"/>
</elements><groups>
<group id="1" enabled="yes"><element id="12"/><element id="13"/><element id="2"/></group>
<group id="7" enabled="yes"><element id="2"/><element id="3"/><element id="6"/><element id="12"/><element id="13"/><element id="empty"/></group>
<group id="8" enabled="no"/>
<group id="11" enabled="no"><element id="12"/><element id="13"/></group>
</groups></egon_data>'''
VALUES = {'2':'on', '3':'30.5', '6':'???', '12':'off', '13':'on', '28':'22.5'}
GROUPS = {'0':tuple(VALUES), '1':('12','13','2'), '7':('2','3','6','12','13'), '8':(), '11':('12','13')}

def xml(ids):
    return '<egon_data><element_states>' + ''.join(
        f'<element_state id="{i}" value="{VALUES[i]}"/>' for i in ids
    ) + '</element_states></egon_data>'

class WebGroupTests(unittest.IsolatedAsyncioTestCase):
    def make(self, selected=None, override=None):
        def handler(path, params):
            if override is not None:
                result = override(path, params)
                if result is not None:
                    return result
            if path == 'authorize.html': return 200, '1'
            if path == 'config.html': return 200, CONFIG
            return 200, xml(GROUPS[params['group']])
        session = fixture.Session(handler)
        client = fixture.api.ABBEgonClient('127.0.0.1',80,'user','test',session)
        entry = types.SimpleNamespace(entry_id='test', options={'selected_elements': selected} if selected is not None else {})
        coord = fixture.coordinator.ABBEgonDataUpdateCoordinator(None,client,entry)
        return session, client, coord

    def reads(self, session):
        return [q['group'] for path,q in session.calls if path == 'state.html']

    async def test_common_group_reads_only_group_7(self):
        s,c,co = self.make(['2','3','6','12','13'])
        result = await co._async_update_data()
        self.assertEqual(self.reads(s), ['7'])
        self.assertEqual(set(result['states']), {'2','3','6','12','13'})
        self.assertNotIn('empty', co.element_to_groups)
        self.assertEqual(co.element_to_groups['13'], {1,7,11})

    async def test_disabled_smaller_group_is_usable(self):
        s,c,co = self.make(['12','13'])
        result = await co._async_update_data()
        self.assertEqual(self.reads(s), ['11'])
        self.assertEqual(result['states'], {'12':'off','13':'on'})

    async def test_all_selection_reads_group_0(self):
        s,c,co = self.make([])
        result = await co._async_update_data()
        self.assertEqual(self.reads(s), ['0'])
        self.assertEqual(result['states'], VALUES)

    async def test_ungrouped_entity_uses_group_0(self):
        s,c,co = self.make(['13','28'])
        result = await co._async_update_data()
        self.assertEqual(self.reads(s), ['0'])
        self.assertEqual(result['states'], {'13':'on','28':'22.5'})

    async def test_disjoint_selection_uses_group_0(self):
        s,c,co = self.make(['2','28'])
        await co._async_update_data()
        self.assertEqual(self.reads(s), ['0'])

    async def test_incomplete_group_falls_back_to_group_0(self):
        s,c,co = self.make(['12','13'], lambda p,q: (200,xml(['12'])) if p=='state.html' and q['group']=='11' else None)
        result = await co._async_update_data()
        self.assertEqual(self.reads(s), ['11','0'])
        self.assertEqual(result['states'], {'12':'off','13':'on'})
        self.assertEqual(s.count('authorize.html'),1)

    async def test_malformed_group_falls_back_without_login(self):
        s,c,co = self.make(['12','13'], lambda p,q: (200,'bad xml') if p=='state.html' and q['group']=='11' else None)
        await co._async_update_data()
        self.assertEqual(self.reads(s), ['11','0'])
        self.assertEqual(s.count('authorize.html'),1)

    async def test_group_0_failure_can_fall_back_to_group_11(self):
        def override(p,q):
            if p=='state.html' and q['group'] in {'0','1','7'}:
                return 200, 'bad xml'
        s,c,co = self.make(override=override)
        result = await co._async_update_data()
        self.assertIn('11', self.reads(s))
        self.assertEqual(result['states'], {'12':'off','13':'on'})
        self.assertNotIn('28', result['states'])
        self.assertEqual(s.count('authorize.html'),1)

    async def test_full_response_does_not_invent_membership(self):
        s,c,co = self.make(['12','13'], lambda p,q: (200,xml(VALUES)) if p=='state.html' and q['group']=='11' else None)
        await co._async_update_data()
        self.assertEqual(co.element_to_groups['28'],set())
        self.assertEqual(co.element_to_groups['2'],{1,7})

    async def test_requested_element_uses_smallest_group(self):
        s,c,co = self.make(['2','3','12','13'])
        await co._async_update_data()
        await co.async_load_states(co.element_to_groups['13'], requested_ids={'13'})
        self.assertEqual(self.reads(s), ['7','11'])

    async def test_no_authorization_renews_without_other_groups(self):
        logins = 0
        def override(p,q):
            nonlocal logins
            if p=='authorize.html':
                logins += 1
                return 200,str(logins)
            if p=='state.html' and q['device']=='1':
                return 200,'No authorization.\r\n'
        s,c,co = self.make(['12','13'],override)
        result = await co._async_update_data()
        self.assertEqual(self.reads(s), ['11','11'])
        self.assertEqual(result['states'],{'12':'off','13':'on'})
        self.assertEqual(logins,2)

    async def test_config_session_expired_retries_once(self):
        logins=0
        def override(p,q):
            nonlocal logins
            if p=='authorize.html':
                logins+=1
                return 200,str(logins)
            if p=='config.html' and q['device']=='1':
                return 200,'No authorization.'
        s,c,co = self.make(['13'],override)
        await co._async_update_data()
        self.assertEqual(s.count('config.html'),2)
        self.assertEqual(logins,2)

    async def test_action_session_expired_is_not_replayed(self):
        s,c,co = self.make(override=lambda p,q: (200,'No authorization.') if p=='action.html' else None)
        with self.assertRaises(fixture.api.SessionExpired):
            await c.async_send_action('13','on')
        self.assertEqual(s.count('action.html'),1)
        self.assertIsNone(c.device)

    async def test_invalid_login_text_is_rejected(self):
        s,c,co = self.make(override=lambda p,q: (200,'No authorization.') if p=='authorize.html' else None)
        with self.assertRaises(fixture.ConfigEntryAuthFailed):
            await co._async_update_data()
        self.assertEqual(s.count('authorize.html'),1)
        self.assertEqual(s.count('state.html'),0)

if __name__ == '__main__': unittest.main()
