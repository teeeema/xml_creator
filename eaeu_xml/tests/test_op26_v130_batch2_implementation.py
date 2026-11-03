"""Comprehensive tests for OP26 v1.3.0 Batch 2 implementation.

Requirements implemented:
- GAP-REQ-140: P.MM.01.MSG.031 (SOURCE_ROW.16, REQ 16, Table 44, Decision 140/2025)
  Mechanism: ENUM on DrugAttributeKindEnumCode in {"01", "02", "03", "04", "99"}
- GAP-REQ-151: P.MM.01.MSG.031 (SOURCE_ROW.36, REQ 16, Table 28, Decision 140/2025)
  Mechanism: ENUM on DrugAttributeKindEnumCode in {"01", "02", "03", "04", "99"}
- GAP-REQ-142: P.MM.01.MSG.031 (SOURCE_ROW.19, REQ 19, Table 44, Decision 140/2025)
  Mechanism: CARDINALITY on AnyDetails (max_occurs: 1)
- GAP-REQ-153: P.MM.01.MSG.031 (SOURCE_ROW.39, REQ 19, Table 28, Decision 140/2025)
  Mechanism: CARDINALITY on AnyDetails (max_occurs: 1)

Blocked requirements noted:
- GAP-REQ-073, GAP-REQ-085: Marked ENGINE_CAPABILITY_BLOCKED due to
  attribute handling in XML mutation test harness (structure.imported_namespaces[None]).
"""

from pathlib import Path
import pytest
import yaml

from eaeu_xml.application import EaeuXmlApplication
from eaeu_xml.process_packages.loader import ProcessPackageLoader
from eaeu_xml.process_packages.rules_engine import StructuredRuleEvaluator, RuleStatus

ROOT = Path(__file__).resolve().parents[2]
V130_DIR = ROOT / "P.MM.01_OP_26/versions/1.3.0"
V110_DIR = ROOT / "P.MM.01_OP_26"

ENUM_CASES = [
    ("P.MM.01.MSG.031", "P.MM.01.MSG.031.SOURCE_ROW.16", "GAP-REQ-140", "Table 44", "Operation 56"),
    ("P.MM.01.MSG.031", "P.MM.01.MSG.031.SOURCE_ROW.36", "GAP-REQ-151", "Table 28", "Operation 40"),
]

CARDINALITY_CASES = [
    ("P.MM.01.MSG.031", "P.MM.01.MSG.031.SOURCE_ROW.19", "GAP-REQ-142", "Table 44", "Operation 56"),
    ("P.MM.01.MSG.031", "P.MM.01.MSG.031.SOURCE_ROW.39", "GAP-REQ-153", "Table 28", "Operation 40"),
]

VALID_ENUM_CODES = ["01", "02", "03", "04", "99"]
INVALID_ENUM_CODES = ["00", "05", "10", "98", "UNKNOWN", ""]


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
# 1. POSITIVE TESTS
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", ENUM_CASES)
@pytest.mark.parametrize("valid_code", VALID_ENUM_CODES)
def test_batch2_positive_enum_valid_codes(v130_env, msg_code, source_row_id, gap_id, table, op, valid_code):
    """Positive test: ENUM rule passes for each valid code 01, 02, 03, 04, 99."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Описание реквизита",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": valid_code,
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.PASS, f"{gap_id} ({table}, {op}) failed for valid code {valid_code}"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", CARDINALITY_CASES)
def test_batch2_positive_cardinality_single_element(v130_env, msg_code, source_row_id, gap_id, table, op):
    """Positive test: CARDINALITY max 1 passes when exactly one AnyDetails element is present."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {},
        "RegistrationDossierDocDetails/AnyDetails": "<xml-content/>",
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.CARDINALITY"))
    assert target_ev.status == RuleStatus.PASS, f"{gap_id} ({table}, {op}) failed with 1 AnyDetails"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", CARDINALITY_CASES)
