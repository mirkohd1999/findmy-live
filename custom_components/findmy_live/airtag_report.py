"""Offline decoding of explicitly authorized Find My report exports.

Independent implementation of the published 88/89-byte report layout. Uses
Home Assistant's existing cryptography package; no additional package installs.
No Apple login, key extraction, scanning, or automatic network fetch.
"""
import base64
import binascii
import hashlib
import json
import struct
from datetime import datetime, timedelta, timezone

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .model import Position, coordinates

EPOCH = datetime(2001, 1, 1, tzinfo=timezone.utc)
MAX_EXPORT = 64 * 1024
MAX_REPORTS = 32


class ReportError(ValueError):
    """Invalid or unsupported report export; never includes input data."""


def _b64(value, lengths):
    if not isinstance(value, str) or len(value) > 256:
        raise ReportError('Invalid encoded field')
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        raise ReportError('Invalid encoded field') from None
    if len(raw) not in lengths:
        raise ReportError('Unsupported field length')
    return raw


def decode_report(private_key, payload, *, now=None):
    """Decode a single report using its matching owner-authorized rolling key.

    Returns the report timestamp and location, not the current device position.
    GCM authenticates encrypted fields, not the plaintext timestamp/header.
    """
    key = _b64(private_key, (28,))
    data = _b64(payload, (88, 89))
    # Header may contain one additional byte in the 89-byte format.
    ephemeral = data[-83:-26]
    ciphertext = data[-26:]
    try:
        owner = ec.derive_private_key(int.from_bytes(key, 'big'), ec.SECP224R1())
        finder = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP224R1(), ephemeral)
        shared = owner.exchange(ec.ECDH(), finder)
        material = hashlib.sha256(shared + b'\x00\x00\x00\x01' + ephemeral).digest()
        plain = AESGCM(material[:16]).decrypt(material[16:], ciphertext, None)
    except (InvalidTag, ValueError):
        raise ReportError('Report authentication failed') from None
    if len(plain) != 10:
        raise ReportError('Invalid report contents')
    lat_i, lon_i, accuracy, status = struct.unpack('>iiBB', plain)
    lat, lon = coordinates(lat_i / 10_000_000, lon_i / 10_000_000)
    if lat is None:
        raise ReportError('Invalid coordinates')
    observed = EPOCH + timedelta(seconds=int.from_bytes(data[:4], 'big'))
    if observed > (now or datetime.now(timezone.utc)) + timedelta(minutes=5):
        raise ReportError('Report timestamp is in the future')
    return observed, lat, lon, accuracy


def import_export(name, key, content):
    """Validate a bounded export, then discard raw keys and encrypted payloads."""
    if not isinstance(content, str) or len(content) > MAX_EXPORT:
        raise ReportError('Export exceeds size limit')
    if not isinstance(name, str) or not name.strip() or len(name) > 100:
        raise ReportError('Invalid name')
    try:
        obj = json.loads(content)
    except (ValueError, RecursionError):
        raise ReportError('Invalid JSON') from None
    reports = obj.get('reports') if isinstance(obj, dict) else None
    if not isinstance(reports, list) or not 1 <= len(reports) <= MAX_REPORTS:
        raise ReportError('Invalid report list')
    decoded = []
    for item in reports:
        if not isinstance(item, dict):
            raise ReportError('Invalid report entry')
        decoded.append(decode_report(item.get('private_key'), item.get('payload')))
    observed, lat, lon, accuracy = max(decoded, key=lambda report: report[0])
    return Position(key, name.strip(), 'AirTag (import)', lat, lon, accuracy, observed)
