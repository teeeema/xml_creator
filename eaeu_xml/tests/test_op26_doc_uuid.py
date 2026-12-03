"""Independent known-answer and edge-case tests for DocUUId (Decision No. 140/2025, Section 11)."""

from __future__ import annotations

import base64
from pathlib import Path
import uuid

import pytest

from eaeu_xml.application import DevelopmentCatalogHarness
from eaeu_xml.process_packages.doc_uuid import (
    DOC_UUID_NORMATIVE_BLOCKER,
    NIL_UUID,
    compute_doc_uuid_from_base64,
    compute_doc_uuid_from_bytes,
    compute_doc_uuid_from_xml,
    is_matching_doc_uuid,
)
from eaeu_xml.process_packages.rules_engine import RuleStatus, StructuredRuleEvaluator


ROOT = Path(__file__).resolve().parents[2]
V130 = ROOT / "P.MM.01_OP_26" / "versions" / "1.3.0"

# Precomputed independently using ISO/IEC 9834-8 UUIDv5(nil, lowercase_sha1_hex)
KAT_EMPTY = "326ebd64-4ea6-502f-a6e9-b4e0ebc1284f"
KAT_HELLO = "1d3e92f1-c9a2-5a61-b915-523cb263bfd5"
KAT_HELLO_1BYTE = "c7e99a6e-cb79-5c8d-a18d-7c1885dc5a30"
KAT_BINARY_0_255 = "eb9767c4-21a0-54e8-bb71-34bd4df3ea58"
KAT_XML_SAMPLE = "19e45946-1ad2-57e2-b5f2-1576fff6367e"


def test_nil_uuid_constant():
    assert str(NIL_UUID) == "00000000-0000-0000-0000-000000000000"


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (b"", KAT_EMPTY),
        (b"hello", KAT_HELLO),
        (b"hellp", KAT_HELLO_1BYTE),
        (bytes(range(256)), KAT_BINARY_0_255),
        (b"<Doc><Id>1</Id></Doc>", KAT_XML_SAMPLE),
    ],
)
def test_doc_uuid_from_bytes_known_answers_and_version_variant(payload: bytes, expected: str):
    actual = compute_doc_uuid_from_bytes(payload)
    assert actual == expected
    parsed = uuid.UUID(actual)
    assert parsed.version == 5
    assert parsed.variant == uuid.RFC_4122


def test_doc_uuid_determinism_and_sensitivity():
    first = compute_doc_uuid_from_bytes(b"hello")
    second = compute_doc_uuid_from_bytes(b"hello")
    assert first == second == KAT_HELLO
    assert compute_doc_uuid_from_bytes(b"hellp") == KAT_HELLO_1BYTE
    assert first != KAT_HELLO_1BYTE


def test_doc_uuid_from_base64_and_xml_known_answers():
    b64_hello = base64.b64encode(b"hello").decode("ascii")
    assert compute_doc_uuid_from_base64(b64_hello) == KAT_HELLO
    assert compute_doc_uuid_from_base64(b64_hello.encode("ascii")) == KAT_HELLO

    b64_binary = base64.b64encode(bytes(range(256))).decode("ascii")
    assert compute_doc_uuid_from_base64(b64_binary) == KAT_BINARY_0_255

    assert compute_doc_uuid_from_xml("<Doc><Id>1</Id></Doc>") == KAT_XML_SAMPLE
    assert compute_doc_uuid_from_xml(b"<Doc><Id>1</Id></Doc>") == KAT_XML_SAMPLE


@pytest.mark.parametrize("bad_b64", ["", "   ", "not!valid!base64", "abc", "SGVsbG8===", b"\xff\xfe"])
def test_doc_uuid_from_base64_rejects_invalid_payloads(bad_b64):
    with pytest.raises(ValueError):
        compute_doc_uuid_from_base64(bad_b64)


def test_doc_uuid_rejects_wrong_types_and_empty_xml():
    with pytest.raises(TypeError):
        compute_doc_uuid_from_bytes("hello")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        compute_doc_uuid_from_base64(12345)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        compute_doc_uuid_from_xml("   ")


