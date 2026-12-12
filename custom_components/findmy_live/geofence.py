"""Pure distance and freshness checks for user-configured geofences."""
from datetime import datetime, timezone
from math import asin, cos, isfinite, radians, sin, sqrt

EARTH_RADIUS = 6371008.8

def valid_number(value, minimum, maximum):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value) and minimum <= value <= maximum

def valid_location(location):
    return isinstance(location, dict) and valid_number(location.get('latitude'), -90, 90) and valid_number(location.get('longitude'), -180, 180)

def distance_m(lat1, lon1, lat2, lon2):
    """Great-circle distance, including across the antimeridian."""
    a, b = radians(lat1), radians(lat2)
    dlat, dlon = b-a, radians(lon2-lon1)
    h = sin(dlat/2)**2 + cos(a)*cos(b)*sin(dlon/2)**2
    return 2*EARTH_RADIUS*asin(sqrt(max(0.0,min(1.0,h))))

def evaluate(point, fence, *, max_age=900, now=None):
    """Return (inside, distance) or (None, None) for unknown/stale data."""
    if point is None or not valid_number(point.latitude,-90,90) or not valid_number(point.longitude,-180,180):
        return None, None
    observed = point.observed
    if not isinstance(observed,datetime) or observed.tzinfo is None:
        return None, None
    age = ((now or datetime.now(timezone.utc))-observed).total_seconds()
    if not -300 <= age <= max_age:
        return None, None
    if not valid_location(fence) or not valid_number(fence.get('radius'),1,100000):
        return None, None
    distance = distance_m(point.latitude,point.longitude,fence['latitude'],fence['longitude'])
    return distance <= fence['radius'], distance
