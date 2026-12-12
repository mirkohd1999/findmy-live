"""Install FindMy Live cards without overwriting existing dashboard resources."""
import asyncio
import logging
from urllib.parse import urlsplit

_LOGGER = logging.getLogger(__name__)
CARD_PATH = "/findmy_live_assets/cards.js"
LOCK_KEY = "findmy_live_card_registration_lock"
FALLBACK_KEY = "findmy_live_card_fallback_url"


def is_own_resource(item):
    url = item.get("url")
    if not isinstance(url, str):
        return False
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    return not parsed.scheme and not parsed.netloc and parsed.path == CARD_PATH


async def register_resource(collection, url):
    """Load existing storage first; create or update only our own module."""
    if not callable(getattr(collection, "async_create_item", None)):
        return False
    if not hasattr(collection, "loaded"):
        return False
    if not collection.loaded:
        await collection.async_get_info()
    if not collection.loaded:
        return False
    own = [item for item in collection.async_items() if is_own_resource(item)]
    if own:
        if any(item.get("url") == url and item.get("type") == "module" for item in own):
            return True
        item = own[0]
        if not item.get("id"):
            return False
        await collection.async_update_item(item["id"], {"url": url, "res_type": "module"})
    else:
        await collection.async_create_item({"url": url, "res_type": "module"})
    return True


def _fallback(hass, url):
    """For YAML or unsupported storage, load a delayed frontend module."""
    from homeassistant.components import frontend
    loader = url.replace("/cards.js", "/cards-loader.js")
    previous = hass.data.get(FALLBACK_KEY)
    if previous != loader:
        frontend.add_extra_js_url(hass, loader)
        if previous:
            frontend.remove_extra_js_url(hass, previous)
        hass.data[FALLBACK_KEY] = loader


async def async_register_cards(hass, url):
    """Safe to call on startup, entry setup and reload."""
    lock = hass.data.setdefault(LOCK_KEY, asyncio.Lock())
    async with lock:
        try:
            from homeassistant.components.lovelace import LOVELACE_DATA
            data = hass.data.get(LOVELACE_DATA)
            if data is not None and getattr(data, "resource_mode", None) == "storage":
                if await register_resource(data.resources, url):
                    previous = hass.data.pop(FALLBACK_KEY, None)
                    if previous:
                        from homeassistant.components import frontend
                        frontend.remove_extra_js_url(hass, previous)
                    return True
            elif data is not None:
                # A user may already have declared the resource in YAML.
                if any(is_own_resource(item) and item.get("type") == "module"
                       for item in data.resources.async_items()):
                    return True
        except Exception as exc:
            _LOGGER.warning("FindMy Live: dashboard storage registration failed (%s)", type(exc).__name__)
        try:
            _fallback(hass, url)
            return True
        except Exception as exc:
            _LOGGER.warning("FindMy Live: automatic card loading unavailable (%s); resource: %s",
                            type(exc).__name__, url)
            return False
