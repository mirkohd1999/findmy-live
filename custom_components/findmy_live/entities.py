"""Shared entity identity and device registry metadata."""
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN

class LiveEntity(CoordinatorEntity):
    _attr_has_entity_name = True
    def __init__(self, coordinator, key, suffix):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f'{coordinator.entry.entry_id}:{key}:{suffix}'
        self.identity = f'{coordinator.entry.entry_id}:{key}'
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,self.identity)}, name=self.point.name, manufacturer='Apple' if not self.point.kind.startswith('Demo') else 'FindMy Live', model=self.point.kind)

    @property
    def point(self):
        return self.coordinator.data[self.key]

    @property
    def extra_state_attributes(self):
        return {'findmy_live_id': self.identity}


def register_entities(coordinator, async_add_entities, factory):
    known = set()
    def add():
        entities = []
        for key in coordinator.data:
            if key not in known:
                entity = factory(coordinator,key)
                if entity is not None:
                    entities.append(entity)
                    known.add(key)
        if entities:
            async_add_entities(entities)
    add()
    coordinator.entry.async_on_unload(coordinator.async_add_listener(add))
