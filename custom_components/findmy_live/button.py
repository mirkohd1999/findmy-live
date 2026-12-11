from homeassistant.components.button import ButtonEntity
from .entities import LiveEntity, register_entities

async def async_setup_entry(hass, entry, async_add_entities):
    register_entities(entry.runtime_data, async_add_entities, lambda c,k: Ring(c,k) if c.data[k].sound else None)

class Ring(LiveEntity, ButtonEntity):
    _attr_translation_key = 'ring'
    _attr_icon = 'mdi:bell-ring-outline'
    def __init__(self, coordinator, key):
        super().__init__(coordinator,key,'ring')

    async def async_press(self):
        await self.coordinator.ring(self.key)
