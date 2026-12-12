import importlib.util
import pathlib
import unittest
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace

path=pathlib.Path(__file__).resolve().parents[1]/'custom_components/findmy_live/geofence.py'
spec=importlib.util.spec_from_file_location('geofence',path)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class GeofenceTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,1,1,tzinfo=timezone.utc)
        self.fence={'latitude':0,'longitude':0,'radius':100}
    def point(self,lat,lon,age=0):
        return SimpleNamespace(latitude=lat,longitude=lon,observed=self.now-timedelta(seconds=age))
    def test_inside_outside_boundary(self):
        self.assertTrue(m.evaluate(self.point(0,0),self.fence,now=self.now)[0])
        self.assertFalse(m.evaluate(self.point(0,0.01),self.fence,now=self.now)[0])
        p=self.point(0,0.001)
        self.assertTrue(m.evaluate(p,{**self.fence,'radius':m.distance_m(0,0,0,0.001)},now=self.now)[0])
    def test_missing_stale_future(self):
        for p in (None,self.point(None,0),self.point(0,0,901),self.point(0,0,-301)):
            self.assertEqual(m.evaluate(p,self.fence,now=self.now),(None,None))
    def test_cross_dateline(self):
        self.assertLess(m.distance_m(0,179.999,0,-179.999),230)
    def test_invalid_fence(self):
        for radius in (0,-1,float('nan'),100001):
            self.assertEqual(m.evaluate(self.point(0,0),{**self.fence,'radius':radius},now=self.now),(None,None))
