"""Register only our own Lovelace resource without modifying other resources."""
import logging
from urllib.parse import urlsplit

_LOGGER = logging.getLogger(__name__)
CARD_PATH = "/findmy_live_assets/cards.js"


def is_own_resource(item):
    url = item.get("url")
    if not isinstance(url, str):
        return False
    parsed = urlsplit(url)
    return not parsed.scheme and not parsed.netloc and parsed.path == CARD_PATH


async def register_resource(collection, url):
    """Load storage before writing, and never replace the resource collection."""
    if not callable(getattr(collection, "async_create_item", None)):
        return False
    # Some Core versions lazily load resources. A write before load can erase
    # unrelated resources. Fail closed if the collection API is not known.
    if not hasattr(collection, "loaded"):
        return False
    if not collection.loaded:
        await collection.async_get_info()
    if not collection.loaded:
        return False
    items = list(collection.async_items())
    own = [item for item in items if is_own_resource(item)]
    if own:
        # Keep user-managed duplicates untouched; one resource is sufficient.
        if any(item.get("url") == url and item.get("type") == "module" for item in own):
            return True
        item = own[0]
        if not item.get("id"):
            return False
        await collection.async_update_item(item["id"], {"url": url, "res_type": "module"})
    else:
        await collection.async_create_item({"url": url, "res_type": "module"})
    return True


async def async_register_cards(hass, url):
    try:
        from homeassistant.components.lovelace import LOVELACE_DATA
        data = hass.data.get(LOVELACE_DATA)
        if data is None or getattr(data, "resource_mode", None) != "storage":
            _LOGGER.info("FindMy Live: add dashboard resource manually: %s", url)
            return
        if not await register_resource(data.resources, url):
            _LOGGER.warning("FindMy Live: automatic dashboard registration unavailable; add %s manually", url)
    except Exception as exc:
        # Resource setup must never prevent device tracking from starting.
        _LOGGER.warning("FindMy Live: dashboard registration failed (%s); add %s manually", type(exc).__name__, url)
