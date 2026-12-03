"""Standalone reconnect tests; no Home Assistant runtime needed.

Uses the real API and coordinator with a minimal HA coordinator stub and
scripted HTTP responses. Run: python -m unittest discover -s tests -v
"""
import asyncio
import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

import aiohttp

ROOT = Path(__file__).resolve().parents[1]
# In the download bundle and in the repository the directory layout is identical.
PKG = ROOT / 'custom_components' / 'abb_egon'

class UpdateFailed(Exception):
    pass

class ConfigEntryAuthFailed(Exception):
    pass

class DataUpdateCoordinator:
    def __init__(self, *args, **kwargs):
        pass


def module(name, **kwargs):
    m = types.ModuleType(name)
    m.__dict__.update(kwargs)
    return m

with patch.dict(sys.modules, {
    'homeassistant': module('homeassistant'),
    'homeassistant.exceptions': module('homeassistant.exceptions', ConfigEntryAuthFailed=ConfigEntryAuthFailed),
    'homeassistant.helpers': module('homeassistant.helpers'),
    'homeassistant.helpers.update_coordinator': module('homeassistant.helpers.update_coordinator', DataUpdateCoordinator=DataUpdateCoordinator, UpdateFailed=UpdateFailed),
    'homeassistant.const': module('homeassistant.const', Platform=types.SimpleNamespace(**{x:x.lower() for x in ('SENSOR','SWITCH','LIGHT','COVER','NUMBER','BUTTON')})),
    '_egon_test': module('_egon_test', __path__=[str(PKG)]),
}):
    api = importlib.import_module('_egon_test.api')
    coordinator = importlib.import_module('_egon_test.coordinator')

GOOD = '<root><element id="1" value="21.5"/><element id="2" value="???"/></root>'
BAD = 'x' * 17  # Synthetic malformed reply, NOT the unknown real ABB error text.

class Response:
    def __init__(self, status, body):
        self.status, self.body = status, body
    async def __aenter__(self): return self
    async def __aexit__(self, *args): pass
    async def text(self, **kwargs): return self.body
    def raise_for_status(self):
        if self.status >= 400:
            raise aiohttp.ClientResponseError(None, (), status=self.status)

class Session:
    def __init__(self, handler):
        self.handler, self.calls = handler, []
    def get(self, url, **kwargs):
        from urllib.parse import urlsplit, parse_qs
        u = urlsplit(url)
        path = u.path.lstrip('/')
        params = {k:v[0] for k,v in parse_qs(u.query).items()}
        self.calls.append((path, params))
        return Response(*self.handler(path, params))
    def count(self, path): return sum(p == path for p, _ in self.calls)

