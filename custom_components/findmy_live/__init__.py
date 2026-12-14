"""Independent HA integration; registers our own sidebar component."""
from pathlib import Path
from hashlib import sha256
from uuid import uuid4
from datetime import timedelta
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.exceptions import ConfigEntryNotReady, ConfigEntryAuthFailed
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from .const import DOMAIN, PLATFORMS, VERSION
from .providers import provider, runtime_clients, remove_client, AuthRequired
from .coordinator import LiveCoordinator
from .polling_safety import security_failure, pause
from .airtag_runtime import remove_reports
from .dashboard_resources import async_register_cards
from .device_selection import selected_devices

async def async_setup(hass, config):
    # Load dashboard resources even if an Apple session needs reauthentication.
    data = hass.data.setdefault(DOMAIN,{'entries':set(),'static':False})
    if not data['static']:
        await hass.http.async_register_static_paths([StaticPathConfig('/findmy_live_assets',str(Path(__file__).parent/'frontend'),False)])
        data['static']=True
    await async_register_cards(hass, f'/findmy_live_assets/cards.js?v={VERSION}')
    async def stop(_event):
        hass.data.pop('findmy_live_imported_reports',None)
        for storage_id in list(runtime_clients(hass)):
            await remove_client(hass,storage_id)
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP,stop)
    return True

async def async_setup_entry(hass,entry):
    # Retry registration on install/reload, even when Apple needs reauth.
    if entry.data.get('security_paused'):
        raise ConfigEntryAuthFailed('Apple-Abfragen pausiert; manuelle Anmeldung erforderlich')
    await async_register_cards(hass, f'/findmy_live_assets/cards.js?v={VERSION}')
    if entry.data.get('mode') == 'geofences':
        await hass.config_entries.async_forward_entry_setups(entry, ['binary_sensor'])
        return True
    if entry.data.get('mode') not in ('local','demo','apple','airtag_import'):
        raise ConfigEntryNotReady('Use a clean test installation for the native development branch')
    apple=entry.data['mode'] in ('apple','airtag_import')
    if apple:
        client=runtime_clients(hass).get(entry.data['storage_id'])
        if client is None:
            raise ConfigEntryAuthFailed('Reconnect Apple account or reimport report after Home Assistant restart')
    else:
        client=provider(hass,entry.data)
        await client.open()
    coordinator=LiveCoordinator(hass,entry,client)
    try:
        await coordinator.async_config_entry_first_refresh()
    except (AuthRequired,ConfigEntryAuthFailed):
        if apple:
            await remove_client(hass,entry.data['storage_id'],client)
        raise ConfigEntryAuthFailed('Reconnect Apple account') from None
    except Exception:
        if not apple:
            await client.close()
        raise
    entry.runtime_data=coordinator
    data=hass.data.setdefault(DOMAIN,{'entries':set(),'static':False})
    if not data['static']:
        await hass.http.async_register_static_paths([StaticPathConfig('/findmy_live_assets',str(Path(__file__).parent/'frontend'),False)])
        data['static']=True
    if not data['entries']:
        await panel_custom.async_register_panel(hass,webcomponent_name='findmy-live-panel-r8',frontend_url_path='findmy-live',
            sidebar_title='FindMy Live',sidebar_icon='mdi:map-marker-radius',module_url=f'/findmy_live_assets/panel-r8.js?v={VERSION}',require_admin=True)
    data['entries'].add(entry.entry_id)
    try:
        await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    except Exception:
        data['entries'].discard(entry.entry_id)
        if not data['entries']:
            frontend.async_remove_panel(hass,'findmy-live')
        if not apple:
            await client.close()
        raise
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    return True

async def _options_updated(hass,entry):
    coordinator = entry.runtime_data
    before = coordinator.selected
    selected = set(selected_devices(entry.data,entry.options))
    coordinator.selected = selected
    coordinator.update_interval = timedelta(seconds=min(coordinator.intervals()))
    if entry.data.get('security_paused'):
        return
    # Only genuinely new location sources need an immediate refresh.
    imported = set(entry.options.get('imported_airtags',{}))
    if before != selected or imported - set(coordinator.data or {}):
        await coordinator.async_request_refresh()

async def async_unload_entry(hass,entry):
    if entry.data.get('mode') == 'geofences':
        return await hass.config_entries.async_unload_platforms(entry, ['binary_sensor'])
    if not await hass.config_entries.async_unload_platforms(entry,PLATFORMS):
        return False
    if entry.data['mode'] not in ('apple','airtag_import'):
        await entry.runtime_data.client.close()
    data=hass.data[DOMAIN]
    data['entries'].discard(entry.entry_id)
    if not data['entries']:
        frontend.async_remove_panel(hass,'findmy-live')
    return True

async def async_remove_entry(hass,entry):
    remove_reports(hass,entry.entry_id)
    if entry.data.get('mode') in ('apple','airtag_import'):
        await remove_client(hass,entry.data['storage_id'])

async def async_migrate_entry(hass,entry):
    if entry.version == 10:
        return True
    if entry.version not in (2,3):
        return False
    old=entry.data
    mode=old.get('mode')
    if mode not in ('cloud','demo'):
        # Old encrypted accessory imports cannot be converted into native reports.
        return False
    data={key:old[key] for key in ('storage_id','selected','device_names','family','interval','security_paused') if key in old}
    data.setdefault('storage_id',uuid4().hex)
    data['mode']='apple' if mode=='cloud' else 'demo'
    if mode=='cloud':
        email=old.get('email','').strip().lower()
        if not email:
            return False
        uid='native_apple:'+sha256(email.encode()).hexdigest()
    else:
        uid='native_demo'
    hass.config_entries.async_update_entry(entry,data=data,unique_id=uid,version=10)
    return True
