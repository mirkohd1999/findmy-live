"""Regression: saving radius options adds/removes only the radius entities."""
import importlib
import pathlib
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, AsyncMock

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'custom_components/findmy_live'

def load_platform():
    class BinarySensorEntity:
        hass = None
        entity_id = None
        async def async_remove(self, **kwargs):
            self.removed = True
        def async_write_ha_state(self):
            self.written = True
    class CoordinatorEntity:
        def __init__(self, coordinator):
            self.coordinator = coordinator
        @property
        def available(self):
            return self.coordinator.last_update_success
    registry = types.SimpleNamespace(async_get=lambda hass: hass.registry,
        async_entries_for_config_entry=lambda registry, entry_id: list(registry.entries))
    def module(name, **attrs):
        result = types.ModuleType(name)
        result.__dict__.update(attrs)
        return result
    pkg = module('radius_live_test_package', __path__=[str(ROOT)])
    fake = {
        pkg.__name__: pkg,
        'homeassistant': module('homeassistant', __path__=[]),
        'homeassistant.components': module('homeassistant.components', __path__=[]),
        'homeassistant.components.binary_sensor': module('homeassistant.components.binary_sensor',
            BinarySensorEntity=BinarySensorEntity, BinarySensorDeviceClass=types.SimpleNamespace(PRESENCE='presence')),
        'homeassistant.helpers': module('homeassistant.helpers', __path__=[], entity_registry=registry),
        'homeassistant.helpers.entity_registry': module('homeassistant.helpers.entity_registry', **vars(registry)),
        'homeassistant.helpers.update_coordinator': module('homeassistant.helpers.update_coordinator', CoordinatorEntity=CoordinatorEntity),
        'homeassistant.helpers.device_registry': module('homeassistant.helpers.device_registry', DeviceInfo=dict),
        'homeassistant.const': module('homeassistant.const', STATE_UNAVAILABLE='unavailable', STATE_UNKNOWN='unknown'),
    }
    with patch.dict(sys.modules, fake):
        return importlib.import_module(pkg.__name__+'.binary_sensor')

class LiveRadiusTests(unittest.IsolatedAsyncioTestCase):
    async def test_add_edit_delete_without_account_reload(self):
        platform = load_platform()
        entries = []
        registry = types.SimpleNamespace(entries=entries,
            async_get_entity_id=lambda *args: None,
            async_get=lambda entity_id: None,
            async_remove=lambda entity_id: entries.__setitem__(slice(None),[e for e in entries if e.entity_id!=entity_id]))
        hass = types.SimpleNamespace(registry=registry)
        listeners=[]
        entry = types.SimpleNamespace(entry_id='account', data={'mode':'cloud'}, options={},
            add_update_listener=lambda cb: (listeners.append(cb) or (lambda: None)),
            async_on_unload=lambda cb: None)
        def point(name,lon):
            return types.SimpleNamespace(name=name,kind='iPhone',latitude=0,longitude=lon,
                observed=datetime.now(timezone.utc))
        client=types.SimpleNamespace(read=AsyncMock(),close=AsyncMock())
        coordinator=types.SimpleNamespace(entry=entry,client=client,last_update_success=True,
            update_interval=timedelta(seconds=30),data={'one':point('One',0),'two':point('Two',0.01)})
        entry.runtime_data=coordinator
        added=[]
        def add(sensors,*args):
            for sensor in sensors:
                sensor.hass=hass
                sensor.entity_id='binary_sensor.'+str(len(added))
                added.append(sensor)
                entries.append(types.SimpleNamespace(domain='binary_sensor',platform='findmy_live',
                    unique_id=sensor._attr_unique_id,entity_id=sensor.entity_id))
        await platform.async_setup_entry(hass,entry,add)
        self.assertEqual(len(added),0)
        fence={'name':'Home','device':'one','device_name':'One','latitude':0,'longitude':0,'radius':200}
        entry.options={'geofences':{'a':fence,'b':{**fence,'device':'two','device_name':'Two'}}}
        await listeners[0](hass,entry)
        self.assertEqual(len(added),2)
        self.assertTrue(added[0].is_on)
        self.assertFalse(added[1].is_on)
        first_id=added[0]._attr_unique_id
        entry.options={'geofences':{'a':{**fence,'radius':500}}}
        await listeners[0](hass,entry)
        self.assertEqual(len(added),2)
        self.assertEqual(added[0]._attr_unique_id,first_id)
        self.assertEqual(added[0].extra_state_attributes['radius_m'],500)
        self.assertTrue(added[1].removed)
        self.assertEqual(len(entries),1)
        self.assertIs(entry.runtime_data,coordinator)
        client.read.assert_not_awaited()
        client.close.assert_not_awaited()
