import importlib.util
import pathlib
import unittest
path=pathlib.Path(__file__).resolve().parents[1]/'custom_components/findmy_live/privacy.py'
spec=importlib.util.spec_from_file_location('privacy',path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class PrivacyTests(unittest.TestCase):
    def test_password_not_saved(self):
        original={'email':'example@example.com','password':'private','code':'123456','session':{'account':{'password':'private'},'login':{'token':'keep'}}}
        clean=module.safe_entry_data(original)
        self.assertNotIn('password',clean);self.assertNotIn('code',clean)
        self.assertIsNone(clean['session']['account']['password'])
        self.assertEqual(clean['session']['login']['token'],'keep')
        self.assertEqual(original['password'],'private')
    def test_nested_list(self):
        self.assertEqual(module.without_passwords([{'password_raw':'private','verification_code':'123456'}]),[{'password_raw':None,'verification_code':None}])
