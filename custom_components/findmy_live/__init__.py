"""Home Assistant lifecycle and authenticated sidebar panel."""
from pathlib import Path
from datetime import timedelta
import shutil
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from .const import DOMAIN, PLATFORMS, VERSION
from .providers import provider, AuthRequired, pending_clients
from .coordinator import LiveCoordinator
from .polling_safety import security_failure, pause
from .privacy import safe_entry_data
from .dashboard_resources import async_register_cards

async def async_setup(hass, config):
    data = hass.data.setdefault(DOMAIN, {'entries':set(),'static':False})
    if not data['static']:
        await hass.http.async_register_static_paths([StaticPathConfig('/findmy_live_assets',str(Path(__file__).parent/'frontend'),False)])
        data['static'] = True
    await async_register_cards(hass, f'/findmy_live_assets/cards.js?v={VERSION}')
    async def close_pending(_event):
        for storage_id in list(pending_clients(hass)):
            client = pending_clients(hass).pop(storage_id,None)
            if client is not None:
                await client.close()
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP,close_pending)
    return True

async def async_setup_entry(hass, entry):
    if entry.data.get('security_paused'):
        raise ConfigEntryAuthFailed('Apple-Abfragen pausiert; manuelle Anmeldung erforderlich')
    await async_register_cards(hass, f'/findmy_live_assets/cards.js?v={VERSION}')
    client = pending_clients(hass).pop(entry.data.get('storage_id'),None)
    authenticated = client is not None
    if client is None:
        client = provider(hass, safe_entry_data(entry.data))
    try:
        if not authenticated and await client.open():
            raise AuthRequired()
        if entry.data['mode'] == 'airtag':
            for tag in entry.data.get('accessories',[]):
                client.import_tag(tag)
        coordinator = LiveCoordinator(hass, entry, client)
        await coordinator.async_config_entry_first_refresh()
    except (AuthRequired, ConfigEntryAuthFailed):
        pause(hass,entry)
        await client.close()
        raise ConfigEntryAuthFailed('Please reconnect Apple account') from None
    except Exception as exc:
        await client.close()
        if security_failure(exc) or (not authenticated and entry.data['mode'] in ('cloud','airtag')):
            pause(hass,entry)
            raise ConfigEntryAuthFailed('Apple-Abfragen pausiert') from None
        raise ConfigEntryNotReady('FindMy provider unavailable') from None
    entry.runtime_data = coordinator
    data = hass.data.setdefault(DOMAIN, {'entries':set(),'static':False})
    try:
        if not data['static']:
            await hass.http.async_register_static_paths([StaticPathConfig('/findmy_live_assets',str(Path(__file__).parent/'frontend'),False)])
            data['static'] = True
        if not data['entries']:
            await panel_custom.async_register_panel(hass, webcomponent_name='findmy-live-panel-r8',
                frontend_url_path='findmy-live', sidebar_title='FindMy Live',sidebar_icon='mdi:map-marker-radius',
                module_url=f'/findmy_live_assets/panel-r8.js?v={VERSION}', require_admin=True)
        data['entries'].add(entry.entry_id)
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        data['entries'].discard(entry.entry_id)
        if not data['entries']:
            frontend.async_remove_panel(hass,'findmy-live')
        await client.close()
        raise
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    return True

async def _options_updated(hass, entry):
    # Radius settings are synchronized by the binary sensor platform itself.
    # Changing the interval must not disconnect the active Apple client.
    coordinator = entry.runtime_data
    coordinator.update_interval = timedelta(seconds=min(coordinator.intervals()))

async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.client.close()
    data = hass.data[DOMAIN]
    data['entries'].discard(entry.entry_id)
    if not data['entries']:
        frontend.async_remove_panel(hass,'findmy-live')
    return True

async def async_remove_entry(hass, entry):
    storage_id = entry.data.get('storage_id','')
    pending = pending_clients(hass).pop(storage_id,None)
    if pending is not None:
        await pending.close()
    if len(storage_id) == 32 and all(c in '0123456789abcdef' for c in storage_id):
        await hass.async_add_executor_job(shutil.rmtree,hass.config.path('.storage',DOMAIN,storage_id),True)

async def async_migrate_entry(hass, entry):
    # Prototype 0.1 used existing trackers. Keep it intact rather than silently losing its settings.
    if entry.version == 1:
        return False
    if entry.version == 2:
        hass.config_entries.async_update_entry(entry, data=safe_entry_data(entry.data), version=3)
    return entry.version in (2, 3)
