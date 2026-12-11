import unittest
import importlib.util
import pathlib
import sys
from datetime import timezone
path=pathlib.Path(__file__).resolve().parents[1]/'custom_components/findmy_live/model.py'
spec=importlib.util.spec_from_file_location('findmy_model',path)
model=importlib.util.module_from_spec(spec);sys.modules[spec.name]=model;spec.loader.exec_module(model)
class PositionTests(unittest.TestCase):
    def test_valid(self):
        p=model.cloud_position('1',{'name':'Phone','batteryLevel':.75},{'latitude':52.5,'longitude':13.4,'timeStamp':1700000000000,'horizontalAccuracy':12})
        self.assertEqual((p.latitude,p.longitude,p.battery,p.accuracy),(52.5,13.4,75,12));self.assertEqual(p.observed.tzinfo,timezone.utc)
    def test_missing(self):
        p=model.cloud_position('1',{},None);self.assertIsNone(p.latitude);self.assertIsNone(p.battery);self.assertIsNone(p.observed)
    def test_invalid(self):
        for lat,lon in [(91,0),(0,181),(float('nan'),0),(True,0),(None,0)]:self.assertEqual(model.coordinates(lat,lon),(None,None))
    def test_zero(self):self.assertEqual(model.coordinates(0,0),(0.,0.))
    def test_battery_range(self):self.assertIsNone(model.cloud_position('1',{'batteryLevel':2},{}).battery)
    def test_bad_timestamp(self):self.assertIsNone(model.timestamp(float('inf')))
