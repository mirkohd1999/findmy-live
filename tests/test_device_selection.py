import importlib.util
import pathlib
import unittest
path=pathlib.Path(__file__).resolve().parents[1]/'custom_components/findmy_live/device_selection.py'
spec=importlib.util.spec_from_file_location('device_selection',path)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class SelectionTests(unittest.TestCase):
    def test_add_and_preserve(self):
        data={'selected':['offline','phone']}
        options={'interval':45,'added_devices':['watch'],'device_names':{'phone':'My phone'}}
        result=m.add_devices(data,options,['mac','mac'],{'phone':1,'watch':1,'mac':1})
        self.assertEqual(m.selected_devices(data,result),['offline','phone','watch','mac'])
        self.assertEqual(result['interval'],45)
        self.assertEqual(result['device_names'],options['device_names'])
        self.assertEqual(options['added_devices'],['watch'])
    def test_reject_unknown_or_existing(self):
        for request in ([],['unknown'],['phone']):
            with self.assertRaises(ValueError):
                m.add_devices({'selected':['phone']},{},request,{'phone':1,'mac':1})
    def test_list_only_additions(self):
        self.assertEqual(m.available_additions({'selected':['a']},{'added_devices':['b']},{'a':1,'b':2,'c':3}),{'c':3})

    def test_inventory_contains_only_metadata(self):
        from types import SimpleNamespace
        point=SimpleNamespace(name='iPad',kind='iPad Pro',latitude=52.0,password='private',session='secret')
        self.assertEqual(m.device_inventory({'ipad':point}),{'ipad':{'name':'iPad','kind':'iPad Pro'}})

    def test_offline_add_preserves_settings(self):
        data={'selected':['phone'],'device_inventory':{'phone':{'name':'Phone'},'ipad':{'name':'iPad'}}}
        options={'interval':30,'added_devices':['watch']}
        inventory=m.saved_inventory(data,options)
        self.assertEqual(list(m.available_inventory(data,options,inventory)),['ipad'])
        result=m.add_devices(data,options,['ipad'],inventory)
        self.assertEqual(m.selected_devices(data,result),['phone','watch','ipad'])
        self.assertEqual(result['interval'],30)
