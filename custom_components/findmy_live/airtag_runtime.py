"""Manual report locations live only in RAM; options hold names and IDs."""
from .model import Position

def reports(hass, entry_id):
    return hass.data.setdefault('findmy_live_imported_reports',{}).setdefault(entry_id,{})

def remove_reports(hass, entry_id):
    hass.data.get('findmy_live_imported_reports',{}).pop(entry_id,None)

def visible_tags(metadata, cached):
    return {key: cached.get(key) or Position(key,name,'AirTag (import)')
            for key,name in metadata.items()}
