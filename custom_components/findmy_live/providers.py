"""Provider adapters. No iCloud3 dependency. No credentials in logs."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from functools import partial
from .model import Position, cloud_position, coordinates, number, timestamp
from .privacy import without_passwords


class AuthRequired(Exception):
    pass


class CodeDeliveryFailed(Exception):
    pass


class Cloud:
    def __init__(self, hass, data):
        self.hass, self.data = hass, data
        self.api = None
        self.lock = asyncio.Lock()

    async def run(self, fn, *args):
        async with self.lock:
            return await self.hass.async_add_executor_job(fn, *args)

    def _open(self):
        from pyicloud import PyiCloudService
        path = Path(self.hass.config.path('.storage', 'findmy_live', self.data['storage_id']))
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.api = PyiCloudService(self.data['email'], self.data.get('password'),
                                   cookie_directory=str(path), refresh_interval=None,
                                   client_id=self.data['storage_id'], authenticate=False,
                                   with_family=self.data.get('family', False))
        from pyicloud.exceptions import PyiCloudFailedLoginException, PyiCloudAuthRequiredException
        try:
            self.api.authenticate()
        except (PyiCloudFailedLoginException, PyiCloudAuthRequiredException) as exc:
            if not self.data.get('password'):
                raise AuthRequired() from exc
            raise
        return self.api.requires_2fa

    async def open(self):
        return await self.run(self._open)

    async def challenge(self):
        def request():
            if self.api.security_key_names or self.api.two_factor_delivery_method == 'security_key':
                raise AuthRequired('hardware_key')
            if not self.api.request_2fa_code():
                raise CodeDeliveryFailed()
        await self.run(request)

    async def restart_challenge(self):
        # Start a fresh authenticated challenge only on explicit user request.
        await self.run(lambda: self.api.authenticate(force_refresh=True))
        if self.api.requires_2fa:
            await self.challenge()
            return True
        return False

    async def verify(self, code):
        def verify():
            if not self.api.validate_2fa_code(code):
                return False
            if not self.api.is_trusted_session:
                self.api.trust_session()
            return not self.api.requires_2fa
        return await self.run(verify)

    def _read(self, locate=True):
        if self.api.requires_2fa:
            raise AuthRequired()
        manager = self.api.devices
        manager.refresh(locate=locate)
        result = {}
        for dev in manager:
            # Manager iteration returns AppleDevice objects in supported library versions.
            if isinstance(dev, str):
                dev = manager[dev]
            status = dev.status(['id', 'name', 'deviceDisplayName', 'batteryLevel'])
            key = status.get('id')
            if key:
                result[str(key)] = cloud_position(key, status, dev.location if locate else None)
        return result

    async def read(self, locate=True):
        from pyicloud.exceptions import PyiCloudAuthRequiredException, PyiCloudFailedLoginException
        try:
            return await self.run(self._read, locate)
        except (PyiCloudAuthRequiredException, PyiCloudFailedLoginException) as exc:
            raise AuthRequired() from exc

    async def ring(self, key):
        await self.run(lambda: self.api.devices[key].play_sound())

    async def close(self):
        if self.api is not None:
            api, self.api = self.api, None
            try:
                await self.run(api.stop_monitoring)
            finally:
                await self.run(api.session.close)


class Accessories:
    def __init__(self, hass, data):
        self.hass, self.data = hass, data
        self.account = None
        self.tags = {}
        self.lock = asyncio.Lock()

    @property
    def libraries(self):
        return self.hass.config.path('.storage', 'findmy_live', 'anisette.bin')

    async def open(self):
        from findmy import AsyncAppleAccount, LocalAnisetteProvider, LoginState
        await self.hass.async_add_executor_job(partial(Path(self.libraries).parent.mkdir, mode=0o700, parents=True, exist_ok=True))
        if 'session' in self.data:
            self.account = AsyncAppleAccount.from_json(without_passwords(self.data['session']), anisette_libs_path=self.libraries)
            return self.account.login_state != LoginState.LOGGED_IN
        self.account = AsyncAppleAccount(LocalAnisetteProvider(libs_path=self.libraries))
        state = await self.account.login(self.data['email'], self.data['password'])
        return state != LoginState.LOGGED_IN

    async def methods(self):
        return await self.account.get_2fa_methods()

    def import_tag(self, data):
        from findmy import FindMyAccessory
        tag = FindMyAccessory.from_json(data)
        if not tag.identifier:
            raise ValueError('Missing accessory identifier')
        self.tags[str(tag.identifier)] = tag
        return str(tag.identifier), str(tag.name or 'AirTag')

    async def read(self):
        from findmy import LoginState
        async with self.lock:
            if self.account.login_state != LoginState.LOGGED_IN:
                raise AuthRequired()
            result = {}
            for key, tag in self.tags.items():
                report = await self.account.fetch_location(tag)
                lat, lon = coordinates(report.latitude, report.longitude) if report else (None, None)
                result[key] = Position(key, str(tag.name or 'AirTag'), 'AirTag', lat, lon,
                                       number(getattr(report, 'accuracy', None), 0, 1e7),
                                       timestamp(report.timestamp) if report else None)
            return result

    async def close(self):
        if self.account:
            await self.account.close()


class Demo:
    def __init__(self, hass, data):
        self.hass = hass

    async def open(self):
        return False

    async def read(self):
        now = datetime.now(timezone.utc)
        return {p.key: p for p in (Position('demo_phone', 'Demo iPhone', 'Demo', 52.516, 13.378, 15, now, 82),
                                    Position('demo_tag', 'Demo AirTag', 'Demo', 52.521, 13.413, 45, now))}

    async def close(self):
        pass


def provider(hass, data):
    return {'cloud': Cloud, 'airtag': Accessories, 'demo': Demo}[data['mode']](hass, data)


def pending_clients(hass):
    """Newly authenticated clients awaiting config-entry setup; memory only."""
    return hass.data.setdefault('findmy_live_pending_clients', {})
