"""Independent HA integration; registers our own sidebar component."""
from pathlib import Path
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.exceptions import ConfigEntryNotReady
from .const import DOMAIN, PLATFORMS, VERSION
from .providers import provider
from .coordinator import LiveCoordinator

async def async_setup(hass, config):
    return True

async def async_setup_entry(hass,entry):
    if entry.data.get('mode') not in ('local','demo'):
        raise ConfigEntryNotReady('Use a clean test installation for the native development branch')
    client=provider(hass,entry.data)
    await client.open()
    coordinator=LiveCoordinator(hass,entry,client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data=coordinator
    data=hass.data.setdefault(DOMAIN,{'entries':set(),'static':False})
    if not data['static']:
        await hass.http.async_register_static_paths([StaticPathConfig('/findmy_live_assets',str(Path(__file__).parent/'frontend'),False)])
        data['static']=True
    if not data['entries']:
        await panel_custom.async_register_panel(hass,webcomponent_name='findmy-live-panel',frontend_url_path='findmy-live',
            sidebar_title='FindMy Live',sidebar_icon='mdi:map-marker-radius',module_url=f'/findmy_live_assets/panel.js?v={VERSION}',require_admin=True)
    data['entries'].add(entry.entry_id)
    try:
        await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    except Exception:
        data['entries'].discard(entry.entry_id)
        if not data['entries']:
            frontend.async_remove_panel(hass,'findmy-live')
        await client.close()
        raise
    return True

async def async_unload_entry(hass,entry):
    if not await hass.config_entries.async_unload_platforms(entry,PLATFORMS):
        return False
    await entry.runtime_data.client.close()
    data=hass.data[DOMAIN]
    data['entries'].discard(entry.entry_id)
    if not data['entries']:
        frontend.async_remove_panel(hass,'findmy-live')
    return True

async def async_migrate_entry(hass,entry):
    # No migration of old Apple configurations on this deliberately separate branch.
    return entry.version == 10
