"""Comprehensive tests for OP26 v1.3.0 Batch 6 implementation.

Target Requirements:
Implemented (12 GAPs):
- GAP-REQ-052: P.MM.01.MSG.012 (SOURCE_ROW.14, Decision 140/2025 Table 18 item 14)
  CARDINALITY max 1 on RegistrationDossierDocDetails/AnyDetails.
- GAP-REQ-056: P.MM.01.MSG.016 (SOURCE_ROW.2, Decision 77/2026 Table 19 item 2)
  FIXED codeListId="2021" and CLASSIFIER on DrugApprovalApplicationDetails/UnifiedCountryCode.
- GAP-REQ-066: P.MM.01.MSG.017 (SOURCE_ROW.2, Decision 77/2026 Table 20 item 2)
  FIXED codeListId="2021" and CLASSIFIER on DrugApprovalApplicationDetails/UnifiedCountryCode.
- GAP-REQ-071: P.MM.01.MSG.020 (SOURCE_ROW.4 and SOURCE_ROW.23, Decision 140/2025 Table 22/37 item 4)
  FIXED codeListId="2021" on UnifiedCountryCode/@codeListId.
- GAP-REQ-096: P.MM.01.MSG.022 (SOURCE_ROW.2, Decision 77/2026 Table 24 item 2)
  FIXED codeListId="2021" and CLASSIFIER on DrugApprovalApplicationDetails/UnifiedCountryCode.
- GAP-REQ-123: P.MM.01.MSG.028 (SOURCE_ROW.9, Decision 140/2025 Table 30 item 9)
  FIXED codeListId="2021" and ENUM ['AM', 'BY', 'KG', 'KZ', 'RU'] on UnifiedCountryCode.
- GAP-REQ-126: P.MM.01.MSG.029 (SOURCE_ROW.3, Decision 140/2025 Table 31 item 3)
  FIXED codeListId="2021" and ENUM ['AM', 'BY', 'KG', 'KZ', 'RU'] on UnifiedCountryCode.
- GAP-REQ-133: P.MM.01.MSG.031 (SOURCE_ROW.4 and SOURCE_ROW.24, Decision 140/2025 Table 44/28 item 4)
  FIXED codeListId="2021" and ENUM ['AM', 'BY', 'KG', 'KZ', 'RU'] on UnifiedCountryCode.
- GAP-REQ-155: P.MM.01.MSG.032 (SOURCE_ROW.4, Decision 140/2025 Table 34 item 4)
  FIXED codeListId="2021" and ENUM ['AM', 'BY', 'KG', 'KZ', 'RU'] on UnifiedCountryCode.
- GAP-REQ-163: P.MM.01.MSG.033 (SOURCE_ROW.11, Decision 77/2026 Table 46 item 11)
  FIXED codeListId="2021" and ENUM ['AM', 'BY', 'KG', 'KZ', 'RU'] on DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/UnifiedCountryCode.
- GAP-REQ-210: P.MM.01.MSG.039 (SOURCE_ROW.1, Decision 140/2025 Table 50 item 1)
  FIXED codeListId="2021" and ENUM ['AM', 'BY', 'KG', 'KZ', 'RU'] on UnifiedCountryCode.
- GAP-REQ-211: P.MM.01.MSG.041 (SOURCE_ROW.2, Decision 140/2025 Table 51 item 2)
  FIXED codeListId="2021" and ENUM ['AM', 'BY', 'KG', 'KZ', 'RU'] on UnifiedCountryCode.

Preserved as Blocked / Deferred (4 GAPs):
- GAP-REQ-014: P.MM.01.MSG.001 (SOURCE_ROW.46) - Structural duality of SubstanceMeasureCode in R.HC.MM.01.001.
- GAP-REQ-040: P.MM.01.MSG.009 (SOURCE_ROW.1) - External registry transaction outcome required.
- GAP-REQ-043: P.MM.01.MSG.009 (SOURCE_ROW.4) - External registry transaction outcome required.
- GAP-REQ-053: P.MM.01.MSG.014 (SOURCE_ROW.3) - External cross-transaction state correlation (PRC.023 stage 06).
"""

