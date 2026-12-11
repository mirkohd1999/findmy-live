from homeassistant.components.device_tracker import TrackerEntity
from .entities import LiveEntity, register_entities

async def async_setup_entry(hass, entry, async_add_entities):
    register_entities(entry.runtime_data, async_add_entities, LiveTracker)

class LiveTracker(LiveEntity, TrackerEntity):
    _attr_name = None
    def __init__(self, coordinator, key):
        super().__init__(coordinator,key,'location')

    @property
    def latitude(self):
        return self.point.latitude

    @property
    def longitude(self):
        return self.point.longitude

    @property
    def location_accuracy(self):
        return round(self.point.accuracy or 0)

    @property
    def extra_state_attributes(self):
        return {**super().extra_state_attributes, 'findmy_live_kind':self.point.kind, 'findmy_live_name':self.point.name,
                'findmy_live_account':self.coordinator.entry.entry_id,
                'findmy_live_observed':self.point.observed.isoformat() if self.point.observed else None,
                'findmy_live_battery':self.point.battery, 'findmy_live_accuracy':self.point.accuracy,
                'findmy_live_sound':self.point.sound}
