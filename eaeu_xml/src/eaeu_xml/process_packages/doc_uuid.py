"""Normative DocUUId (ISO/IEC 9834-8 UUIDv5 over nil namespace + SHA-1) calculation.

Reference: Decision of the EEC Board No. 140 of 24.12.2025 (amending Decision
No. 122 of 25.10.2016), Information Interaction Rules, Section 11, para [147].

Normative blocker: Section 11 specifies UUIDv5 with nil namespace and SHA-1
checksum of the document file, but does not explicitly specify whether the
SHA-1 ``name`` input is lowercase 40-char hex, uppercase 40-char hex, or raw
20-byte digest (nor XML canonicalization for nested XML payloads). This module
uses lowercase 40-char ASCII hex (``hexdigest()``) as an explicit technical
convention, not as a confirmed normative fact.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import uuid
from xml.etree import ElementTree as ET

NIL_UUID = uuid.UUID("00000000-0000-0000-0000-000000000000")
SHA1_NAME_REPRESENTATION_CONVENTION = "lowercase_hex"
DOC_UUID_NORMATIVE_BLOCKER = "DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED"


def compute_doc_uuid_from_bytes(data: bytes) -> str:
    """Compute canonical lowercase UUIDv5 from raw document bytes."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("Document payload must be bytes.")
    sha1_hex = hashlib.sha1(bytes(data)).hexdigest()
    return str(uuid.uuid5(NIL_UUID, sha1_hex))


def compute_doc_uuid_from_base64(encoded: str | bytes) -> str:
    """Decode base64 binary document payload strictly and compute DocUUId."""
    if isinstance(encoded, bytes):
        try:
            text = encoded.decode("ascii")
        except UnicodeDecodeError as exc:
            raise ValueError("Base64 document payload must be ASCII.") from exc
    elif isinstance(encoded, str):
        text = encoded
    else:
        raise TypeError("Base64 document payload must be str or bytes.")
    cleaned = "".join(text.split())
    if not cleaned:
        raise ValueError("Base64 document payload is empty.")
    try:
        raw = base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("Invalid base64 document payload.") from exc
    return compute_doc_uuid_from_bytes(raw)


def compute_doc_uuid_from_xml(xml_payload: str | bytes | ET.Element, *, encoding: str = "utf-8") -> str:
    """Compute DocUUId from an XML document payload."""
    if isinstance(xml_payload, ET.Element):
        raw = ET.tostring(xml_payload, encoding=encoding)
    elif isinstance(xml_payload, (bytes, bytearray)):
        raw = bytes(xml_payload)
    elif isinstance(xml_payload, str):
        if not xml_payload.strip():
            raise ValueError("XML document payload is empty.")
        raw = xml_payload.encode(encoding)
    else:
        raise TypeError("XML document payload must be str or bytes.")
    return compute_doc_uuid_from_bytes(raw)


def is_matching_doc_uuid(actual: object, expected: str) -> bool:
    """Return True if actual is a valid UUID matching expected."""
    if not isinstance(actual, str) or not actual.strip():
        return False
    try:
        return uuid.UUID(actual.strip()) == uuid.UUID(expected)
    except ValueError:
        return False