from pathlib import Path
import json
import pytest

from eaeu_xml.application import EaeuXmlApplication
from eaeu_xml.process_packages.loader import ProcessPackageLoader
from eaeu_xml.process_packages.rules_engine import StructuredRuleEvaluator, RuleStatus

ROOT = Path(__file__).resolve().parents[2]
V130_DIR = ROOT / "P.MM.01_OP_26/versions/1.3.0"
V110_DIR = ROOT / "P.MM.01_OP_26"

MEMBER_STATE_CODES = ["AM", "BY", "KG", "KZ", "RU"]
INVALID_COUNTRY_CODES = ["US", "DE", "CN", "GB", "FR", "99", "XYZ", "UNKNOWN"]
INVALID_CODELISTS = ["1016", "2044", "0000", "", "INVALID", "P.CLS.001"]

# Member-state ENUM cases: (msg, source_row_id, gap_id, target_prefix, ancestors)
MEMBER_STATE_ENUM_CASES = [
    ("P.MM.01.MSG.028", "P.MM.01.MSG.028.SOURCE_ROW.9", "GAP-REQ-123", "UnifiedCountryCode", []),
    ("P.MM.01.MSG.029", "P.MM.01.MSG.029.SOURCE_ROW.3", "GAP-REQ-126", "UnifiedCountryCode", []),
    ("P.MM.01.MSG.031", "P.MM.01.MSG.031.SOURCE_ROW.4", "GAP-REQ-133", "UnifiedCountryCode", []),
    ("P.MM.01.MSG.031", "P.MM.01.MSG.031.SOURCE_ROW.24", "GAP-REQ-133", "UnifiedCountryCode", []),
    ("P.MM.01.MSG.032", "P.MM.01.MSG.032.SOURCE_ROW.4", "GAP-REQ-155", "UnifiedCountryCode", []),
    ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.11", "GAP-REQ-163", "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/UnifiedCountryCode", ["DrugApprovalApplicationDetails", "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails"]),
    ("P.MM.01.MSG.039", "P.MM.01.MSG.039.SOURCE_ROW.1", "GAP-REQ-210", "UnifiedCountryCode", []),
    ("P.MM.01.MSG.041", "P.MM.01.MSG.041.SOURCE_ROW.2", "GAP-REQ-211", "UnifiedCountryCode", []),
]

# World-country CLASSIFIER cases: (msg, source_row_id, gap_id, target_prefix, ancestors)
WORLD_CLASSIFIER_CASES = [
    ("P.MM.01.MSG.016", "P.MM.01.MSG.016.SOURCE_ROW.2", "GAP-REQ-056", "DrugApprovalApplicationDetails/UnifiedCountryCode", ["DrugApprovalApplicationDetails"]),
    ("P.MM.01.MSG.017", "P.MM.01.MSG.017.SOURCE_ROW.2", "GAP-REQ-066", "DrugApprovalApplicationDetails/UnifiedCountryCode", ["DrugApprovalApplicationDetails"]),
    ("P.MM.01.MSG.022", "P.MM.01.MSG.022.SOURCE_ROW.2", "GAP-REQ-096", "DrugApprovalApplicationDetails/UnifiedCountryCode", ["DrugApprovalApplicationDetails"]),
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
# 1. POSITIVE TESTS: MEMBER STATE ENUM & FIXED CODELIST
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", MEMBER_STATE_ENUM_CASES)
@pytest.mark.parametrize("code", MEMBER_STATE_CODES)
def test_batch6_positive_member_state_enum(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors, code):
    """Positive test: all 5 member state codes + codeListId='2021' pass FIXED and ENUM."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {p: None for p in ancestors}
    values[target_prefix] = code
    values[f"{target_prefix}/@codeListId"] = "2021"

    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    enum_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))

    assert fixed_ev.status == RuleStatus.PASS, f"{msg_code} FIXED failed for {code}"
    assert enum_ev.status == RuleStatus.PASS, f"{msg_code} ENUM failed for {code}"


# ==============================================================================
# 2. NEGATIVE TESTS: THIRD COUNTRIES & INVALID CODES REJECTED BY ENUM
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", MEMBER_STATE_ENUM_CASES)
@pytest.mark.parametrize("bad_code", INVALID_COUNTRY_CODES)
def test_batch6_negative_member_state_enum(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors, bad_code):
    """Negative test: third country codes and invalid codes fail the member state ENUM."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {p: None for p in ancestors}
    values[target_prefix] = bad_code
    values[f"{target_prefix}/@codeListId"] = "2021"

    evals = evaluator.evaluate_all(rules, values)
    enum_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))

    assert enum_ev.status == RuleStatus.FAIL, f"{msg_code} ENUM should reject {bad_code}"


