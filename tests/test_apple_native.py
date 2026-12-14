"""No real network calls or real credentials in these tests."""
import importlib
import pathlib
import sys
import types
import unittest
from unittest.mock import patch

root=pathlib.Path(__file__).resolve().parents[1]/'custom_components/findmy_live'
pkg=types.ModuleType('native_apple_test')
pkg.__path__=[str(root)]
sys.modules[pkg.__name__]=pkg
srp=importlib.import_module(pkg.__name__+'.apple_srp')
web=importlib.import_module(pkg.__name__+'.apple_web')

class SrpTests(unittest.TestCase):
    def test_group(self):
        self.assertEqual(srp.N.bit_length(),2048)
        self.assertEqual(len(srp.pad(srp.N)),256)
    def test_password_derivation_variants(self):
        salt=b'test-salt'
        self.assertEqual(len(srp.password_key('fake',salt,10,'s2k')),32)
        self.assertNotEqual(srp.password_key('fake',salt,10,'s2k'),srp.password_key('fake',salt,10,'s2k_fo'))
    def test_invalid_parameters(self):
        for rounds in (0,-1,1000001,True):
            with self.assertRaises(ValueError):
                srp.password_key('fake',b'salt',rounds,'s2k')
        with self.assertRaises(ValueError):
            srp.Challenge().complete('fake@example.invalid','fake',{'salt':srp.encoded(b'salt'),'b':srp.encoded(b'\x00')})
    def test_proof_fields(self):
        challenge=srp.Challenge()
        result=challenge.complete('fake@example.invalid','fake',{'salt':srp.encoded(b'example salt'),'b':srp.encoded(srp.raw(pow(srp.G,123,srp.N))),'iteration':10,'protocol':'s2k','c':'fixture'})
        self.assertEqual(len(srp.decode(result['m1'],32)),32)
        self.assertEqual(len(srp.decode(result['m2'],32)),32)
        self.assertFalse(result['rememberMe'])
        self.assertNotIn('password',result)
        with self.assertRaises(ValueError):
            challenge.complete('fake@example.invalid','fake',{})

class WebTests(unittest.TestCase):
    def test_endpoint_validation(self):
        self.assertTrue(web.allowed('https://idmsa.apple.com/appleauth/auth'))
        self.assertTrue(web.allowed('https://p01-fmipweb.icloud.com'))
        for url in ('http://idmsa.apple.com','https://icloud.com.evil.invalid','https://evil.invalid','https://user@idmsa.apple.com','https://idmsa.apple.com:444'):
            self.assertFalse(web.allowed(url))
    def test_login_and_code_sequence(self):
        s=web.WebSession()
        calls=[]
        def fixture(phase,url,method='GET',body=None,**kwargs):
            calls.append(phase)
            if phase=='srp_init':
                return 200,{'salt':srp.encoded(b'fixture'),'b':srp.encoded(srp.raw(pow(srp.G,123,srp.N))),'iteration':10,'protocol':'s2k','c':'fixture'}
            if phase=='srp_complete':
                self.assertNotIn('password',body)
                return 409,{}
            if phase=='trust':
                s.tokens['X-Apple-Session-Token']='fixture'
            if phase=='account_login':
                return 200,{'dsInfo':{'dsid':'1'},'webservices':{'findme':{'url':'https://p01-fmipweb.icloud.com'}}}
            if phase=='locations':
                return 200,{'content':[{'id':'test-device'}],'serverContext':{'fixture':True}}
            return 200,{}
        with patch.object(s,'request',side_effect=fixture):
            self.assertTrue(s.sign_in('fake@example.invalid','fake'))
            s.verify('123456')
            self.assertEqual(s.locations()[0]['id'],'test-device')
            s.ring('test-device')
            with self.assertRaises(web.AppleError):
                s.ring('unknown')
        self.assertEqual(calls,['authorize','federate','srp_init','srp_complete','send_code','verify_code','trust','account_login','locations','sound'])
        s.close()
        self.assertFalse(s.tokens)
        self.assertIsNone(s.service)
    def test_no_challenge(self):
        s=web.WebSession()
        with self.assertRaises(web.AppleError):
            s.verify('123456')

class SessionRecoveryTests(unittest.TestCase):
    def session(self):
        s=web.WebSession()
        s.service='https://p01-fmipweb.icloud.com'
        s.dsid='1'
        s.context={'old':True}
        return s

    def test_existing_session_validation(self):
        s=self.session()
        with patch.object(s,'request',return_value=(200,{'dsInfo':{'dsid':'1'}})) as request:
            self.assertTrue(s.validate_session())
            request.assert_called_once_with('validate',web.SETUP+'/validate','POST')

    def test_recover_context_once(self):
        s=self.session()
        with patch.object(s,'validate_session',return_value=True) as validate, patch.object(s,'_locations',side_effect=[web.AppleError('device_service',409),[]]) as locations:
            self.assertEqual(s.locations(False),[])
            self.assertIsNone(s.context)
            self.assertEqual(locations.call_count,2)
            validate.assert_called_once()
        s.context={'old':True}
        with patch.object(s,'_locations',side_effect=web.AppleError('device_service',409)) as locations:
            with self.assertRaises(web.AppleError):
                s.locations()
            locations.assert_called_once()

    def test_security_and_rate_limit_never_recovered(self):
        for status in (401,403,421,423,429,450):
            s=self.session()
            with patch.object(s,'_locations',side_effect=web.AppleError('device_service',status)) as locations, patch.object(s,'validate_session') as validate:
                with self.assertRaises(web.AppleError):
                    s.locations()
                locations.assert_called_once()
                validate.assert_not_called()

    def test_challenge_refuses_recovery(self):
        s=self.session()
        with patch.object(s,'request',return_value=(200,{'hsaChallengeRequired':True,'dsInfo':{'dsid':'1'}})):
            with self.assertRaises(web.SessionExpired):
                s.validate_session()

    def test_extended_login(self):
        s=self.session()
        s.tokens['X-Apple-Session-Token']='fixture'
        with patch.object(s,'request',return_value=(200,{'dsInfo':{'dsid':'1'},'webservices':{'findme':{'url':s.service}}})) as request:
            s.account_login()
            self.assertTrue(request.call_args.args[3]['extended_login'])
