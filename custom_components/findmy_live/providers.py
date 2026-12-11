"""Project-owned provider implementation; no third-party Apple libraries."""
from datetime import datetime, timezone
from typing import Protocol
from .model import Position, coordinates, number

class LocationProvider(Protocol):
    async def open(self) -> None: ...
    async def read(self) -> dict[str, Position]: ...
    async def close(self) -> None: ...

class AuthRequired(Exception):
    """Reserved for a future, independently implemented Apple provider."""

class Demo:
    def __init__(self, hass, data):
        pass
    async def open(self):
        pass
    async def read(self):
        now = datetime.now(timezone.utc)
        return {p.key: p for p in (
            Position('demo_phone','Demo iPhone','Demo',52.516,13.378,15,now,82),
            Position('demo_tag','Demo AirTag','Demo',52.521,13.413,45,now))}
    async def close(self):
        pass

def eligible(state):
    return state.entity_id.startswith('device_tracker.') and not state.attributes.get('findmy_live_id')

class Local:
    """Optional read-only adapter for already available HA GPS entities.
    Does not authenticate to Apple, download packages, or issue remote commands.
    """
    def __init__(self, hass, data):
        self.hass = hass
        self.sources = tuple(data['selected'])
    async def open(self):
        pass
    async def read(self):
        result = {}
        for key in self.sources:
            state = self.hass.states.get(key)
            if state is None or not eligible(state):
                continue
            attrs = state.attributes
            lat,lon = coordinates(attrs.get('latitude'), attrs.get('longitude'))
            if state.state in ('unknown','unavailable'):
                lat,lon = None,None
            battery = number(attrs.get('battery_level'), 0, 100)
            result[key] = Position(key,str(attrs.get('friendly_name') or key),'HA GPS',lat,lon,
                                   number(attrs.get('gps_accuracy'),0,1e7),
                                   state.last_updated if lat is not None else None,
                                   round(battery) if battery is not None else None)
        return result
    async def close(self):
        pass

def provider(hass,data):
    if data['mode'] == 'demo':
        return Demo(hass,data)
    if data['mode'] == 'local':
        return Local(hass,data)
    # Do not silently substitute another Apple implementation.
    raise ValueError('Direct Apple provider is not implemented in the native development branch')