# ==============================================================================
# 3. NEGATIVE TESTS: INVALID CODELIST REJECTED BY FIXED
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", MEMBER_STATE_ENUM_CASES)
@pytest.mark.parametrize("bad_codelist", INVALID_CODELISTS)
def test_batch6_negative_invalid_codelist_member_state(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors, bad_codelist):
    """Negative test: wrong codeListId is strictly rejected by FIXED rule."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {p: None for p in ancestors}
    values[target_prefix] = "RU"
    values[f"{target_prefix}/@codeListId"] = bad_codelist

    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))

    assert fixed_ev.status == RuleStatus.FAIL, f"{msg_code} FIXED should reject {bad_codelist}"


# ==============================================================================
# 4. POSITIVE & NEGATIVE TESTS: WORLD CLASSIFIER 2021 (GAP-REQ-056, 066, 096)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", WORLD_CLASSIFIER_CASES)
@pytest.mark.parametrize("code", ["RU", "BY", "KZ", "AM", "KG", "US", "DE", "CN"])
def test_batch6_positive_world_classifier(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors, code):
    """Positive test: countries in classifier 2021 pass FIXED and CLASSIFIER."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {p: None for p in ancestors}
    values[target_prefix] = code
    values[f"{target_prefix}/@codeListId"] = "2021"

    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    cls_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.CLASSIFIER"))

    assert fixed_ev.status == RuleStatus.PASS
    assert cls_ev.status == RuleStatus.PASS


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", WORLD_CLASSIFIER_CASES)
@pytest.mark.parametrize("invalid_code", ["XYZ", "99", "UNKNOWN", ""])
def test_batch6_negative_world_classifier_code(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors, invalid_code):
    """Negative test: code not in classifier 2021 is rejected."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {p: None for p in ancestors}
    values[target_prefix] = invalid_code
    values[f"{target_prefix}/@codeListId"] = "2021"

    evals = evaluator.evaluate_all(rules, values)
    cls_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.CLASSIFIER"))

    assert cls_ev.status == RuleStatus.FAIL


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", WORLD_CLASSIFIER_CASES)
@pytest.mark.parametrize("bad_list", INVALID_CODELISTS)
def test_batch6_negative_world_classifier_codelist(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors, bad_list):
    """Negative test: invalid codeListId fails FIXED constraint."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {p: None for p in ancestors}
    values[target_prefix] = "RU"
    values[f"{target_prefix}/@codeListId"] = bad_list

    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))

    assert fixed_ev.status == RuleStatus.FAIL


# ==============================================================================
# 5. GAP-REQ-071: MSG.020 FIXED CODELIST
# ==============================================================================

