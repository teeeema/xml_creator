"""Comprehensive tests for OP26 v1.3.0 Batch 5 implementation.

Requirements investigated:
- GAP-REQ-108: P.MM.01.MSG.023 (SOURCE_ROW.8, Table 25, item 8, Decision 140/2025)
  Normative restriction: csdo:UnifiedCountryCode must match EAEU member state code.
  Mechanism: ENUM on UnifiedCountryCode in {"AM", "BY", "KG", "KZ", "RU"}.
  Verdict: CONFIRMED and IMPLEMENTED.

- GAP-REQ-112: P.MM.01.MSG.024 (SOURCE_ROW.5, Table 26, item 5, Decision 140/2025)
  Normative restriction: csdo:UnifiedCountryCode must be filled AND match EAEU member state code.
  Mechanism: Compound rule (REQUIRED on UnifiedCountryCode + ENUM in {"AM", "BY", "KG", "KZ", "RU"}).
  Verdict: CONFIRMED and IMPLEMENTED.

- GAP-REQ-183: P.MM.01.MSG.034 (SOURCE_ROW.26, Table 47, item 26, Decision 77/2026)
  Normative ambiguity: SubstanceMeasureCode attribute occurs identically in two branches:
    1) DosageUnitMeasure/@SubstanceMeasureCode (2.4.1.3, positional order in Table 47)
    2) SubstanceMeasure/@SubstanceMeasureCode (2.4.2.6, semantic match for active substance 2044)
  Verdict: INSUFFICIENT DATA / SOURCE_BLOCKED. Unresolved field binding preserved as DEFERRED.
"""

from types import SimpleNamespace
from pathlib import Path
import json
import pytest

from eaeu_xml.application import EaeuXmlApplication
from eaeu_xml.process_packages import GenerationMode
from eaeu_xml.process_packages.loader import ProcessPackageLoader
from eaeu_xml.process_packages.models import ProcessPackage, MessageDefinition
from eaeu_xml.process_packages.rules_engine import StructuredRuleEvaluator, RuleStatus
from eaeu_xml.process_packages.body import StructuredProcessBodyProvider

ROOT = Path(__file__).resolve().parents[2]
V130_DIR = ROOT / "P.MM.01_OP_26/versions/1.3.0"
V110_DIR = ROOT / "P.MM.01_OP_26"

MEMBER_STATE_CODES = ["AM", "BY", "KG", "KZ", "RU"]
INVALID_COUNTRY_CODES = ["US", "DE", "CN", "GB", "FR", "99", "XYZ", "UNKNOWN"]
CASE_SENSITIVE_CODES = ["ru", "am", "by", "kz", "kg"]
NON_ALPHA2_CODES = ["RUS", "ARM", "BLR", "KAZ", "KGZ", "643", "051", "112"]

CASES = [
    ("P.MM.01.MSG.023", "P.MM.01.MSG.023.SOURCE_ROW.8", "GAP-REQ-108", "Table 25", "Item 8"),
    ("P.MM.01.MSG.024", "P.MM.01.MSG.024.SOURCE_ROW.5", "GAP-REQ-112", "Table 26", "Item 5"),
]


@pytest.fixture(scope="module")
def v130_env():
    rules_map = ProcessPackageLoader.load_rules(V130_DIR / "message_rules")
    classifiers = ProcessPackageLoader.load_classifier_values(V130_DIR / "classifiers")
    evaluator = StructuredRuleEvaluator(classifier_values=classifiers)
    return rules_map, classifiers, evaluator


@pytest.fixture()
def app(tmp_path):
    return EaeuXmlApplication(ROOT, drafts_root=tmp_path / "drafts")


