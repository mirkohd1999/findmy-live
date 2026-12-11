from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import PERCENTAGE
from .entities import LiveEntity, register_entities

async def async_setup_entry(hass, entry, async_add_entities):
    register_entities(entry.runtime_data, async_add_entities, lambda c,k: Battery(c,k) if c.data[k].battery is not None else None)

class Battery(LiveEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = 'battery'
    def __init__(self, coordinator, key):
        super().__init__(coordinator,key,'battery')

    @property
    def native_value(self):
        return self.point.battery
