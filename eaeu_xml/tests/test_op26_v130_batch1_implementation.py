"""Comprehensive tests for OP26 v1.3.0 Batch 1 implementation.

Requirements implemented:
- GAP-REQ-037: P.MM.01.MSG.007 (REQ 1, Table 28, Decision 140/2025)
- GAP-REQ-046: P.MM.01.MSG.010 (REQ 2, Table 31, Decision 140/2025)
- GAP-REQ-050: P.MM.01.MSG.012 (REQ 6, Table 18, Decision 140/2025)
- GAP-REQ-054: P.MM.01.MSG.014 (REQ 4, Table 34, Decision 140/2025)
- GAP-REQ-094: P.MM.01.MSG.021 (REQ 9, Table 23, Decision 140/2025)
"""

from pathlib import Path
import pytest

from eaeu_xml.application import EaeuXmlApplication
from eaeu_xml.process_packages.loader import ProcessPackageLoader
from eaeu_xml.process_packages.rules_engine import StructuredRuleEvaluator, RuleStatus

ROOT = Path(__file__).resolve().parents[2]
V130_DIR = ROOT / "P.MM.01_OP_26/versions/1.3.0"

CASES = [
    ("P.MM.01.MSG.007", "P.MM.01.MSG.007.SOURCE_ROW.1", "GAP-REQ-037"),
    ("P.MM.01.MSG.010", "P.MM.01.MSG.010.SOURCE_ROW.2", "GAP-REQ-046"),
    ("P.MM.01.MSG.012", "P.MM.01.MSG.012.SOURCE_ROW.6", "GAP-REQ-050"),
    ("P.MM.01.MSG.014", "P.MM.01.MSG.014.SOURCE_ROW.4", "GAP-REQ-054"),
    ("P.MM.01.MSG.021", "P.MM.01.MSG.021.SOURCE_ROW.9", "GAP-REQ-094"),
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


@pytest.mark.parametrize("msg_code,source_row_id,gap_id", CASES)
def test_batch1_positive_validation(v130_env, msg_code, source_row_id, gap_id):
    """Positive test: valid member state country code and codeListId='2021' pass evaluation."""
    rules_map, classifiers, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    # RU, BY, KZ, AM, KG are all valid country codes in classifier 2021
    for country in ["RU", "BY", "KZ", "AM", "KG"]:
        values = {
            "UnifiedCountryCode": country,
            "UnifiedCountryCode/@codeListId": "2021",
        }
        evals = evaluator.evaluate_all(rules, values)
        fixed_ev = next(e for e in evals if e.rule_id.startswith(f"{source_row_id}.FIXED"))
        cls_ev = next(e for e in evals if e.rule_id.startswith(f"{source_row_id}.CLASSIFIER"))

        assert fixed_ev.status == RuleStatus.PASS, f"{msg_code} fixed rule failed for {country}"
        assert cls_ev.status == RuleStatus.PASS, f"{msg_code} classifier rule failed for {country}"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id", CASES)
@pytest.mark.parametrize("invalid_list_id", ["P.CLS.019", "TEST", "", "2022", "P.CLS.001"])
def test_batch1_negative_codelist_id(v130_env, msg_code, source_row_id, gap_id, invalid_list_id):
    """Negative test: wrong codeListId is strictly rejected by the FIXED rule."""
    rules_map, classifiers, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": "RU",
        "UnifiedCountryCode/@codeListId": invalid_list_id,
    }
    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = next(e for e in evals if e.rule_id.startswith(f"{source_row_id}.FIXED"))

    assert fixed_ev.status == RuleStatus.FAIL
    assert "FIXED" in fixed_ev.message


@pytest.mark.parametrize("msg_code,source_row_id,gap_id", CASES)
@pytest.mark.parametrize("invalid_country", ["XYZ", "99", "RUS", "R", ""])
def test_batch1_negative_invalid_country_code(v130_env, msg_code, source_row_id, gap_id, invalid_country):
    """Negative test: country code not in official 2021 snapshot is rejected."""
    rules_map, classifiers, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        "UnifiedCountryCode": invalid_country,
        "UnifiedCountryCode/@codeListId": "2021",
    }
    evals = evaluator.evaluate_all(rules, values)
    cls_ev = next(e for e in evals if e.rule_id.startswith(f"{source_row_id}.CLASSIFIER"))

    assert cls_ev.status == RuleStatus.FAIL
    assert "CLASSIFIER" in cls_ev.message


@pytest.mark.parametrize("msg_code,source_row_id,gap_id", CASES)
def test_batch1_boundary_absent_field(v130_env, msg_code, source_row_id, gap_id):
    """Boundary test: when country code field is absent, optional presence rules pass."""
    rules_map, classifiers, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    evals = evaluator.evaluate_all(rules, {})
    fixed_ev = next(e for e in evals if e.rule_id.startswith(f"{source_row_id}.FIXED"))
    cls_ev = next(e for e in evals if e.rule_id.startswith(f"{source_row_id}.CLASSIFIER"))

    # When target field is absent from values, field_constraint FIXED and CLASSIFIER pass cleanly
    assert fixed_ev.status == RuleStatus.PASS
    assert cls_ev.status == RuleStatus.PASS


def test_batch1_version_isolation_preserves_v110(app):
    """Version isolation: OP26 v1.1.0 remains default, uses P.CLS.019, and is unaffected by v1.3.0 rules."""
    engine = app._engine("P.MM.01")
    assert engine.package.profile.process_version == "1.1.0"

    # Default application form for MSG.001 in v1.1.0 uses P.CLS.019
    form = app.get_form("P.MM.01", "P.MM.01.TRN.001", "P.MM.01.MSG.001")
    fields = tuple(app._walk_fields(form.fields))
    countries = [f for f in fields if f.path.endswith("UnifiedCountryCode/@codeListId")]
    assert len(countries) == 11
    assert all(f.fixed_value == "P.CLS.019" for f in countries)
    assert all(f.effective_message_policy == "FIXED" for f in countries)


def test_batch1_v130_stays_draft_blocked(app):
    """Readiness invariant: v1.3.0 remains DRAFT_NOT_READY and blocked in application."""
    editions = {e["version"]: e for e in app.describe_process_editions("P.MM.01")}
    assert editions["1.1.0"]["default"] is True
    assert editions["1.3.0"]["available"] is False
    assert editions["1.3.0"]["block_code"] == "PROCESS_VERSION_NOT_READY"
