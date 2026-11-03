"""Comprehensive tests for OP26 v1.3.0 Batch 4 implementation.

Requirements:
- GAP-REQ-107: P.MM.01.MSG.023 (SOURCE_ROW.7, Table 25, item 7, Decision 140/2025)
  UnifiedCountryCode REQUIRED and FIXED codeListId="2021".
- GAP-REQ-111: P.MM.01.MSG.024 (SOURCE_ROW.4, Table 26, item 4, Decision 140/2025)
  UnifiedCountryCode REQUIRED and FIXED codeListId="2021".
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
INVALID_CODELISTS = ["1016", "2044", "0000", "", "INVALID"]

CASES = [
    ("P.MM.01.MSG.023", "P.MM.01.MSG.023.SOURCE_ROW.7", "GAP-REQ-107", "Table 25", "Item 7"),
    ("P.MM.01.MSG.024", "P.MM.01.MSG.024.SOURCE_ROW.4", "GAP-REQ-111", "Table 26", "Item 4"),
]


@pytest.fixture(scope="module")
def v130_env():
    rules_map = ProcessPackageLoader.load_rules(V130_DIR / "message_rules")
    classifiers = ProcessPackageLoader.load_classifier_values(V130_DIR / "classifiers")
    evaluator = StructuredRuleEvaluator(classifier_values=classifiers)
    return rules_map, classifiers, evaluator


# ==============================================================================
# 1. POSITIVE TESTS (10 tests: 5 member codes x 2 messages)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
@pytest.mark.parametrize("code", MEMBER_STATE_CODES)
def test_batch4_positive_required_and_fixed(v130_env, msg_code, source_row_id, gap_id, table, item, code):
    """Positive test: valid country code + codeListId='2021' passes both REQUIRED and FIXED."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": code,
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    req_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.REQUIRED"))
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    assert req_ev.status == RuleStatus.PASS
    assert fixed_ev.status == RuleStatus.PASS


# ==============================================================================
# 2. NEGATIVE TESTS: INVALID CODELIST (10 tests: 5 invalid codelists x 2 messages)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
@pytest.mark.parametrize("bad_list", INVALID_CODELISTS)
def test_batch4_negative_invalid_codelist(v130_env, msg_code, source_row_id, gap_id, table, item, bad_list):
    """Negative test: wrong codeListId fails FIXED constraint."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": "RU",
        "UnifiedCountryCode/@codeListId": bad_list,
    }
    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    assert fixed_ev.status == RuleStatus.FAIL


# ==============================================================================
# 3. NEGATIVE TESTS: MISSING/EMPTY REQUIRED (10 tests: 5 empty/missing variations x 2 messages)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
@pytest.mark.parametrize("empty_val", ["", "   ", None, "\t", "\n"])
def test_batch4_negative_empty_required(v130_env, msg_code, source_row_id, gap_id, table, item, empty_val):
    """Negative test: empty or whitespace-only UnifiedCountryCode fails REQUIRED constraint."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": empty_val,
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    req_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.REQUIRED"))
    assert req_ev.status == RuleStatus.FAIL


# ==============================================================================
# 4. BOUNDARY, APPLICABILITY & ISOLATION TESTS (10 tests)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch4_boundary_absent_element_fails_required(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Boundary test: completely omitted UnifiedCountryCode fails REQUIRED."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {}
    evals = evaluator.evaluate_all(rules, values)
    req_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.REQUIRED"))
    assert req_ev.status == RuleStatus.FAIL


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch4_boundary_absent_parent_fixed_not_failing(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Boundary test: when parent element is omitted, FIXED @codeListId does not fail falsely."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {}
    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    assert fixed_ev.status == RuleStatus.PASS


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch4_applicability_third_country_passes_batch4_rules(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Applicability test: in Batch 4 alone, third country (US) passes REQUIRED and FIXED 2021 (ENUM is Batch 5)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": "US",
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    req_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.REQUIRED"))
    fixed_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.FIXED"))
    assert req_ev.status == RuleStatus.PASS
    assert fixed_ev.status == RuleStatus.PASS


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch4_version_isolation_v110(msg_code, source_row_id, gap_id, table, item):
    """Version isolation: OP26 v1.1.0 message rules do not contain Batch 4 rule IDs."""
    v110_rules_dir = V110_DIR / "message_rules"
    if v110_rules_dir.exists():
        v110_rules = ProcessPackageLoader.load_rules(v110_rules_dir)
        for mc, r_def in v110_rules.items():
            for r in r_def.structured_rules:
                rid = r.get("rule_id", "")
                assert "REQUIRED_4a3b1109" not in rid
                assert "FIXED_77c29be1" not in rid
                assert "REQUIRED_7f9c32a1" not in rid
                assert "FIXED_83b4c10e" not in rid


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch4_draft_invariants_preserved(msg_code, source_row_id, gap_id, table, item):
    """Version isolation: OP26 v1.3.0 draft flags remain strictly safe and fail-closed."""
    status_path = V130_DIR / "migration_status.json"
    data = json.loads(status_path.read_text(encoding="utf-8"))
    assert data.get("state") == "DRAFT_NOT_READY"
    assert data.get("promotion_allowed") is False
    assert data.get("active_in_application") is False