class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    def make(self, handler, selected=None):
        sess = Session(handler)
        client = api.ABBEgonClient('127.0.0.1', 80, 'user', 'test', sess)
        entry = types.SimpleNamespace(entry_id='test', options={'selected_elements': selected} if selected else {})
        co = coordinator.ABBEgonDataUpdateCoordinator(None, client, entry)
        co.config_loaded = True
        co.elements = [{'id':'1','type':'TEMP'}, {'id':'2','type':'ACT'}]
        co.groups = {1,2}
        co.element_to_groups = {'1':{1}, '2':{2}}
        return sess, client, co

    async def test_malformed_all_groups_renews_and_restores(self):
        count = 0
        def handler(p, q):
            nonlocal count
            if p == 'authorize.html':
                count += 1
                return 200, f'device={count}'
            return 200, BAD if q['device']=='1' else GOOD
        s,c,co = self.make(handler)
        result = await co._async_update_data()
        self.assertEqual(result['states']['1'], '21.5')
        self.assertEqual(s.count('authorize.html'), 2)
        self.assertEqual(s.count('state.html'), 4)
        self.assertEqual(c.device, '2')
        self.assertEqual(len(result['elements']), 2)

    async def test_eight_group_outage_after_successful_poll(self):
        expired = False
        count = 0
        def handler(p, q):
            nonlocal count
            if p == 'authorize.html':
                count += 1
                return 200, str(count)
            return 200, BAD if expired and q['device']=='1' else GOOD
        s,c,co = self.make(handler, ['1'])
        co.groups = set(range(1, 9))
        await co._async_update_data()
        expired = True
        result = await co._async_update_data()
        self.assertEqual(result['states'], {'1':'21.5'})
        self.assertEqual(s.count('state.html'), 11)  # 1 healthy, 9 failed, 1 recovered
        self.assertEqual(s.count('authorize.html'), 2)

    async def test_poll_does_not_block_manual_action(self):
        s,c,co = self.make(lambda p,q: (200,'1') if p=='authorize.html' else (200,GOOD))
        await c.async_authorize()
        started, release = asyncio.Event(), asyncio.Event()
        original = c._async_http_get
        async def delayed(path, params=None):
            if path == 'state.html':
                started.set()
                await release.wait()
            return await original(path, params)
        c._async_http_get = delayed
        poll = asyncio.create_task(c.async_get_all_states())
        try:
            await started.wait()
            await asyncio.wait_for(c.async_send_action('2','press'), 1)
            self.assertEqual(s.count('action.html'), 1)
        finally:
            release.set()
            await poll

    async def test_group11_fallback_does_not_relogin(self):
        s,c,co = self.make(lambda p,q: (200,'device=1') if p=='authorize.html' else (200,BAD if q['group']=='11' else GOOD))
        self.assertEqual((await co._async_update_data())['states']['1'], '21.5')
        self.assertEqual(s.count('authorize.html'), 1)

    async def test_unknown_values_do_not_relogin(self):
        s,c,co = self.make(lambda p,q: (200,'1') if p=='authorize.html' else (200,GOOD.replace('21.5','???')))
        self.assertEqual((await co._async_update_data())['states']['1'], '???')
        self.assertEqual(s.count('authorize.html'), 1)

    async def test_persistent_malformed_bounded(self):
        s,c,co = self.make(lambda p,q: (200,'1') if p=='authorize.html' else (200,BAD))
        with self.assertRaises(UpdateFailed): await co._async_update_data()
        self.assertEqual(s.count('authorize.html'), 2)
        self.assertEqual(s.count('state.html'), 6)
        self.assertIsNone(c.device)

    async def test_http_rejected_session_reauth(self):
        count = 0
        def handler(p,q):
            nonlocal count
            if p=='authorize.html':
                count+=1
                return 200, str(count)
            return (403,'') if q['device']=='1' else (200,GOOD)
        s,c,co = self.make(handler)
        self.assertEqual((await co._async_update_data())['states']['1'],'21.5')
        self.assertEqual(s.count('state.html'), 2)

    async def test_wrong_credentials_not_retried(self):
        s,c,co = self.make(lambda p,q: (401,''))
        with self.assertRaises(ConfigEntryAuthFailed): await co._async_update_data()
        self.assertEqual(s.count('authorize.html'), 1)
        self.assertEqual(s.count('state.html'), 0)

    async def test_network_loss_renews_next_cycle(self):
        offline = False
        def handler(p,q):
            if offline: raise aiohttp.ClientConnectionError('offline')
            return (200,'1') if p=='authorize.html' else (200,GOOD)
        s,c,co = self.make(handler)
        await co._async_update_data()
        offline = True
        with self.assertRaises(UpdateFailed): await co._async_update_data()
        self.assertIsNone(c.device)
        self.assertEqual(s.count('authorize.html'),1)
        offline = False
        self.assertEqual((await co._async_update_data())['states']['1'],'21.5')
        self.assertEqual(s.count('authorize.html'),2)

    async def test_action_not_replayed(self):
        s,c,co = self.make(lambda p,q: (200,'1') if p=='authorize.html' else (403,''))
        with self.assertRaises(api.SessionExpired): await c.async_send_action('2','press')
        self.assertEqual(s.count('action.html'),1)
        self.assertIsNone(c.device)

    async def test_concurrent_login_shared(self):
        s,c,co = self.make(lambda p,q: (200,'1') if p=='authorize.html' else (200,GOOD))
        await asyncio.gather(c.async_authorize(), c.async_authorize(), c.async_get_all_states())
        self.assertEqual(s.count('authorize.html'),1)

    async def test_selected_stateless_valid_response(self):
        s,c,co = self.make(lambda p,q: (200,'1') if p=='authorize.html' else (200,'<root/>'), ['2'])
        self.assertEqual((await co._async_update_data())['states'],{})
        self.assertEqual(s.count('authorize.html'),1)

    async def test_reused_id_generation_protects_new_login(self):
        s,c,co = self.make(lambda p,q: (200,'1'))
        await c.async_authorize()
        old = c.session_generation
        await c.async_invalidate_session(old)
        await c.async_authorize()
        await c.async_invalidate_session(old)
        self.assertEqual(c.device,'1')
        self.assertEqual(s.count('authorize.html'),2)

if __name__ == '__main__': unittest.main()
