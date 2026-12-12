"""One HA binary sensor per configured device/radius pair."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .geofence import evaluate

# Poll only local HA state, never Apple, even if the source entry is unloaded.
SCAN_INTERVAL = timedelta(seconds=30)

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
    if entry.data['mode']=='geofences':
        async_add_entities([IndependentRadiusSensor(hass,entry,key,fence) for key,fence in fences.items()], True)
    else:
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


class IndependentRadiusSensor(BinarySensorEntity):
    """Read an existing FindMy tracker by stable registry identity."""
    _attr_device_class = BinarySensorDeviceClass.PRESENCE
    _attr_icon = 'mdi:map-marker-radius-outline'
    _attr_should_poll = True
    _attr_available = False

    def __init__(self,hass,entry,key,fence):
        self._source_hass = hass
        self.fence = dict(fence)
        self._attr_unique_id = f'{entry.entry_id}:radius:{key}'
        self._attr_name = fence['name']
        self._attr_is_on = None
        self._distance = None

    async def async_update(self):
        hass = self._source_hass
        identity = self.fence['device']
        registry = er.async_get(hass)
        entity_id = registry.async_get_entity_id('device_tracker',DOMAIN,identity+':location')
        state = hass.states.get(entity_id) if entity_id else None
        point = None
        max_age = 900
        if state and state.state not in (STATE_UNKNOWN,STATE_UNAVAILABLE) and state.attributes.get('findmy_live_id')==identity:
            attrs = state.attributes
            observed = attrs.get('findmy_live_observed')
            try:
                observed = datetime.fromisoformat(observed) if isinstance(observed,str) else None
            except ValueError:
                observed = None
            point = SimpleNamespace(latitude=attrs.get('latitude'),longitude=attrs.get('longitude'),observed=observed)
            registered = registry.async_get(entity_id)
            source = hass.config_entries.async_get_entry(registered.config_entry_id) if registered and registered.config_entry_id else None
            if source:
                interval = source.options.get('interval',source.data.get('interval',30))
                max_age = max(900,2*interval)
        inside,self._distance = evaluate(point,self.fence,max_age=max_age)
        self._attr_is_on = inside
        self._attr_available = inside is not None

    @property
    def extra_state_attributes(self):
        return {'radius_m':self.fence['radius'],
                'distance_m':round(self._distance,1) if self._distance is not None else None,
                'center_latitude':self.fence['latitude'],'center_longitude':self.fence['longitude']}