def test_batch2_positive_cardinality_zero_elements(v130_env, msg_code, source_row_id, gap_id, table, op):
    """Positive test: CARDINALITY max 1 passes when AnyDetails is absent (0 elements <= 1)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {},
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.CARDINALITY"))
    assert target_ev.status == RuleStatus.PASS, f"{gap_id} ({table}, {op}) failed with absent AnyDetails"


# ==============================================================================
# 2. NEGATIVE TESTS
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", ENUM_CASES)
@pytest.mark.parametrize("invalid_code", INVALID_ENUM_CODES)
def test_batch2_negative_enum_invalid_code(v130_env, msg_code, source_row_id, gap_id, table, op, invalid_code):
    """Negative test: ENUM fails when DrugAttributeKindEnumCode has unauthorized values."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Описание",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": invalid_code,
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.FAIL, f"{gap_id} ({table}, {op}) expected FAIL for code {invalid_code}"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", CARDINALITY_CASES)
def test_batch2_negative_cardinality_two_elements(v130_env, msg_code, source_row_id, gap_id, table, op):
    """Negative test: CARDINALITY max 1 fails when AnyDetails contains 2 instances."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {},
        "RegistrationDossierDocDetails/AnyDetails": ["<doc1/>", "<doc2/>"],
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.CARDINALITY"))
    assert target_ev.status == RuleStatus.FAIL, f"{gap_id} ({table}, {op}) expected FAIL for 2 AnyDetails"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", CARDINALITY_CASES)
def test_batch2_negative_cardinality_three_elements(v130_env, msg_code, source_row_id, gap_id, table, op):
    """Negative test: CARDINALITY max 1 fails when AnyDetails contains 3 instances."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {},
        "RegistrationDossierDocDetails/AnyDetails": ["<doc1/>", "<doc2/>", "<doc3/>"],
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.CARDINALITY"))
    assert target_ev.status == RuleStatus.FAIL, f"{gap_id} ({table}, {op}) expected FAIL for 3 AnyDetails"


# ==============================================================================
# 3. BOUNDARY TESTS
# ==============================================================================

@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", ENUM_CASES)
def test_batch2_boundary_enum_absent_parent(v130_env, msg_code, source_row_id, gap_id, table, op):
    """Boundary test: ENUM rule passes when parent DrugAttributeEnumText is completely absent."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    evals = evaluator.evaluate_all(rules, {})
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.PASS, f"{gap_id} expected PASS on absent parent"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", ENUM_CASES)
def test_batch2_boundary_enum_absent_attribute(v130_env, msg_code, source_row_id, gap_id, table, op):
    """Boundary test: ENUM rule passes when DrugAttributeEnumText is present but code attribute is absent."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "RegistrationDossierDocDetails": {},
        "RegistrationDossierDocDetails/DrugAttributeEnumText": "Текст без атрибута кода",
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@AttributeKindName": "Произвольное наименование",
    }
    evals = evaluator.evaluate_all(rules, values)
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.ENUM"))
    assert target_ev.status == RuleStatus.PASS, f"{gap_id} expected PASS when code attr is absent"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,table,op", CARDINALITY_CASES)
def test_batch2_boundary_cardinality_absent_parent(v130_env, msg_code, source_row_id, gap_id, table, op):
    """Boundary test: CARDINALITY passes when parent RegistrationDossierDocDetails is absent."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    evals = evaluator.evaluate_all(rules, {})
    target_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith(f"{source_row_id}.CARDINALITY"))
    assert target_ev.status == RuleStatus.PASS, f"{gap_id} expected PASS on absent parent"


# ==============================================================================
# 4. MULTI-INSTANCE CONTEXT TESTS
# ==============================================================================

def test_batch2_multi_instance_enum_all_pass(v130_env):
    """Context test: multiple documents and attributes with valid enum codes all pass."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.031"].structured_rules

    values = {
        "RegistrationDossierDocDetails": [None, None],
        "RegistrationDossierDocDetails/DrugAttributeEnumText": [["attr1"], ["attr2"]],
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": [["01"], ["02"]],
    }
    evals = evaluator.evaluate_all(rules, values)
    ev16 = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.16.ENUM"))
    ev36 = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.36.ENUM"))
    assert ev16.status == RuleStatus.PASS
    assert ev36.status == RuleStatus.PASS