# ==============================================================================
# 1. POSITIVE TESTS (Every valid EAEU Member State code)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
@pytest.mark.parametrize("member_code", MEMBER_STATE_CODES)
def test_batch5_positive_member_state_codes(v130_env, msg_code, source_row_id, gap_id, table, item, member_code):
    """Positive test: each EAEU member state code (AM, BY, KG, KZ, RU) passes ENUM validation."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": member_code,
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.PASS, f"{gap_id} ({table}, {item}) failed for member state {member_code}"


@pytest.mark.parametrize("member_code", MEMBER_STATE_CODES)
def test_batch5_positive_msg024_compound_required(v130_env, member_code):
    """Positive test: GAP-REQ-112 compound requirement (REQUIRED + ENUM) passes when member code is populated."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.024"].structured_rules

    values = {
        "UnifiedCountryCode": member_code,
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    req_ev = next(e for e in evals if e.rule_id and ("SOURCE_ROW.5.REQUIRED" in e.rule_id or "SOURCE_ROW.4.REQUIRED" in e.rule_id))
    enum_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.024.SOURCE_ROW.5.ENUM"))

    assert req_ev.status == RuleStatus.PASS, f"GAP-REQ-112 REQUIRED failed for {member_code}"
    assert enum_ev.status == RuleStatus.PASS, f"GAP-REQ-112 ENUM failed for {member_code}"


# ==============================================================================
# 2. NEGATIVE TESTS (Non-member countries, invalid codes, empty strings)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
@pytest.mark.parametrize("invalid_code", INVALID_COUNTRY_CODES)
def test_batch5_negative_non_member_country_codes(v130_env, msg_code, source_row_id, gap_id, table, item, invalid_code):
    """Negative test: Non-member country codes (US, DE, CN, etc.) FAIL the EAEU ENUM check."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": invalid_code,
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.FAIL, f"{gap_id} ({table}, {item}) unexpectedly PASSED for non-member {invalid_code}"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch5_negative_empty_country_code(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Negative test: Empty string value fails validation."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": "",
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.FAIL, f"{gap_id} ({table}, {item}) unexpectedly PASSED for empty string"


def test_batch5_negative_msg024_missing_required(v130_env):
    """Negative test: Missing UnifiedCountryCode in MSG.024 fails the REQUIRED constraint of GAP-REQ-112."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.024"].structured_rules

    values = {}
    evals = evaluator.evaluate_all(rules, values)
    req_ev = next(e for e in evals if e.rule_id and ("SOURCE_ROW.5.REQUIRED" in e.rule_id or "SOURCE_ROW.4.REQUIRED" in e.rule_id))
    assert req_ev.status == RuleStatus.FAIL, "GAP-REQ-112 REQUIRED should FAIL when UnifiedCountryCode is absent"


# ==============================================================================
# 3. BOUNDARY TESTS (Case sensitivity, format length, whitespace, absence)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
@pytest.mark.parametrize("lower_code", CASE_SENSITIVE_CODES)
def test_batch5_boundary_lowercase_rejected(v130_env, msg_code, source_row_id, gap_id, table, item, lower_code):
    """Boundary test: Lowercase member state codes ('ru', 'kz') are rejected (codes are strictly uppercase)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": lower_code,
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.FAIL, f"{gap_id} allowed lowercase code {lower_code}"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
@pytest.mark.parametrize("non_alpha2", NON_ALPHA2_CODES)
def test_batch5_boundary_non_alpha2_rejected(v130_env, msg_code, source_row_id, gap_id, table, item, non_alpha2):
    """Boundary test: 3-letter ISO codes (RUS, KAZ) and numeric codes (643, 051) are rejected."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": non_alpha2,
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.FAIL, f"{gap_id} allowed non-alpha2 code {non_alpha2}"


