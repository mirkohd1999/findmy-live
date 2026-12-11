import importlib
import pathlib
import sys
import types
import unittest
from datetime import datetime, timezone

root=pathlib.Path(__file__).resolve().parents[1]/'custom_components/findmy_live'
pkg=types.ModuleType('airtag_runtime_test');pkg.__path__=[str(root)]
sys.modules[pkg.__name__]=pkg
m=importlib.import_module(pkg.__name__+'.airtag_runtime')
class RuntimeTests(unittest.TestCase):
    def test_only_configured(self):
        point=m.Position('a','Keys','AirTag (import)',52.5,13.4,15,datetime.now(timezone.utc))
        self.assertEqual(m.visible_tags({'a':'Keys'},{'a':point,'b':point}),{'a':point})
    def test_after_restart_unknown(self):
        point=m.visible_tags({'a':'Keys'}, {})['a']
        self.assertIsNone(point.latitude)
        self.assertIsNone(point.observed)
        self.assertFalse(point.sound)
    def test_cleanup(self):
        hass=types.SimpleNamespace(data={})
        m.reports(hass,'a')['a']=1
        m.reports(hass,'b')['b']=2
        m.remove_reports(hass,'a')
        self.assertEqual(m.reports(hass,'a'),{})
        self.assertEqual(m.reports(hass,'b'),{'b':2})
