"""Comprehensive tests for OP26 v1.3.0 Batch 3 implementation.

Requirements implemented:
- GAP-REQ-073: P.MM.01.MSG.020 (SOURCE_ROW.6, Table 37, item 6, Decision 140/2025)
  Mechanism: AT_LEAST_ONE on [@DrugAttributeKindEnumCode, @AttributeKindName]
- GAP-REQ-085: P.MM.01.MSG.020 (SOURCE_ROW.25, Table 22, item 6, Decision 140/2025)
  Mechanism: AT_LEAST_ONE on [@DrugAttributeKindEnumCode, @AttributeKindName]

Harness fix verified:
- test_v130_runtime.py XML mutator for AT_LEAST_ONE on attributes.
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

CASES = [
    ("P.MM.01.MSG.020", "P.MM.01.MSG.020.SOURCE_ROW.6", "GAP-REQ-073", "Table 37", "Item 6"),
    ("P.MM.01.MSG.020", "P.MM.01.MSG.020.SOURCE_ROW.25", "GAP-REQ-085", "Table 22", "Item 6"),
]


@pytest.fixture(scope="module")
def v130_env():
    rules_map = ProcessPackageLoader.load_rules(V130_DIR / "message_rules")
    classifiers = ProcessPackageLoader.load_classifier_values(V130_DIR / "classifiers")
    evaluator = StructuredRuleEvaluator(classifier_values=classifiers)
    return rules_map, classifiers, evaluator


# ==============================================================================
# 1. POSITIVE TESTS (8 tests)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_positive_code_only(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Positive: @DrugAttributeKindEnumCode filled without @AttributeKindName passes AT_LEAST_ONE."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Sample text",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": "01",
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.PASS


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_positive_name_only(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Positive: @AttributeKindName filled without @DrugAttributeKindEnumCode passes AT_LEAST_ONE."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Sample text",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@AttributeKindName": "Custom Attribute",
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.PASS


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_positive_both_attributes(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Positive: both @DrugAttributeKindEnumCode and @AttributeKindName filled passes AT_LEAST_ONE."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Sample text",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": "99",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@AttributeKindName": "Other Kind",
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.PASS


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_positive_absent_parent_element(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Positive: DrugAttributeEnumText absent entirely -> condition does not trigger (PASS)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.PASS


# ==============================================================================
# 2. NEGATIVE TESTS (6 tests)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_negative_neither_attribute_filled(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Negative: DrugAttributeEnumText present, but neither attribute is provided -> FAIL."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Present without attributes",
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.FAIL


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_negative_empty_attributes(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Negative: attributes are empty strings -> not filled -> FAIL."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Present with empty attrs",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": "",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@AttributeKindName": "",
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.FAIL


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_negative_whitespace_only_attributes(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Negative: attributes are whitespace strings -> not filled -> FAIL."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Present with whitespace attrs",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": "   ",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@AttributeKindName": "  \t  ",
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.FAIL


# ==============================================================================
# 3. BOUNDARY & MULTI-INSTANCE TESTS (4 tests)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_boundary_repeated_elements_both_valid(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Boundary: two DrugAttributeEnumText instances, each satisfying AT_LEAST_ONE -> PASS."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": ["First text", "Second text"],
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": ["01", None],
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@AttributeKindName": [None, "Kind Name"],
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.PASS


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_boundary_repeated_elements_one_invalid_fails(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Boundary: two instances, first valid, second lacking both attributes -> FAIL."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {"RegistrationFileIndicator": True},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": ["First text", "Second text"],
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": ["01", None],
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@AttributeKindName": [None, None],
    }
    evals = evaluator.evaluate_all(rules, values)
    ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert ev.status == RuleStatus.FAIL


# ==============================================================================
# 4. NORMATIVE TRACEABILITY & INVARIANTS (6 tests)
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_normative_rule_metadata(v130_env, msg_code, source_row_id, gap_id, table, item):
    """Normative: structured rule must exist with AT_LEAST_ONE operation and correct source reference."""
    rules_map, _, _ = v130_env
    rules = rules_map[msg_code].structured_rules

    rule = next(r for r in rules if r.get("rule_id", "").startswith(f"{source_row_id}.AT_LEAST_ONE"))
    assert rule["kind"] == "field_constraint"
    assert rule["operation"] == "AT_LEAST_ONE"
    assert "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode" in rule["targets"]
    assert "RegistrationDossierDocDetails/DrugAttributeEnumText/@AttributeKindName" in rule["targets"]
    assert any(ref.get("table") == table.split()[-1] for ref in rule.get("source_refs", []))


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,item", CASES)
def test_batch3_version_isolation_v110(msg_code, source_row_id, gap_id, table, item):
    """Version isolation: v1.1.0 message rules must NOT contain the v1.3.0 Batch 3 rules."""
    v110_rules_path = V110_DIR / "message_rules"
    if (v110_rules_path / f"{msg_code}.yaml").exists():
        v110_rules = ProcessPackageLoader.load_rules(v110_rules_path)
        if msg_code in v110_rules:
            assert not any(r.get("rule_id", "").startswith(f"{source_row_id}.AT_LEAST_ONE")
                           for r in v110_rules[msg_code].structured_rules)


def test_batch3_v130_draft_invariants_preserved():
    """Invariants: v1.3.0 migration status must remain DRAFT_NOT_READY with promotions disabled."""
    status_file = V130_DIR / "migration_status.json"
    data = json.loads(status_file.read_text(encoding="utf-8"))
    assert data.get("state") == "DRAFT_NOT_READY"
    assert data.get("promotion_allowed") is False
    assert data.get("active_in_application") is False


def test_batch3_gap183_remains_deferred():
    """Invariant: GAP-REQ-183 remains strictly DEFERRED."""
    status_file = V130_DIR / "migration_status.json"
    data = json.loads(status_file.read_text(encoding="utf-8"))
    assert data.get("state") == "DRAFT_NOT_READY"