def test_is_matching_doc_uuid_accepts_valid_and_rejects_mismatch():
    assert is_matching_doc_uuid(KAT_HELLO, KAT_HELLO)
    assert is_matching_doc_uuid(KAT_HELLO.upper(), KAT_HELLO)
    assert not is_matching_doc_uuid(KAT_HELLO_1BYTE, KAT_HELLO)
    assert not is_matching_doc_uuid("not-a-uuid", KAT_HELLO)
    assert not is_matching_doc_uuid("", KAT_HELLO)
    assert not is_matching_doc_uuid(None, KAT_HELLO)


def test_doc_uuid_rule_missing_payload_blocks_as_external_context():
    rule = {
        "kind": "doc_uuid_v5",
        "rule_id": "test-doc-uuid",
        "target": "RegistrationDossierDocDetails/DocUUId",
        "ancestors": ["RegistrationDossierDocDetails"],
        "binary_source": "RegistrationDossierDocDetails/DocCopyBinaryText",
        "xml_sources": ["RegistrationDossierDocDetails/AnyDetails"],
    }
    evaluator = StructuredRuleEvaluator({})
    missing_payload = evaluator.evaluate(
        rule,
        {
            "RegistrationDossierDocDetails": "",
            "RegistrationDossierDocDetails/DocUUId": KAT_HELLO,
        },
    )
    assert missing_payload.status is RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT

    wrong_uuid = evaluator.evaluate(
        rule,
        {
            "RegistrationDossierDocDetails": "",
            "RegistrationDossierDocDetails/DocUUId": KAT_HELLO_1BYTE,
            "RegistrationDossierDocDetails/DocCopyBinaryText": base64.b64encode(b"hello").decode("ascii"),
        },
    )
    assert wrong_uuid.status is RuleStatus.FAIL

    valid_uuid = evaluator.evaluate(
        rule,
        {
            "RegistrationDossierDocDetails": "",
            "RegistrationDossierDocDetails/DocUUId": KAT_HELLO,
            "RegistrationDossierDocDetails/DocCopyBinaryText": base64.b64encode(b"hello").decode("ascii"),
        },
    )
    assert valid_uuid.status is RuleStatus.PASS


def test_doc_uuid_survives_xml_import_export_roundtrip():
    with DevelopmentCatalogHarness(V130) as harness:
        message = "P.MM.01.MSG.012"
        values = harness.fill(message)
        b64 = base64.b64encode(b"hello").decode("ascii")
        values["RegistrationDossierDocDetails/DocCopyBinaryText"] = b64
        values["RegistrationDossierDocDetails/DocUUId"] = KAT_HELLO
        xml = harness.export_body(message, values)
        imported = harness.import_body(message, xml)
        assert imported["values"]["RegistrationDossierDocDetails/DocUUId"] in (KAT_HELLO, [KAT_HELLO])
        assert imported["validation"].is_valid


def test_doc_uuid_strict_normative_mode_fails_closed_and_test_mode_records_uncertainty():
    rule = {
        "kind": "doc_uuid_v5",
        "rule_id": "test-doc-uuid-uncertainty",
        "target": "RegistrationDossierDocDetails/DocUUId",
        "ancestors": ["RegistrationDossierDocDetails"],
        "binary_source": "RegistrationDossierDocDetails/DocCopyBinaryText",
        "xml_sources": ["RegistrationDossierDocDetails/AnyDetails"],
    }
    values = {
        "RegistrationDossierDocDetails": "",
        "RegistrationDossierDocDetails/DocUUId": KAT_HELLO,
        "RegistrationDossierDocDetails/DocCopyBinaryText": base64.b64encode(b"hello").decode("ascii"),
    }
    strict_eval = StructuredRuleEvaluator({}, strict_normative_mode=True).evaluate(rule, values)
    assert strict_eval.status is RuleStatus.NOT_EVALUATED_EXTERNAL_REFERENCE
    assert strict_eval.normative_uncertainty == DOC_UUID_NORMATIVE_BLOCKER

    test_eval = StructuredRuleEvaluator({}, strict_normative_mode=False).evaluate(rule, values)
    assert test_eval.status is RuleStatus.PASS
    assert test_eval.normative_uncertainty == DOC_UUID_NORMATIVE_BLOCKER
