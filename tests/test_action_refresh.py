"""Targeted post-command reads, cache freshness and regular polling isolation."""
import asyncio
import importlib
import sys
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

import test_web_groups as groups
import test_reconnect as fixture
import test_switch_light_states as entity_fixture

m = entity_fixture.module
with patch.dict(sys.modules, {
    "homeassistant": m("homeassistant"),
    "homeassistant.components": m("homeassistant.components"),
    "homeassistant.components.number": m("homeassistant.components.number", NumberEntity=type("NumberEntity", (), {})),
    "homeassistant.components.cover": m("homeassistant.components.cover", CoverEntity=type("CoverEntity", (), {}),
        CoverDeviceClass=types.SimpleNamespace(SHUTTER="shutter"),
        CoverEntityFeature=types.SimpleNamespace(OPEN=1,CLOSE=2,STOP=4)),
    "homeassistant.config_entries": m("homeassistant.config_entries", ConfigEntry=object),
    "homeassistant.const": m("homeassistant.const", UnitOfTemperature=types.SimpleNamespace(CELSIUS="°C"),
        Platform=types.SimpleNamespace(**{x:x.lower() for x in ("SENSOR","SWITCH","LIGHT","COVER","NUMBER","BUTTON")})),
    "homeassistant.core": m("homeassistant.core", HomeAssistant=object),
    "homeassistant.helpers": m("homeassistant.helpers"),
    "homeassistant.helpers.entity_platform": m("homeassistant.helpers.entity_platform", AddEntitiesCallback=object),
    "homeassistant.helpers.update_coordinator": m("homeassistant.helpers.update_coordinator", CoordinatorEntity=entity_fixture.CoordinatorEntity),
    "_egon_action_test": m("_egon_action_test", __path__=[str(entity_fixture.PKG)]),
}):
    number = importlib.import_module("_egon_action_test.number")
    cover = importlib.import_module("_egon_action_test.cover")


class ActionRefreshTests(unittest.IsolatedAsyncioTestCase):
    async def make(self, selected=None, override=None):
        factory = groups.WebGroupTests()
        session, client, coord = factory.make(selected, override)
        coord.data = await coord._async_update_data()
        coord.last_update_success = True
        coord.async_update_listeners = Mock()
        coord.async_set_updated_data = Mock(side_effect=AssertionError("must not reset regular poll"))
        coord.async_request_refresh = AsyncMock(side_effect=AssertionError("must not request full HA refresh"))
        return session, client, coord

    @staticmethod
    def reads(session):
        return [q['group'] for path, q in session.calls if path == 'state.html']

    async def test_switch_refresh_uses_smallest_group_and_keeps_other_states(self):
        session, client, coord = await self.make(['2','3','12','13'])
        coord.data['states']['12'] = 'on'
        self.assertTrue(await coord.async_refresh_element('13'))
        self.assertEqual(self.reads(session), ['7','11'])
        self.assertEqual(coord.data['states'], {'2':'on','3':'30.5','12':'on','13':'on'})
        coord.async_update_listeners.assert_called_once()
        coord.async_set_updated_data.assert_not_called()
        coord.async_request_refresh.assert_not_called()

    async def test_all_selection_still_uses_small_group_for_command(self):
        session, client, coord = await self.make()
        self.assertTrue(await coord.async_refresh_element('13'))
        self.assertEqual(self.reads(session), ['0','11'])

    async def test_ungrouped_target_reads_group_zero(self):
        session, client, coord = await self.make()
        self.assertTrue(await coord.async_refresh_element('28'))
        self.assertEqual(self.reads(session), ['0','0'])
        coord.async_request_refresh.assert_not_called()

    async def test_incomplete_group_falls_back_to_full_read(self):
        session, client, coord = await self.make(['2','3','12','13'],
            lambda p,q: (200, groups.xml(['12'])) if p=='state.html' and q['group']=='11' else None)
        self.assertTrue(await coord.async_refresh_element('13'))
        self.assertEqual(self.reads(session), ['7','11','0'])

    async def test_failed_partial_read_invalidates_only_target(self):
        session, client, coord = await self.make(['2','3','12','13'])
        coord.async_load_states = AsyncMock(side_effect=fixture.api.ConnectionLost('offline'))
        self.assertFalse(await coord.async_refresh_element('13'))
        self.assertNotIn('13', coord.data['states'])
        self.assertEqual(coord.data['states']['3'], '30.5')
        self.assertTrue(coord.last_update_success)
        coord.async_update_listeners.assert_called_once()
        coord.async_request_refresh.assert_not_called()

    async def test_partial_read_does_not_mark_entire_hub_recovered(self):
        session, client, coord = await self.make(['2','3','12','13'])
        coord.last_update_success = False
        self.assertTrue(await coord.async_refresh_element('13'))
        self.assertFalse(coord.last_update_success)
        coord.async_set_updated_data.assert_not_called()

    async def test_read_serialization_does_not_block_command(self):
        session, client, coord = await self.make(['2','3','12','13'],
            lambda p,q: (200, 'OK') if p=='action.html' else None)
        started, release = asyncio.Event(), asyncio.Event()
        original = coord.async_load_states
        async def hold_poll(group_ids, requested_ids=None):
            if requested_ids is None:
                started.set()
                await release.wait()
            return await original(group_ids, requested_ids)
        coord.async_load_states = hold_poll
        async def regular():
            coord.data = await coord._async_update_data()
        poll = asyncio.create_task(regular())
        await started.wait()
        try:
            await asyncio.wait_for(client.async_send_action('13','on'), 1)
            refresh = asyncio.create_task(coord.async_refresh_element('13'))
            await asyncio.sleep(0)
            self.assertFalse(refresh.done())
            self.assertEqual(self.reads(session), ['7'])
        finally:
            release.set()
            await poll
        self.assertTrue(await refresh)
        self.assertEqual(self.reads(session), ['7','7','11'])
        self.assertEqual(session.count('action.html'), 1)

    async def test_auth_recovery_retries_read_not_command(self):
        expired = False
        logins = 0
        def override(p,q):
            nonlocal logins
            if p=='authorize.html':
                logins += 1
                return 200, str(logins)
            if p=='action.html': return 200, 'OK'
            if p=='state.html' and expired and q['device']=='1': return 200,'No authorization.'
        session, client, coord = await self.make(['2','3','12','13'],override)
        await client.async_send_action('13','on')
        expired = True
        self.assertTrue(await coord.async_refresh_element('13'))
        self.assertEqual(self.reads(session), ['7','11','11'])
        self.assertEqual(session.count('action.html'),1)
        self.assertEqual(logins,2)