def test_batch5_boundary_msg023_absent_country_passes_enum(v130_env):
    """Boundary test: For MSG.023, ENUM alone passes when element is absent (filling is separate row 7)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.023"].structured_rules

    values = {}
    evals = evaluator.evaluate_all(rules, values)
    enum_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.023.SOURCE_ROW.8.ENUM"))
    assert enum_ev.status == RuleStatus.PASS, "ENUM on MSG.023 should evaluate to PASS when element is absent"


# ==============================================================================
# 4. APPLICABILITY & PIPELINE VALIDATION TESTS
# ==============================================================================

def test_batch5_applicability_body_provider_validation(v130_env):
    """Applicability test: StructuredProcessBodyProvider validates bodies end-to-end with rule evaluations."""
    rules_map, classifiers, _ = v130_env
    structures = ProcessPackageLoader.load_structures(V130_DIR / "structures")
    provider = StructuredProcessBodyProvider(SimpleNamespace(rules=rules_map, classifier_values=classifiers))

    structure_003 = structures[("R.HC.MM.01.003", "1.3.0")]
    messages_raw = json.loads((V130_DIR / "messages.yaml").read_text(encoding="utf-8"))["messages"]
    msg_dict = {m["message_code"]: MessageDefinition(message_code=m["message_code"], name=m["name"], structure_id=m["structure_id"]) for m in messages_raw}
    message_023 = msg_dict["P.MM.01.MSG.023"]

    # Positive body validation
    pos_values = {
        "ApplicationId": "APP-2026-001",
        "DocAgreementIndicator": True,
        "RegistrationDossierDocDetails": {
            "DocName": "Согласование экспертного отчета",
            "DocCreationDate": "2026-10-23",
            "DocCopyBinaryText": "JVBERi0xLjQK...",
            "DocCopyBinaryText/@mediaTypeCode": "pdf",
        },
        "UnifiedCountryCode": "RU",
        "UnifiedCountryCode/@codeListId": "2021",
    }
    validation = provider.validate_body(message_023, structure_003, pos_values, mode=GenerationMode.TEST)
    ev_023 = next(e for e in validation.rule_evaluations if e.rule_id.startswith("P.MM.01.MSG.023.SOURCE_ROW.8.ENUM"))
    assert ev_023.status == RuleStatus.PASS

    # Negative body validation (foreign non-member country)
    neg_values = dict(pos_values, UnifiedCountryCode="US")
    neg_validation = provider.validate_body(message_023, structure_003, neg_values, mode=GenerationMode.TEST)
    neg_ev_023 = next(e for e in neg_validation.rule_evaluations if e.rule_id.startswith("P.MM.01.MSG.023.SOURCE_ROW.8.ENUM"))
    assert neg_ev_023.status == RuleStatus.FAIL


# ==============================================================================
# 5. MULTI-INSTANCE & DETERMINISM TESTS
# ==============================================================================

@pytest.mark.parametrize("seq", [
    ["RU", "BY", "KZ", "KG", "AM"],
    ["AM", "KG", "KZ", "BY", "RU"],
    ["RU", "US", "RU", "DE", "BY"],
])
def test_batch5_multi_instance_evaluation_determinism(v130_env, seq):
    """Multi-instance test: Sequential evaluations yield identical, deterministic results per instance."""
    rules_map, _, evaluator = v130_env
    rules_023 = rules_map["P.MM.01.MSG.023"].structured_rules

    results = []
    for code in seq:
        values = {"UnifiedCountryCode": code}
        evals = evaluator.evaluate_all(rules_023, values)
        ev = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.023.SOURCE_ROW.8.ENUM"))
        results.append(ev.status)

    expected = [RuleStatus.PASS if c in MEMBER_STATE_CODES else RuleStatus.FAIL for c in seq]
    assert results == expected


# ==============================================================================
# 6. VERSION ISOLATION & INVARIANTS TESTS
# ==============================================================================

def test_batch5_version_isolation_v110_not_polluted():
    """Version isolation: OP26 v1.1.0 must NOT contain Batch 5 compiled rule IDs."""
    v110_rules_dir = V110_DIR / "message_rules"
    if v110_rules_dir.exists():
        v110_rules = ProcessPackageLoader.load_rules(v110_rules_dir)
        for msg_code, r_def in v110_rules.items():
            for r in r_def.structured_rules:
                rid = r.get("rule_id", "")
                assert "ENUM_6a5f2c89" not in rid, f"v1.1.0 polluted with {rid}"
                assert "REQUIRED_1e29f2e7" not in rid, f"v1.1.0 polluted with {rid}"
                assert "ENUM_05bcb3ff" not in rid, f"v1.1.0 polluted with {rid}"


def test_batch5_v130_draft_invariants_preserved():
    """Version isolation: OP26 v1.3.0 draft flags remain strictly safe and fail-closed."""
    status_path = V130_DIR / "migration_status.json"
    data = json.loads(status_path.read_text(encoding="utf-8"))
    assert data.get("state") == "DRAFT_NOT_READY", "v1.3.0 state must remain DRAFT_NOT_READY"
    assert data.get("promotion_allowed") is False, "promotion_allowed must remain False"
    assert data.get("active_in_application") is False, "active_in_application must remain False"

    process_path = V130_DIR / "process.yaml"
    proc_data = ProcessPackageLoader._read(process_path)
    assert proc_data.get("status") == "DRAFT_NOT_READY"

    root_process_path = V110_DIR / "process.yaml"
    root_proc_data = ProcessPackageLoader._read(root_process_path)
    assert root_proc_data.get("active_profile") == "current", "v1.1.0 must remain default profile"


# ==============================================================================
# 7. NORMATIVE BLOCKER PRESERVATION TESTS (GAP-REQ-183)
# ==============================================================================

def test_batch5_gap183_remains_blocked_with_source_reason():
    """Blocker test: GAP-REQ-183 in MSG.034 must REMAIN DEFERRED due to structural ambiguity."""
    rules_map = ProcessPackageLoader.load_rules(V130_DIR / "message_rules")
    msg034_rules = rules_map["P.MM.01.MSG.034"].structured_rules

    # Find row 26 deferred rule
    row26_deferred = [r for r in msg034_rules if r.get("source_row_id") == "P.MM.01.MSG.034.SOURCE_ROW.26"]
    assert len(row26_deferred) == 1, "SOURCE_ROW.26 in MSG.034 must have exactly 1 rule entry"
    r = row26_deferred[0]
    assert r.get("kind") == "unresolved_normative_requirement", "GAP-REQ-183 must remain unresolved"
    assert r.get("diagnostic") == "UNRESOLVED_FIELD_BINDING", "GAP-REQ-183 diagnostic must remain UNRESOLVED_FIELD_BINDING"
    assert r.get("evaluation_status") == "EXTERNAL_CONTEXT_REQUIRED"
    assert r.get("rule_id") == "P.MM.01.MSG.034.SOURCE_ROW.26.DEFERRED"
