"""Fixed fictional demo locations; no Apple account or real device data."""
from datetime import datetime, timezone
from .model import Position

# Public example areas around Berlin and Potsdam, not actual tracked devices.
# Preserve the original phone and tag keys for existing demo entities.
DEMO_LOCATIONS = (
    ('demo_phone', 'Demo iPhone', 'Demo iPhone 15', 52.516, 13.378, 15, 82),
    ('demo_tag', 'Demo AirTag', 'Demo AirTag', 52.521, 13.413, 45, None),
    ('demo_watch', 'Demo Apple Watch', 'Demo Apple Watch', 52.505, 13.327, 20, 64),
    ('demo_ipad', 'Demo iPad', 'Demo iPad', 52.460, 13.520, 25, 47),
    ('demo_mac', 'Demo MacBook', 'Demo MacBook', 52.400, 13.060, 30, 95),
    ('demo_airpods', 'Demo AirPods', 'Demo AirPods', 52.550, 13.460, 35, 73),
)

def demo_positions(observed=None):
    """Simulate a fresh report without moving any marker."""
    observed = observed if observed is not None else datetime.now(timezone.utc)
    return {
        key: Position(key, name, kind, lat, lon, accuracy, observed, battery)
        for key, name, kind, lat, lon, accuracy, battery in DEMO_LOCATIONS
    }