def test_batch2_multi_instance_enum_partial_fail(v130_env):
    """Context test: if one instance has an invalid enum code, ENUM rule fails."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.031"].structured_rules

    values = {
        "RegistrationDossierDocDetails": [None, None],
        "RegistrationDossierDocDetails/DrugAttributeEnumText": [["attr1"], ["attr2"]],
        "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": [["01"], ["INVALID_CODE"]],
    }
    evals = evaluator.evaluate_all(rules, values)
    ev16 = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.16.ENUM"))
    assert ev16.status == RuleStatus.FAIL


def test_batch2_multi_doc_cardinality_all_pass(v130_env):
    """Context test: multiple documents each having at most 1 AnyDetails pass."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.031"].structured_rules

    values = {
        "RegistrationDossierDocDetails": [None, None],
        "RegistrationDossierDocDetails/AnyDetails": [
            ["<doc1/>"],
            ["<doc2/>"],
        ],
    }
    evals = evaluator.evaluate_all(rules, values)
    ev19 = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.19.CARDINALITY"))
    ev39 = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.39.CARDINALITY"))
    assert ev19.status == RuleStatus.PASS
    assert ev39.status == RuleStatus.PASS


def test_batch2_multi_doc_cardinality_one_exceeds(v130_env):
    """Context test: if one document has 2 AnyDetails, CARDINALITY fails."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.031"].structured_rules

    values = {
        "RegistrationDossierDocDetails": [None, None],
        "RegistrationDossierDocDetails/AnyDetails": [
            ["<doc1/>"],
            ["<doc2a/>", "<doc2b/>"],
        ],
    }
    evals = evaluator.evaluate_all(rules, values)
    ev19 = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.19.CARDINALITY"))
    ev39 = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.39.CARDINALITY"))
    assert ev19.status == RuleStatus.FAIL
    assert ev39.status == RuleStatus.FAIL


# ==============================================================================
# 5. VERSION ISOLATION TESTS
# ==============================================================================

def test_batch2_version_isolation_op26_default_is_v110(app):
    """Version isolation: OP26 default version is strictly 1.1.0."""
    engine = app._engine("P.MM.01")
    assert engine.package.profile.process_version == "1.1.0"


def test_batch2_version_isolation_draft_readiness():
    """Version isolation: OP26 v1.3.0 retains DRAFT_NOT_READY and is not promoted."""
    process_path = V130_DIR / "process.yaml"
    with open(process_path, "r", encoding="utf-8") as f:
        pkg = yaml.safe_load(f)

    status = pkg.get("status")
    assert status == "DRAFT_NOT_READY"

    profile_path = V130_DIR / "version_profiles/current.yaml"
    with open(profile_path, "r", encoding="utf-8") as f:
        prof = yaml.safe_load(f)
    assert prof.get("draft") is True
    assert prof.get("readiness") == "NOT_READY"


def test_batch2_version_isolation_v110_rules_unaffected():
    """Version isolation: MSG.031 is absent from v1.1.0; v1.1.0 rules are completely unaffected."""
    v110_rules = ProcessPackageLoader.load_rules(V110_DIR / "message_rules")
    # MSG.031 is a new message introduced in v1.3.0 and does not exist in v1.1.0
    assert "P.MM.01.MSG.031" not in v110_rules
    # No v1.1.0 rules contain Batch 2 rule IDs
    for msg_rules in v110_rules.values():
        for r in msg_rules.structured_rules:
            rid = r.get("rule_id", "")
            assert "ENUM_49e3fa1c" not in rid
            assert "CARDINALITY_81a6f204" not in rid
            assert "ENUM_76d29b20" not in rid
            assert "CARDINALITY_4821ce37" not in rid


# ==============================================================================
# 6. SIBLING RULES PRESERVATION IN MSG.031
# ==============================================================================

def test_batch2_msg031_sibling_rules_preserved(v130_env):
    """Regression test: pre-existing rules in MSG.031 (REQUIRED/FORBIDDEN) still evaluate."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.031"].structured_rules

    # Forbidden RegistrationKindCode should FAIL if present
    evals = evaluator.evaluate_all(rules, {"RegistrationKindCode": "01"})
    forb_ev = next(e for e in evals if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.6."))
    assert forb_ev.status == RuleStatus.FAIL

    # Required DocName should FAIL if RegistrationDossierDocDetails present but DocName absent
    evals2 = evaluator.evaluate_all(rules, {"RegistrationDossierDocDetails": {}})
    req_ev = next(e for e in evals2 if e.rule_id and e.rule_id.startswith("P.MM.01.MSG.031.SOURCE_ROW.7."))
    assert req_ev.status == RuleStatus.FAIL