@pytest.mark.parametrize("source_row_id", ["P.MM.01.MSG.020.SOURCE_ROW.4", "P.MM.01.MSG.020.SOURCE_ROW.23"])
def test_batch6_gap071_positive(v130_env, source_row_id):
    """Positive test: codeListId='2021' passes GAP-REQ-071 FIXED rule."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.020"].structured_rules

    values = {
        "UnifiedCountryCode": "RU",
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    assert fixed_ev.status == RuleStatus.PASS


@pytest.mark.parametrize("source_row_id", ["P.MM.01.MSG.020.SOURCE_ROW.4", "P.MM.01.MSG.020.SOURCE_ROW.23"])
@pytest.mark.parametrize("bad_list", INVALID_CODELISTS)
def test_batch6_gap071_negative(v130_env, source_row_id, bad_list):
    """Negative test: invalid codeListId fails GAP-REQ-071 FIXED rule."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.020"].structured_rules

    values = {
        "UnifiedCountryCode": "RU",
        "UnifiedCountryCode/@codeListId": bad_list,
    }
    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    assert fixed_ev.status == RuleStatus.FAIL


# ==============================================================================
# 6. GAP-REQ-052: MSG.012 CARDINALITY ON AnyDetails (0..1)
# ==============================================================================

def test_batch6_gap052_positive_zero_instances(v130_env):
    """Positive: 0 instances of AnyDetails passes CARDINALITY (min=0, max=1)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.012"].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
    }
    evals = evaluator.evaluate_all(rules, values)
    card_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.012.SOURCE_ROW.14.CARDINALITY"))
    assert card_ev.status == RuleStatus.PASS


def test_batch6_gap052_positive_one_instance(v130_env):
    """Positive: 1 instance of AnyDetails passes CARDINALITY (min=0, max=1)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.012"].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/AnyDetails": [{"Sample": "XML"}],
    }
    evals = evaluator.evaluate_all(rules, values)
    card_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.012.SOURCE_ROW.14.CARDINALITY"))
    assert card_ev.status == RuleStatus.PASS


