import importlib
import pathlib
import sys
import types
import unittest
from datetime import datetime, timezone

root=pathlib.Path(__file__).resolve().parents[1]/'custom_components/findmy_live'
pkg=types.ModuleType('demo_locations_test')
pkg.__path__=[str(root)]
sys.modules[pkg.__name__]=pkg
m=importlib.import_module(pkg.__name__+'.demo_locations')

class DemoLocationTests(unittest.TestCase):
    def test_six_distinct_fixed_locations(self):
        points=m.demo_positions()
        self.assertEqual(len(points),6)
        self.assertEqual(len({(p.latitude,p.longitude) for p in points.values()}),6)
        self.assertTrue(all(-90<=p.latitude<=90 and -180<=p.longitude<=180 for p in points.values()))
        self.assertIn('demo_phone',points)
        self.assertIn('demo_tag',points)

    def test_refresh_never_moves_devices(self):
        a=m.demo_positions(datetime(2026,1,1,tzinfo=timezone.utc))
        b=m.demo_positions(datetime(2026,1,2,tzinfo=timezone.utc))
        self.assertEqual({k:(p.latitude,p.longitude,p.battery) for k,p in a.items()},
                         {k:(p.latitude,p.longitude,p.battery) for k,p in b.items()})
        self.assertTrue(all(a[k].observed<b[k].observed for k in a))

    def test_demo_label_and_no_real_sound(self):
        self.assertTrue(all(p.name.startswith('Demo ') and p.kind.startswith('Demo ')
                            and not p.sound for p in m.demo_positions().values()))
