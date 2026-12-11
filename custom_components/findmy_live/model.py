"""Independent, provider-neutral location model."""
from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite

@dataclass(frozen=True)
class Position:
    key: str
    name: str
    kind: str
    latitude: float | None = None
    longitude: float | None = None
    accuracy: float | None = None
    observed: datetime | None = None
    battery: int | None = None
    sound: bool = False


def number(value, minimum, maximum):
    if isinstance(value, bool):
        return None
    try:
        value = float(value)
        return value if isfinite(value) and minimum <= value <= maximum else None
    except (ValueError, TypeError, OverflowError):
        return None


def coordinates(lat, lon):
    lat, lon = number(lat, -90, 90), number(lon, -180, 180)
    return (lat, lon) if lat is not None and lon is not None else (None, None)


def timestamp(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        return datetime.fromtimestamp(float(value) / 1000, timezone.utc)
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def cloud_position(key, status, location):
    location = location or {}
    lat, lon = coordinates(location.get('latitude'), location.get('longitude'))
    battery = number(status.get('batteryLevel'), 0, 1)
    return Position(str(key), str(status.get('name') or 'Apple device'),
                    str(status.get('deviceDisplayName') or 'Apple device'), lat, lon,
                    number(location.get('horizontalAccuracy'), 0, 1e7),
                    timestamp(location.get('timeStamp')),
                    round(battery * 100) if battery is not None else None, True)
