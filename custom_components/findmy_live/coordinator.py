"""One serialized refresh per account, retaining last known positions."""
from datetime import timedelta
from dataclasses import replace
import logging
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .providers import AuthRequired
from .device_selection import selected_devices
from .airtag_runtime import reports, visible_tags

class LiveCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client):
        self.client, self.entry = client, entry
        self.selected = set(selected_devices(entry.data,entry.options))
        super().__init__(hass, logging.getLogger(__name__), name='FindMy Live',
                         config_entry=entry, update_interval=timedelta(seconds=max(30,min(1800,entry.options.get('interval',entry.data.get('interval',30))))))

    async def _async_update_data(self):
        try:
            incoming = await self.client.read()
        except AuthRequired as exc:
            raise ConfigEntryAuthFailed('Apple sign-in expired') from exc
        except Exception:
            raise UpdateFailed('Location provider unavailable') from None
        if self.selected:
            incoming = {k:v for k,v in incoming.items() if k in self.selected}
        incoming.update(visible_tags(self.entry.options.get('imported_airtags',{}), reports(self.hass,self.entry.entry_id)))
        result = dict(self.data or {})
        names = self.entry.options.get('device_names', self.entry.data.get('device_names', {}))
        for k, point in incoming.items():
            if names.get(k):
                point = replace(point, name=names[k])
            previous = result.get(k)
            if previous and previous.latitude is not None and (point.latitude is None or (previous.observed and (not point.observed or point.observed < previous.observed))):
                point = replace(point, latitude=previous.latitude,longitude=previous.longitude, accuracy=previous.accuracy, observed=previous.observed)
            result[k] = point
        return result

    async def ring(self,key):
        if key not in self.data or not self.data[key].sound:
            raise HomeAssistantError('Sound is not supported for this device')
        try:
            await self.client.ring(key)
        except Exception:
            raise HomeAssistantError('Apple did not accept the sound request') from None