class CommandEntityTests(unittest.IsolatedAsyncioTestCase):
    def make(self, cls, value):
        entity = entity_fixture.SwitchLightStateTests().make(cls,value)
        entity.async_write_ha_state = Mock()
        entity.coordinator.api = Mock(async_send_action=AsyncMock())
        entity.coordinator.async_refresh_element = AsyncMock()
        return entity

    async def test_switch_never_confirms_old_cache_and_displays_fresh_result(self):
        entity = self.make(entity_fixture.switch.ABBSwitch, 'on')
        async def read(id):
            # Old cache matches command but is not a new reading.
            entity._handle_coordinator_update()
            self.assertIs(entity._optimistic_is_on,True)
            entity.coordinator.data['states'][id] = 'off'
            entity._handle_coordinator_update()
            return True
        entity.coordinator.async_refresh_element.side_effect = read
        await entity.async_turn_on()
        entity.coordinator.api.async_send_action.assert_awaited_once_with('1','on')
        entity.coordinator.async_refresh_element.assert_awaited_once_with('1')
        self.assertIsNone(entity._optimistic_is_on)
        self.assertFalse(entity.is_on)

    async def test_switch_rejected_action_not_replayed(self):
        entity = self.make(entity_fixture.switch.ABBSwitch, 'off')
        entity.coordinator.api.async_send_action.side_effect = fixture.api.SessionExpired('expired')
        with self.assertRaises(fixture.api.SessionExpired): await entity.async_turn_on()
        entity.coordinator.api.async_send_action.assert_awaited_once()
        entity.coordinator.async_refresh_element.assert_not_awaited()
        self.assertIsNone(entity._optimistic_is_on)
        self.assertFalse(entity.is_on)

    async def test_dimmer_displays_new_brightness_not_optimistic(self):
        entity = self.make(entity_fixture.light.ABBLight,'100')
        async def read(id):
            entity.coordinator.data['states'][id]='50'
            entity._handle_coordinator_update()
            return True
        entity.coordinator.async_refresh_element.side_effect=read
        await entity.async_turn_on(brightness=200)
        entity.coordinator.async_refresh_element.assert_awaited_once_with('1')
        self.assertEqual(entity.brightness,128)
        self.assertIsNone(entity._optimistic_brightness)

    async def test_older_command_cannot_clear_newer_optimism(self):
        entity = self.make(entity_fixture.switch.ABBSwitch,'off')
        first_started, first_done, second_started, second_done = [asyncio.Event() for _ in range(4)]
        count=0
        async def read(id):
            nonlocal count
            count+=1
            if count==1:
                first_started.set(); await first_done.wait()
                entity.coordinator.data['states'][id]='on'
            else:
                second_started.set(); await second_done.wait()
                entity.coordinator.data['states'][id]='off'
            entity._handle_coordinator_update()
            return True
        entity.coordinator.async_refresh_element.side_effect=read
        first=asyncio.create_task(entity.async_turn_on()); await first_started.wait()
        second=asyncio.create_task(entity.async_turn_off()); await second_started.wait()
        first_done.set(); await first
        self.assertIs(entity._optimistic_is_on,False)
        second_done.set(); await second
        self.assertIsNone(entity._optimistic_is_on)
        self.assertFalse(entity.is_on)

    async def test_number_uses_targeted_read_and_fresh_value(self):
        entity = self.make(number.ABBNumber, '23')
        async def read(id):
            entity._handle_coordinator_update()
            self.assertEqual(entity.native_value, 24)
            entity.coordinator.data['states'][id] = '23.5'
            return True
        entity.coordinator.async_refresh_element.side_effect=read
        await entity.async_set_native_value(24)
        entity.coordinator.api.async_send_action.assert_awaited_once_with('1','24')
        entity.coordinator.async_refresh_element.assert_awaited_once_with('1')
        self.assertEqual(entity.native_value,23.5)

    async def test_cover_direction_and_stop_use_targeted_read(self):
        coord=types.SimpleNamespace(data={'states':{'1':'upstop'}}, last_update_success=True,
            api=Mock(async_send_action=AsyncMock()), async_refresh_element=AsyncMock())
        entity=cover.ABBEgonCover(coord,types.SimpleNamespace(entry_id='test'),{'id':'1'})
        entity.async_write_ha_state=Mock()
        async def read(id):
            coord.data['states'][id] = 'downrun' if coord.api.async_send_action.await_count==1 else 'downstop'
            return True
        coord.async_refresh_element.side_effect=read
        await entity.async_close_cover()
        self.assertTrue(entity.is_closing)
        await entity.async_stop_cover()
        self.assertTrue(entity.is_closed)
        self.assertEqual([x.args for x in coord.api.async_send_action.await_args_list],[('1','DOWN'),('1','DOWN')])
        self.assertEqual(coord.async_refresh_element.await_count,2)

if __name__ == '__main__': unittest.main()
