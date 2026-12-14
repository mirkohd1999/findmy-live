"""One serialized refresh per account, retaining last known positions."""
from datetime import timedelta
from time import monotonic
from dataclasses import replace
import logging
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .providers import AuthRequired
from .polling_safety import intervals, security_failure, pause
from .device_selection import selected_devices
from .airtag_runtime import reports, visible_tags

class LiveCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client):
        self.client, self.entry = client, entry
        self.selected = set(selected_devices(entry.data,entry.options))
        self._last_gps = None
        self._last_battery = None
        self._failures = 0
        self._retry_after = 0
        super().__init__(hass, logging.getLogger(__name__), name='FindMy Live',
                         config_entry=entry, update_interval=timedelta(seconds=min(self.intervals())))

    def intervals(self):
        return intervals(self.entry)

    async def _async_update_data(self):
        if self.entry.data.get('security_paused'):
            raise ConfigEntryAuthFailed('Apple requests paused; manual sign-in required')
        now = monotonic()
        if now < self._retry_after:
            raise UpdateFailed('Apple-Abfrage vorübergehend pausiert')
        gps_interval, battery_interval = self.intervals()
        gps_due = self._last_gps is None or now - self._last_gps >= gps_interval
        battery_due = self._last_battery is None or now - self._last_battery >= battery_interval
        cloud = self.entry.data.get('mode') in ('cloud','apple')
        if not cloud and self.entry.data.get('mode') == 'airtag':
            battery_due = False
        if not gps_due and not battery_due and self.last_update_success and self.entry.data.get('mode') != 'airtag_import':
            return dict(self.data or {})
        try:
            if cloud:
                incoming = await self.client.read(locate=gps_due)
            else:
                incoming = await self.client.read()
        except Exception as exc:
            if security_failure(exc):
                pause(self.hass,self.entry)
                raise ConfigEntryAuthFailed('Apple requests paused; manual sign-in required') from None
            self._failures += 1
            self._retry_after = monotonic() + (300,900,1800,3600)[min(self._failures-1,3)]
            raise UpdateFailed('Location provider unavailable') from None
        self._failures = 0
        self._retry_after = 0
        if self.selected:
            incoming = {k:v for k,v in incoming.items() if k in self.selected}
        incoming.update(visible_tags(self.entry.options.get('imported_airtags',{}), reports(self.hass,self.entry.entry_id)))
        result = dict(self.data or {})
        if gps_due:
            self._last_gps = getattr(self.client,'_last_location',None) if cloud else monotonic()
        if battery_due:
            self._last_battery = monotonic()
        names = self.entry.options.get('device_names', self.entry.data.get('device_names', {}))
        for k, point in incoming.items():
            if names.get(k):
                point = replace(point, name=names[k])
            previous = result.get(k)
            if previous is not None:
                if not gps_due and self.entry.data.get('mode') != 'airtag_import' and not k.startswith('imported_airtag_'):
                    point = replace(point, latitude=previous.latitude,
                                    longitude=previous.longitude,
                                    accuracy=previous.accuracy, observed=previous.observed)
                if not battery_due:
                    point = replace(point, battery=previous.battery)
            if previous and previous.latitude is not None and (point.latitude is None or (previous.observed and (not point.observed or point.observed < previous.observed))):
                point = replace(point, latitude=previous.latitude,longitude=previous.longitude, accuracy=previous.accuracy, observed=previous.observed)
            result[k] = point
        return result

    async def ring(self,key):
        if self.entry.data.get('security_paused'):
            raise HomeAssistantError('Apple-Abfragen pausiert')
        if key not in self.data or not self.data[key].sound:
            raise HomeAssistantError('Sound is not supported for this device')
        try:
            await self.client.ring(key)
        except Exception as exc:
            if security_failure(exc):
                pause(self.hass,self.entry)
            raise HomeAssistantError('Apple did not accept the sound request') from None
