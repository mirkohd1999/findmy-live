import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).resolve().parents[1] / 'custom_components/findmy_live/dashboard_resources.py'
spec = importlib.util.spec_from_file_location('dashboard_resources', path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

URL = m.CARD_PATH + '?v=0.3.0.dev15'

class Collection:
    def __init__(self, items):
        self.loaded = False
        self.items = items
        self.writes = 0

    async def async_get_info(self):
        self.loaded = True
        return {'resources': len(self.items)}

    def async_items(self):
        assert self.loaded
        return self.items

    async def async_create_item(self, data):
        assert self.loaded
        self.writes += 1
        self.items.append({'id':'new', 'url':data['url'], 'type':data['res_type']})

    async def async_update_item(self, key, data):
        assert self.loaded
        self.writes += 1
        for item in self.items:
            if item['id'] == key:
                item.update(url=data['url'], type=data['res_type'])

class RegistrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_install_and_repeat(self):
        other = {'id':'other','url':'/local/other.js','type':'module'}
        collection = Collection([other.copy()])
        self.assertTrue(await m.register_resource(collection, URL))
        self.assertTrue(await m.register_resource(collection, URL))
        self.assertEqual(collection.writes, 1)
        self.assertEqual(collection.items[0], other)
        self.assertEqual(len(collection.items), 2)

    async def test_upgrade(self):
        collection = Collection([{'id':'existing','url':m.CARD_PATH+'?v=old','type':'js'}])
        self.assertTrue(await m.register_resource(collection, URL))
        self.assertEqual(collection.items, [{'id':'existing','url':URL,'type':'module'}])

    async def test_yaml_not_modified(self):
        self.assertFalse(await m.register_resource(object(), URL))

    def test_external_url_not_owned(self):
        self.assertFalse(m.is_own_resource({'url':'https://example.com'+m.CARD_PATH}))
        self.assertFalse(m.is_own_resource({'url':'http://['}))
