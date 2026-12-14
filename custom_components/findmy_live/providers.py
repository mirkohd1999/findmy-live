"""Project-owned provider implementation; no third-party Apple libraries."""
from typing import Protocol
from .model import Position, coordinates, number, cloud_position
from .apple_web import WebSession, SessionExpired
from .demo_locations import demo_positions
import asyncio
from time import monotonic
from .polling_safety import security_failure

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
        return demo_positions()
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

class Apple:
    def __init__(self,hass,data):
        self.hass=hass
        self.session=None
        self.lock=asyncio.Lock()
        self._cached=None
        self._last_request=None
        self._last_location=None
        self._retry_after=0
        self._failures=0
        self._blocked=False

    async def run(self,func,*args):
        async with self.lock:
            return await self.hass.async_add_executor_job(func,*args)

    async def open(self):
        # TLS initialization can load certificate files; keep it off HA's event loop.
        self.session=await self.hass.async_add_executor_job(WebSession)

    async def sign_in(self,email,password,family):
        return await self.run(self.session.sign_in,email,password,family)

    async def code(self,code):
        await self.run(self.session.verify,code)

    async def resend(self):
        await self.run(self.session.request_code)

    async def read(self, locate=True):
        # Serialize the decision and network operation, not just the HTTP call.
        async with self.lock:
            if self._blocked or self.session is None:
                raise AuthRequired()
            now=monotonic()
            if now < self._retry_after:
                raise RuntimeError('Apple request cooldown')
            if self._cached is not None and self._last_request is not None:
                if now-self._last_request < 300:
                    return dict(self._cached)
            try:
                devices=await self.hass.async_add_executor_job(self.session.locations,locate)
                result={item['id']:cloud_position(item['id'],item,item.get('location') if isinstance(item.get('location'),dict) else None) for item in devices}
            except Exception as exc:
                if security_failure(exc):
                    self._blocked=True
                    raise AuthRequired() from exc
                self._failures+=1
                self._retry_after=monotonic()+(300,900,1800,3600)[min(self._failures-1,3)]
                raise
            self._last_request=monotonic()
            if locate:
                self._last_location=self._last_request
            self._cached=result
            self._failures=0
            self._retry_after=0
            return dict(result)

    async def ring(self,key):
        async with self.lock:
            if self._blocked or self.session is None:
                raise AuthRequired()
            if monotonic()<self._retry_after:
                raise RuntimeError('Apple request cooldown')
            try:
                await self.hass.async_add_executor_job(self.session.ring,key)
            except Exception as exc:
                if security_failure(exc):
                    self._blocked=True
                raise

    async def close(self):
        async with self.lock:
            if self.session is not None:
                session,self.session=self.session,None
                await self.hass.async_add_executor_job(session.close)
            self._cached=None
            self._blocked=True

class ImportedAirTag:
    """Last imported report only; no fabricated live location or network polling."""
    def __init__(self,point):
        self.point=point

    async def open(self):
        pass

    async def read(self):
        return {self.point.key:self.point}

    async def close(self):
        pass

def runtime_clients(hass):
    return hass.data.setdefault('findmy_live_native_clients',{})

async def remove_client(hass,storage_id,expected=None):
    cache=runtime_clients(hass)
    if expected is not None and cache.get(storage_id) is not expected:
        return
    old=cache.pop(storage_id,None)
    if old:
        await old.close()

def provider(hass,data):
    if data['mode'] == 'demo':
        return Demo(hass,data)
    if data['mode'] == 'local':
        return Local(hass,data)
    if data['mode'] == 'apple':
        return Apple(hass,data)
    raise ValueError('Unknown provider')
