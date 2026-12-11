import base64
import hashlib
import importlib
import json
import pathlib
import struct
import sys
import types
import unittest
from datetime import datetime, timezone
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

root=pathlib.Path(__file__).resolve().parents[1]/'custom_components/findmy_live'
pkg=types.ModuleType('airtag_test')
pkg.__path__=[str(root)]
sys.modules[pkg.__name__]=pkg
m=importlib.import_module(pkg.__name__+'.airtag_report')
b64=lambda value:base64.b64encode(value).decode()

def fixture(seconds=700000000, extra=False, lat=525000000, lon=134000000):
    owner=ec.derive_private_key(12345,ec.SECP224R1())
    finder=ec.derive_private_key(67890,ec.SECP224R1())
    public=finder.public_key().public_bytes(Encoding.X962,PublicFormat.UncompressedPoint)
    material=hashlib.sha256(finder.exchange(ec.ECDH(),owner.public_key())+bytes((0,0,0,1))+public).digest()
    encrypted=AESGCM(material[:16]).encrypt(material[16:],struct.pack('>iiBB',lat,lon,15,0),None)
    payload=seconds.to_bytes(4,'big')+bytes((0,))+(bytes((0,)) if extra else b'')+public+encrypted
    return {'private_key':b64((12345).to_bytes(28,'big')),'payload':b64(payload)}

class AirTagTests(unittest.TestCase):
    def test_formats(self):
        for extra in (False,True):
            r=fixture(extra=extra)
            timestamp,lat,lon,acc=m.decode_report(r['private_key'],r['payload'])
            self.assertEqual((lat,lon,acc),(52.5,13.4,15))
            self.assertEqual(timestamp.year,2023)
    def test_wrong_key(self):
        r=fixture()
        with self.assertRaises(m.ReportError):
            m.decode_report(b64((12346).to_bytes(28,'big')),r['payload'])
    def test_tamper(self):
        r=fixture()
        p=bytearray(base64.b64decode(r['payload']));p[-1]^=1
        with self.assertRaises(m.ReportError):
            m.decode_report(r['private_key'],b64(p))
    def test_latest(self):
        point=m.import_export('Keys','id',json.dumps({'reports':[fixture(700000001,lat=526000000),fixture()]}))
        self.assertEqual(point.latitude,52.6)
        self.assertFalse(point.sound)
    def test_bad_coordinates(self):
        r=fixture(lat=1000000000)
        with self.assertRaises(m.ReportError):
            m.decode_report(r['private_key'],r['payload'])
    def test_bad_format(self):
        for report in ('{}','[]','bad',json.dumps({'reports':[{}]})):
            with self.assertRaises(m.ReportError):
                m.import_export('Keys','id',report)
    def test_future_timestamp(self):
        r=fixture(4000000000)
        with self.assertRaises(m.ReportError):
            m.decode_report(r['private_key'],r['payload'],now=datetime(2026,1,1,tzinfo=timezone.utc))