def test_batch6_gap052_negative_two_instances(v130_env):
    """Negative: 2 instances of AnyDetails fails CARDINALITY (max=1)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.012"].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/AnyDetails": [{"Sample": "XML1"}, {"Sample": "XML2"}],
    }
    evals = evaluator.evaluate_all(rules, values)
    card_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.012.SOURCE_ROW.14.CARDINALITY"))
    assert card_ev.status == RuleStatus.FAIL


# ==============================================================================
# 7. BOUNDARY TESTS: ABSENT OPTIONAL FIELDS
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", MEMBER_STATE_ENUM_CASES)
def test_batch6_boundary_absent_member_state_fields(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors):
    """Boundary test: when parent/target fields are absent, field constraints pass cleanly."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    evals = evaluator.evaluate_all(rules, {})
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    enum_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))

    assert fixed_ev.status == RuleStatus.PASS
    assert enum_ev.status == RuleStatus.PASS


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", WORLD_CLASSIFIER_CASES)
def test_batch6_boundary_absent_world_classifier_fields(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors):
    """Boundary test: absent country code fields pass optional CLASSIFIER / FIXED evaluation."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    evals = evaluator.evaluate_all(rules, {})
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    cls_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.CLASSIFIER"))

    assert fixed_ev.status == RuleStatus.PASS
    assert cls_ev.status == RuleStatus.PASS


# ==============================================================================
# 8. VERIFICATION OF BLOCKED GAPs (GAP-REQ-014, 040, 043, 053)
# ==============================================================================

BLOCKED_CASES = [
    ("GAP-REQ-014", "P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.46.DEFERRED", "UNRESOLVED_FIELD_BINDING"),
    ("GAP-REQ-040", "P.MM.01.MSG.009", "P.MM.01.MSG.009.SOURCE_ROW.1.DEFERRED", "CONTEXTUAL_OR_COMPOUND_REQUIREMENT"),
    ("GAP-REQ-043", "P.MM.01.MSG.009", "P.MM.01.MSG.009.SOURCE_ROW.4.DEFERRED", "CONTEXTUAL_OR_COMPOUND_REQUIREMENT"),
    ("GAP-REQ-053", "P.MM.01.MSG.014", "P.MM.01.MSG.014.SOURCE_ROW.3.DEFERRED", "CONTEXTUAL_OR_COMPOUND_REQUIREMENT"),
]


@pytest.mark.parametrize("gap_id,msg_code,expected_rule_id,expected_diagnostic", BLOCKED_CASES)
def test_batch6_blocked_gaps_remain_deferred(v130_env, gap_id, msg_code, expected_rule_id, expected_diagnostic):
    """Verify that unconfirmed / ambiguous / state-dependent GAPs remain strictly DEFERRED."""
    rules_map, _, _ = v130_env
    rules = rules_map[msg_code].structured_rules

    rule = next((r for r in rules if r.get("rule_id") == expected_rule_id), None)
    assert rule is not None, f"Expected deferred rule {expected_rule_id} not found in {msg_code}"
    assert rule.get("kind") in {"unresolved_normative_requirement", "external_context_constraint"}
    assert rule.get("diagnostic") == expected_diagnostic
    _, _, evaluator = v130_env
    assert evaluator.evaluate(rule, {}).status == RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT


# ==============================================================================
# 9. NORMATIVE TRACEABILITY & METADATA VERIFICATION
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_prefix,ancestors", MEMBER_STATE_ENUM_CASES)
def test_batch6_normative_source_refs_member_state(v130_env, msg_code, source_row_id, gap_id, target_prefix, ancestors):
    """Normative check: every implemented rule carries official Decision 140 / 77 source references."""
    rules_map, _, _ = v130_env
    rules = rules_map[msg_code].structured_rules

    fixed_rule = next(r for r in rules if r.get("rule_id", "").startswith(f"{source_row_id}.FIXED"))
    enum_rule = next(r for r in rules if r.get("rule_id", "").startswith(f"{source_row_id}.ENUM"))

    assert bool(fixed_rule.get("source_refs"))
    assert bool(enum_rule.get("source_refs"))
    assert any(ref.get("status") == "CONFIRMED" for ref in fixed_rule["source_refs"])
    assert any(ref.get("status") == "CONFIRMED" for ref in enum_rule["source_refs"])


# ==============================================================================
# 10. SYSTEM & REPOSITORY INVARIANTS
# ==============================================================================

def test_batch6_version_isolation_v110():
    """Version isolation: OP26 v1.1.0 message rules do not contain Batch 6 rule IDs."""
    v110_rules_dir = V110_DIR / "message_rules"
    if v110_rules_dir.exists():
        v110_rules = ProcessPackageLoader.load_rules(v110_rules_dir)
        for mc, r_def in v110_rules.items():
            for r in r_def.structured_rules:
                rid = r.get("rule_id", "")
                assert "BATCH6" not in rid
                assert "FIXED_a9142ec7" not in rid
                assert "CLASSIFIER_718e03e4" not in rid


def test_batch6_draft_invariants_preserved():
    """Safety invariant: OP26 v1.3.0 draft flags remain strictly safe and fail-closed."""
    status_path = V130_DIR / "migration_status.json"
    data = json.loads(status_path.read_text(encoding="utf-8"))
    assert data.get("state") == "DRAFT_NOT_READY"
    assert data.get("promotion_allowed") is False
    assert data.get("active_in_application") is False


def test_batch6_no_duplicate_rule_ids(v130_env):
    """Ensure no duplicate rule_id exists across any message rules."""
    rules_map, _, _ = v130_env
    all_rule_ids = set()
    for mc, r_def in rules_map.items():
        for r in r_def.structured_rules:
            rid = r.get("rule_id")
            assert rid not in all_rule_ids, f"Duplicate rule_id found: {rid} in {mc}"
            all_rule_ids.add(rid)
