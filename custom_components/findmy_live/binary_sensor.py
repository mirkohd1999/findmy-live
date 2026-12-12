"""One HA binary sensor per configured device/radius pair."""
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .geofence import evaluate


async def async_setup_entry(hass, entry, async_add_entities):
    fences = entry.options.get('geofences', {})
    prefix = f'{entry.entry_id}:radius:'
    registry = er.async_get(hass)
    # Delete only obsolete sensors explicitly removed from this entry.
    for registered in er.async_entries_for_config_entry(registry,entry.entry_id):
        if (registered.domain == 'binary_sensor' and registered.platform == DOMAIN
                and registered.unique_id.startswith(prefix)
                and registered.unique_id[len(prefix):] not in fences):
            registry.async_remove(registered.entity_id)
    async_add_entities([RadiusSensor(entry.runtime_data,key,fence) for key,fence in fences.items()])

class RadiusSensor(CoordinatorEntity, BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.PRESENCE
    _attr_icon = 'mdi:map-marker-radius-outline'

    def __init__(self,coordinator,key,fence):
        super().__init__(coordinator)
        self.fence = dict(fence)
        entry = coordinator.entry
        self._attr_unique_id = f'{entry.entry_id}:radius:{key}'
        self._attr_name = self.fence['name']
        device_key = self.fence['device']
        # A device may be temporarily absent during setup; its registry identity is stable.
        point = (coordinator.data or {}).get(device_key)
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,f'{entry.entry_id}:{device_key}')},
            name=point.name if point else self.fence.get('device_name','FindMy Live'),
            manufacturer='FindMy Live' if point and point.kind.startswith('Demo') else 'Apple',
            model=point.kind if point else None)

    def _value(self):
        if not self.coordinator.last_update_success:
            return None,None
        point = (self.coordinator.data or {}).get(self.fence['device'])
        interval = self.coordinator.update_interval
        max_age = max(900,2*interval.total_seconds()) if interval else 900
        return evaluate(point,self.fence,max_age=max_age)

    @property
    def available(self):
        return super().available and self._value()[0] is not None

    @property
    def is_on(self):
        return self._value()[0]

    @property
    def extra_state_attributes(self):
        _,distance = self._value()
        return {'radius_m':self.fence['radius'],
                'distance_m':round(distance,1) if distance is not None else None,
                'center_latitude':self.fence['latitude'],'center_longitude':self.fence['longitude']}
