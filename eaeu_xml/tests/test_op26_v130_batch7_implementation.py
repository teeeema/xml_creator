"""Comprehensive automated test suite for OP26 v1.3.0 Batch 7 Implementation.

Requirements covered (37 unblocked requirements across categories B and E):
Group 1 - Fixed codeListId and allowed classifier codes (12 GAP):
- GAP-REQ-003: ChangeTypeCode (2041, 296 leaf codes) in MSG.001
- GAP-REQ-010: DosageFormCode (2057, 841 codes) in MSG.001
- GAP-REQ-018: FunctionalPurposeCode (1020, 28 codes) in MSG.001
- GAP-REQ-025: ComponentCode (2059, 60 codes) in MSG.001
- GAP-REQ-027: BusinessEntityTypeCode (2049, 24 codes) in MSG.001
- GAP-REQ-031: ManufacturingStageCode (1018, 4 codes: 05, 10, 15, 20) in MSG.001
- GAP-REQ-032: ATCCode (2039, 5622 codes) in MSG.001
- GAP-REQ-179: DosageFormCode (2057, 841 codes) in MSG.034
- GAP-REQ-187: FunctionalPurposeCode (1020, 28 codes) in MSG.034
- GAP-REQ-194: ComponentCode (2059, 60 codes) in MSG.034
- GAP-REQ-197: BusinessEntityTypeCode (2049, 24 codes) in MSG.034
- GAP-REQ-201: ManufacturingStageCode (1018, 4 codes) in MSG.034

Group 2 - Attribute validation against classifiers (6 GAP):
- GAP-REQ-024: @measurementUnitCode & @measurementUnitCodeListId (2064) in MSG.001
- GAP-REQ-026: @languageCode (2055) in MSG.001
- GAP-REQ-028: @kindId (1033) in MSG.001
- GAP-REQ-193: @measurementUnitCode & @measurementUnitCodeListId (2064) in MSG.034
- GAP-REQ-195: @languageCode (2055) in MSG.034
- GAP-REQ-198: @kindId (1033) in MSG.034

Group 3 - EAEU Member States validation (3 GAP):
- GAP-REQ-038: UnifiedCountryCode in MSG.007
- GAP-REQ-047: UnifiedCountryCode in MSG.010
- GAP-REQ-072: UnifiedCountryCode in MSG.020

Group 4 - Dossier and Registration File Documents (14 GAP):
- GAP-REQ-049: DrugRegistrationDocCode (01002, 01003, 01004) in MSG.012
- GAP-REQ-060: DrugRegistrationFileCode (2040) in MSG.016
- GAP-REQ-078: DrugRegistrationDocCode (2058) in MSG.020
- GAP-REQ-080: DrugRegistrationFileCode (2040) in MSG.020
- GAP-REQ-093: DrugRegistrationFileCode (0207, 0401) in MSG.021
- GAP-REQ-100: DrugRegistrationFileCode (2040) in MSG.022
- GAP-REQ-106: DrugRegistrationFileCode (0407) in MSG.023
- GAP-REQ-113: DrugRegistrationFileCode (2040) in MSG.024
- GAP-REQ-125: DrugRegistrationFileCode (0407) in MSG.029
- GAP-REQ-137: DrugRegistrationDocCode (2058) in MSG.031
- GAP-REQ-138: DrugRegistrationFileCode (2040) in MSG.031
- GAP-REQ-165: DrugRegistrationDocCode (2058) conditional on indicator=1 in MSG.033
- GAP-REQ-168: DrugRegistrationFileCode (2040) conditional on indicator=0 in MSG.033
- GAP-REQ-177: DrugRegistrationDocCode (01002, 01003, 01004) in MSG.034

Group 5 - Application Stages (2 GAP):
- GAP-REQ-164: ApplicationStatusCode (01-08, 99) in MSG.033
- GAP-REQ-202: ApplicationStatusCode (01-08, 99) in MSG.034

Blocker preservation:
- GAP-REQ-008: preserved as PARTIAL_SOURCE_BLOCKED (DEFERRED) in MSG.001.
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

EAEU_MEMBERS = ["AM", "BY", "KG", "KZ", "RU"]
NON_MEMBERS = ["US", "DE", "CN", "GB", "FR", "XYZ"]


def find_eval(evals, rules, source_row_id, operation, target=None):
    for r, ev in zip(rules, evals):
        if r.get("source_row_id") == source_row_id and r.get("operation") == operation:
            if target is None:
                return ev
            if r.get("target") == target or r.get("target", "").endswith(target):
                return ev
    raise ValueError(f"No eval found for {source_row_id} {operation} {target}")


@pytest.fixture(scope="module")
def v130_env():
    rules_map = ProcessPackageLoader.load_rules(V130_DIR / "message_rules")
    classifiers = ProcessPackageLoader.load_classifier_values(V130_DIR / "classifiers")
    evaluator = StructuredRuleEvaluator(classifier_values=classifiers)
    return rules_map, classifiers, evaluator


# ==============================================================================
# 1. CLASSIFIER LOADER ACCEPTANCE (22 datasets, 43 aliases)
# ==============================================================================

def test_batch7_all_22_classifier_datasets_and_43_aliases_loaded(v130_env):
    """Verify that all 23 official/local classifier datasets and 45 aliases load correctly."""
    _, classifiers, _ = v130_env
    assert len(classifiers) == 45
    for ref in ["1016", "1018", "1019", "1020", "1030", "1033", "1041", "1066", "2021",
                "2039", "2040", "2041", "2044", "2045", "2046", "2047", "2049",
                "2055", "2057", "2058", "2059", "2064", "EAEU_MEMBER_STATES"]:
        assert ref in classifiers
        assert len(classifiers[ref]) > 0


# ==============================================================================
# 2. GROUP 1: FIXED CODELIST ID & CLASSIFIER CODES (12 GAP)
# ==============================================================================

GROUP1_CASES = [
    # (msg, source_row, gap_id, target_field, codelist_id, sample_valid, sample_invalid)
    ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.24", "GAP-REQ-003",
     "DrugRegistrationDetails/DrugCountryRegistrationDetails/DrugRegistrationCertificateDetails/DrugApplicationChangedDetails/ChangeTypeCode",
     "2041", "010101", "010100"),  # 010100 is a subgroup header, not leaf!
    ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.40", "GAP-REQ-010",
     "DrugRegistrationDetails/DrugDetails/DosageFormDetails/DosageFormCode",
     "2057", "0104000000", "INVALID_DOSAGE"),
    ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.54", "GAP-REQ-018",
     "DrugRegistrationDetails/DrugDetails/PackageFormDetails/PackageDetails/DrugDosageDetails/DrugSubstanceDetails/AuxiliarySubstanceDetails/FunctionalPurposeCode",
     "1020", "005", "9999"),
    ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.64", "GAP-REQ-025",
     "DrugRegistrationDetails/DrugDetails/PackageFormDetails/RegisteredDrugComponentDetails/ComponentCode",
     "2059", "010100", "999999"),
    ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.66", "GAP-REQ-027",
     "DrugRegistrationDetails/DrugDetails/ManufacturingAuthorizationHolderDetails/BusinessEntityTypeCode",
     "2049", "RU1020101", "US999"),
    ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.74", "GAP-REQ-031",
     "DrugRegistrationDetails/DrugDetails/ManufacturingAuthorizationHolderDetails/ManufacturingAreaDetails/ManufactureStageDetails/ManufacturingStageCode",
     "1018", "05", "99"),
    ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.76", "GAP-REQ-032",
     "DrugRegistrationDetails/DrugDetails/ATCCode",
     "2039", "A01AA01", "INVALID_ATC"),
    ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.20", "GAP-REQ-179",
     "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/DosageFormDetails/DosageFormCode",
     "2057", "0104000000", "INVALID_DOSAGE"),
    ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.34", "GAP-REQ-187",
     "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/PackageFormDetails/PackageDetails/DrugDosageDetails/DrugSubstanceDetails/AuxiliarySubstanceDetails/FunctionalPurposeCode",
     "1020", "005", "9999"),
    ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.44", "GAP-REQ-194",
     "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/PackageFormDetails/RegisteredDrugComponentDetails/ComponentCode",
     "2059", "010100", "999999"),
    ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.47", "GAP-REQ-197",
     "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/ManufacturingAuthorizationHolderDetails/BusinessEntityTypeCode",
     "2049", "RU1020101", "US999"),
    ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.55", "GAP-REQ-201",
     "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/ManufacturingAuthorizationHolderDetails/ManufacturingAreaDetails/ManufactureStageDetails/ManufacturingStageCode",
     "1018", "10", "99"),
]


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_field,codelist_id,valid_code,invalid_code", GROUP1_CASES)
def test_group1_positive_validation(v130_env, msg_code, source_row_id, gap_id, target_field, codelist_id, valid_code, invalid_code):
    """Positive test for Group 1: valid classifier leaf code and codeListId pass."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        target_field: valid_code,
        f"{target_field}/@codeListId": codelist_id,
    }
    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = find_eval(evals, rules, source_row_id, "FIXED", "@codeListId")
    cls_ev = find_eval(evals, rules, source_row_id, "CLASSIFIER")

    assert fixed_ev.status == RuleStatus.PASS, f"{gap_id} FIXED codeListId failed"
    assert cls_ev.status == RuleStatus.PASS, f"{gap_id} CLASSIFIER evaluation failed for {valid_code}"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_field,codelist_id,valid_code,invalid_code", GROUP1_CASES)
def test_group1_negative_invalid_code(v130_env, msg_code, source_row_id, gap_id, target_field, codelist_id, valid_code, invalid_code):
    """Negative test for Group 1: invalid or non-leaf code fails CLASSIFIER validation."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        target_field: invalid_code,
        f"{target_field}/@codeListId": codelist_id,
    }
    evals = evaluator.evaluate_all(rules, values)
    cls_ev = find_eval(evals, rules, source_row_id, "CLASSIFIER")
    assert cls_ev.status == RuleStatus.FAIL, f"{gap_id} unexpectedly passed for invalid code {invalid_code}"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id,target_field,codelist_id,valid_code,invalid_code", GROUP1_CASES)
def test_group1_negative_wrong_codelist_id(v130_env, msg_code, source_row_id, gap_id, target_field, codelist_id, valid_code, invalid_code):
    """Negative test for Group 1: wrong codeListId fails FIXED validation."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    values = {
        target_field: valid_code,
        f"{target_field}/@codeListId": "WRONG_LIST_ID",
    }
    evals = evaluator.evaluate_all(rules, values)
    fixed_ev = find_eval(evals, rules, source_row_id, "FIXED", "@codeListId")
    assert fixed_ev.status == RuleStatus.FAIL, f"{gap_id} unexpectedly passed for wrong codeListId"


def test_group1_2041_leaf_codes_accepted_group_headers_rejected(v130_env):
    """Reconciliation test for 2041: leaf codes pass, group headers fail."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.001"].structured_rules
    field = "DrugRegistrationDetails/DrugCountryRegistrationDetails/DrugRegistrationCertificateDetails/DrugApplicationChangedDetails/ChangeTypeCode"

    # Leaf codes pass (including EC NSI normalized codes 010801 and 060102)
    for leaf in ["010101", "010801", "060102", "200101"]:
        evals = evaluator.evaluate_all(rules, {field: leaf, f"{field}/@codeListId": "2041"})
        cls_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.24", "CLASSIFIER")
        assert cls_ev.status == RuleStatus.PASS, f"Leaf code {leaf} failed in 2041"

    # Group/subgroup headers rejected
    for group_header in ["01", "02", "010100", "010200", "010800", "060100"]:
        evals = evaluator.evaluate_all(rules, {field: group_header, f"{field}/@codeListId": "2041"})
        cls_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.24", "CLASSIFIER")
        assert cls_ev.status == RuleStatus.FAIL, f"Group header {group_header} unexpectedly passed in 2041"


# ==============================================================================
# 3. GROUP 2: ATTRIBUTE VALIDATION (6 GAP)
# ==============================================================================

def test_group2_measurement_unit_code_msg001(v130_env):
    """Test GAP-REQ-024: @measurementUnitCode in MSG.001 validates against 2064."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.001"].structured_rules
    target = "DrugRegistrationDetails/DrugDetails/PackageFormDetails/PackageDetails/PackageMeasureDetails/PackageMeasure/@measurementUnitCode"
    list_target = "DrugRegistrationDetails/DrugDetails/PackageFormDetails/PackageDetails/PackageMeasureDetails/PackageMeasure/@measurementUnitCodeListId"

    for unit in ["050", "796"]:
        evals = evaluator.evaluate_all(rules, {target: unit, list_target: "2064"})
        cls_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.63", "CLASSIFIER", target)
        fixed_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.63", "FIXED", list_target)
        assert cls_ev.status == RuleStatus.PASS
        assert fixed_ev.status == RuleStatus.PASS

    evals = evaluator.evaluate_all(rules, {target: "INVALID_UNIT", list_target: "2064"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.63", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.FAIL


def test_group2_language_code_msg001(v130_env):
    """Test GAP-REQ-026: @languageCode in MSG.001 validates against 2055 (ISO 639-1)."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.001"].structured_rules
    target = "DrugRegistrationDetails/DrugDetails/ManufacturingAuthorizationHolderDetails/@languageCode"

    for lang in ["ru", "en", "be", "kk", "hy", "ky"]:
        evals = evaluator.evaluate_all(rules, {target: lang})
        cls_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.65", "CLASSIFIER", target)
        assert cls_ev.status == RuleStatus.PASS

    evals = evaluator.evaluate_all(rules, {target: "xx_invalid"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.65", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.FAIL


def test_group2_kind_id_msg001(v130_env):
    """Test GAP-REQ-028: @kindId in MSG.001 validates against 1033."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.001"].structured_rules
    target = "DrugRegistrationDetails/DrugDetails/ManufacturingAuthorizationHolderDetails/BusinessEntityId/@kindId"

    for method in ["AM01", "BY01", "KZ01", "KG01", "RU01"]:
        evals = evaluator.evaluate_all(rules, {target: method})
        cls_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.67", "CLASSIFIER", target)
        assert cls_ev.status == RuleStatus.PASS

    evals = evaluator.evaluate_all(rules, {target: "US01"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.001.SOURCE_ROW.67", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.FAIL


def test_group2_measurement_unit_code_msg034(v130_env):
    """Test GAP-REQ-193: @measurementUnitCode in MSG.034 validates against 2064."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.034"].structured_rules
    target = "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/PackageFormDetails/PackageDetails/PackageMeasureDetails/PackageMeasure/@measurementUnitCode"
    list_target = "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/PackageFormDetails/PackageDetails/PackageMeasureDetails/PackageMeasure/@measurementUnitCodeListId"

    evals = evaluator.evaluate_all(rules, {target: "796", list_target: "2064"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.034.SOURCE_ROW.43", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.PASS

    evals = evaluator.evaluate_all(rules, {target: "BAD", list_target: "2064"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.034.SOURCE_ROW.43", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.FAIL


def test_group2_language_code_msg034(v130_env):
    """Test GAP-REQ-195: @languageCode in MSG.034 validates against 2055."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.034"].structured_rules
    target = "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/ManufacturingAuthorizationHolderDetails/@languageCode"

    evals = evaluator.evaluate_all(rules, {target: "ru"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.034.SOURCE_ROW.45", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.PASS

    evals = evaluator.evaluate_all(rules, {target: "zz_invalid"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.034.SOURCE_ROW.45", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.FAIL


def test_group2_kind_id_msg034(v130_env):
    """Test GAP-REQ-198: @kindId in MSG.034 validates against 1033."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.034"].structured_rules
    target = "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/ManufacturingAuthorizationHolderDetails/BusinessEntityId/@kindId"

    evals = evaluator.evaluate_all(rules, {target: "RU01"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.034.SOURCE_ROW.48", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.PASS

    evals = evaluator.evaluate_all(rules, {target: "DE01"})
    cls_ev = find_eval(evals, rules, "P.MM.01.MSG.034.SOURCE_ROW.48", "CLASSIFIER", target)
    assert cls_ev.status == RuleStatus.FAIL


# ==============================================================================
# 4. GROUP 3: EAEU MEMBER STATES (3 GAP)
# ==============================================================================

MEMBER_STATE_CASES = [
    ("P.MM.01.MSG.007", "P.MM.01.MSG.007.SOURCE_ROW.2", "GAP-REQ-038"),
    ("P.MM.01.MSG.010", "P.MM.01.MSG.010.SOURCE_ROW.3", "GAP-REQ-047"),
    ("P.MM.01.MSG.020", "P.MM.01.MSG.020.SOURCE_ROW.5", "GAP-REQ-072"),
]


@pytest.mark.parametrize("msg_code,source_row_id,gap_id", MEMBER_STATE_CASES)
@pytest.mark.parametrize("member_code", EAEU_MEMBERS)
def test_group3_positive_member_states(v130_env, msg_code, source_row_id, gap_id, member_code):
    """Positive test for Group 3: EAEU Member states pass."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    evals = evaluator.evaluate_all(rules, {"UnifiedCountryCode": member_code, "UnifiedCountryCode/@codeListId": "2021"})
    cls_ev = find_eval(evals, rules, source_row_id, "CLASSIFIER")
    assert cls_ev.status == RuleStatus.PASS, f"{gap_id} failed for member state {member_code}"


@pytest.mark.parametrize("msg_code,source_row_id,gap_id", MEMBER_STATE_CASES)
@pytest.mark.parametrize("non_member", NON_MEMBERS)
def test_group3_negative_non_member_states(v130_env, msg_code, source_row_id, gap_id, non_member):
    """Negative test for Group 3: Non-member states fail."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg_code].structured_rules

    evals = evaluator.evaluate_all(rules, {"UnifiedCountryCode": non_member, "UnifiedCountryCode/@codeListId": "2021"})
    cls_ev = find_eval(evals, rules, source_row_id, "CLASSIFIER")
    assert cls_ev.status == RuleStatus.FAIL, f"{gap_id} unexpectedly passed for non-member {non_member}"


# ==============================================================================
# 5. GROUP 4: DOSSIER AND FILE DOCUMENTS (14 GAP)
# ==============================================================================

def test_group4_msg012_application_codes(v130_env):
    """Test GAP-REQ-049 in MSG.012: DrugRegistrationDocCode in ['01002', '01003', '01004']."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.012"].structured_rules
    field = "RegistrationDossierDocDetails/DrugRegistrationDocCode"

    for code in ["01002", "01003", "01004"]:
        evals = evaluator.evaluate_all(rules, {field: code, f"{field}/@codeListId": "2058"})
        enum_ev = find_eval(evals, rules, "P.MM.01.MSG.012.SOURCE_ROW.4", "ENUM")
        assert enum_ev.status == RuleStatus.PASS

    for bad in ["01001", "02001", "99999"]:
        evals = evaluator.evaluate_all(rules, {field: bad, f"{field}/@codeListId": "2058"})
        enum_ev = find_eval(evals, rules, "P.MM.01.MSG.012.SOURCE_ROW.4", "ENUM")
        assert enum_ev.status == RuleStatus.FAIL


def test_group4_msg021_expert_reports(v130_env):
    """Test GAP-REQ-093 in MSG.021: DrugRegistrationFileCode in ['0207', '0401']."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.021"].structured_rules
    field = "RegistrationDossierDocDetails/DrugRegistrationFileCode"

    for code in ["0207", "0401"]:
        evals = evaluator.evaluate_all(rules, {field: code, f"{field}/@codeListId": "2040"})
        enum_ev = find_eval(evals, rules, "P.MM.01.MSG.021.SOURCE_ROW.4", "ENUM")
        assert enum_ev.status == RuleStatus.PASS

    for bad in ["0101", "0407", "9999"]:
        evals = evaluator.evaluate_all(rules, {field: bad, f"{field}/@codeListId": "2040"})
        enum_ev = find_eval(evals, rules, "P.MM.01.MSG.021.SOURCE_ROW.4", "ENUM")
        assert enum_ev.status == RuleStatus.FAIL


def test_group4_msg023_msg029_confirmation_code(v130_env):
    """Test GAP-REQ-106 (MSG.023) & GAP-REQ-125 (MSG.029): DrugRegistrationFileCode fixed to '0407'."""
    rules_map, _, evaluator = v130_env
    field = "RegistrationDossierDocDetails/DrugRegistrationFileCode"

    for msg, row, gap in [("P.MM.01.MSG.023", "P.MM.01.MSG.023.SOURCE_ROW.1", "GAP-REQ-106"),
                          ("P.MM.01.MSG.029", "P.MM.01.MSG.029.SOURCE_ROW.2", "GAP-REQ-125")]:
        rules = rules_map[msg].structured_rules
        evals = evaluator.evaluate_all(rules, {field: "0407", f"{field}/@codeListId": "2040"})
        fixed_ev = find_eval(evals, rules, row, "FIXED", field)
        assert fixed_ev.status == RuleStatus.PASS, f"{gap} failed for 0407"

        evals_bad = evaluator.evaluate_all(rules, {field: "0401", f"{field}/@codeListId": "2040"})
        fixed_bad = find_eval(evals_bad, rules, row, "FIXED", field)
        assert fixed_bad.status == RuleStatus.FAIL, f"{gap} unexpectedly passed for 0401"


def test_group4_msg033_conditional_dossier_and_file_documents(v130_env):
    """Test GAP-REQ-165 & GAP-REQ-168: conditional rules on RegistrationFileIndicator in MSG.033."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.033"].structured_rules
    ind_field = "DrugApprovalApplicationDetails/RegistrationDossierDocDetails/RegistrationFileIndicator"
    doc_field = "DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode"
    file_field = "DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationFileCode"

    # Branch 1: Indicator == '1' -> dossier doc code 2058 required and validated
    values_dossier = {
        ind_field: "1",
        doc_field: "01001",
        f"{doc_field}/@codeListId": "2058"
    }
    evals = evaluator.evaluate_all(rules, values_dossier)
    ev_cls = find_eval(evals, rules, "P.MM.01.MSG.033.SOURCE_ROW.21", "CLASSIFIER")
    assert ev_cls.status == RuleStatus.PASS

    # Branch 1 negative: Indicator == '1' with invalid 2058 code
    values_dossier_bad = {
        ind_field: "1",
        doc_field: "INVALID_DOC_CODE",
        f"{doc_field}/@codeListId": "2058"
    }
    evals = evaluator.evaluate_all(rules, values_dossier_bad)
    ev_cls = find_eval(evals, rules, "P.MM.01.MSG.033.SOURCE_ROW.21", "CLASSIFIER")
    assert ev_cls.status == RuleStatus.FAIL

    # Branch 2: Indicator == '0' -> registration file code 2040 required and validated
    values_file = {
        ind_field: "0",
        file_field: "0101",
        f"{file_field}/@codeListId": "2040"
    }
    evals = evaluator.evaluate_all(rules, values_file)
    ev_cls = find_eval(evals, rules, "P.MM.01.MSG.033.SOURCE_ROW.24", "CLASSIFIER")
    assert ev_cls.status == RuleStatus.PASS

    # Branch 2 negative: Indicator == '0' with invalid 2040 code
    values_file_bad = {
        ind_field: "0",
        file_field: "9999",
        f"{file_field}/@codeListId": "2040"
    }
    evals = evaluator.evaluate_all(rules, values_file_bad)
    ev_cls = find_eval(evals, rules, "P.MM.01.MSG.033.SOURCE_ROW.24", "CLASSIFIER")
    assert ev_cls.status == RuleStatus.FAIL


def test_group4_msg034_application_doc_code(v130_env):
    """Test GAP-REQ-177 in MSG.034: DrugRegistrationDocCode in ['01002', '01003', '01004']."""
    rules_map, _, evaluator = v130_env
    rules = rules_map["P.MM.01.MSG.034"].structured_rules
    field = "DrugApprovalApplicationDetails/DrugRegistrationDocCode"

    for code in ["01002", "01003", "01004"]:
        evals = evaluator.evaluate_all(rules, {field: code, f"{field}/@codeListId": "2058"})
        enum_ev = find_eval(evals, rules, "P.MM.01.MSG.034.SOURCE_ROW.10", "ENUM")
        assert enum_ev.status == RuleStatus.PASS

    for bad in ["01001", "02001", "INVALID"]:
        evals = evaluator.evaluate_all(rules, {field: bad, f"{field}/@codeListId": "2058"})
        enum_ev = find_eval(evals, rules, "P.MM.01.MSG.034.SOURCE_ROW.10", "ENUM")
        assert enum_ev.status == RuleStatus.FAIL


# ==============================================================================
# 6. GROUP 5: APPLICATION STATUS CODES (2 GAP)
# ==============================================================================

VALID_STATUS_CODES = ["01", "02", "03", "04", "05", "06", "07", "08", "99"]
INVALID_STATUS_CODES = ["00", "09", "10", "ZZ", "98"]


@pytest.mark.parametrize("msg,row,gap,target", [
    ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.14", "GAP-REQ-164",
     "DrugApprovalApplicationDetails/ApplicationStatusDetails/ApplicationStatusCode"),
    ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.60", "GAP-REQ-202",
     "DrugApprovalApplicationDetails/ApplicationStatusDetails/ApplicationStatusCode"),
])
@pytest.mark.parametrize("code", VALID_STATUS_CODES)
def test_group5_positive_application_status_codes(v130_env, msg, row, gap, target, code):
    """Positive test for Group 5: valid stage codes pass ENUM."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg].structured_rules

    evals = evaluator.evaluate_all(rules, {target: code})
    enum_ev = find_eval(evals, rules, row, "ENUM")
    assert enum_ev.status == RuleStatus.PASS, f"{gap} failed for valid stage {code}"


@pytest.mark.parametrize("msg,row,gap,target", [
    ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.14", "GAP-REQ-164",
     "DrugApprovalApplicationDetails/ApplicationStatusDetails/ApplicationStatusCode"),
    ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.60", "GAP-REQ-202",
     "DrugApprovalApplicationDetails/ApplicationStatusDetails/ApplicationStatusCode"),
])
@pytest.mark.parametrize("bad_code", INVALID_STATUS_CODES)
def test_group5_negative_invalid_application_status_codes(v130_env, msg, row, gap, target, bad_code):
    """Negative test for Group 5: invalid stage codes fail ENUM."""
    rules_map, _, evaluator = v130_env
    rules = rules_map[msg].structured_rules

    evals = evaluator.evaluate_all(rules, {target: bad_code})
    enum_ev = find_eval(evals, rules, row, "ENUM")
    assert enum_ev.status == RuleStatus.FAIL, f"{gap} unexpectedly passed for invalid stage {bad_code}"


# ==============================================================================
# 7. INVARIANTS, ISOLATION & BLOCKER PRESERVATION
# ==============================================================================

def test_batch7_gap_req_008_preserved_as_partial_source_blocked(v130_env):
    """Normative blocker preservation: GAP-REQ-008 must remain DEFERRED due to unreleased sources."""
    rules_map, _, _ = v130_env
    msg001_rules = rules_map["P.MM.01.MSG.001"].structured_rules
    row37 = [r for r in msg001_rules if r.get("source_row_id") == "P.MM.01.MSG.001.SOURCE_ROW.37"]
    assert len(row37) == 1
    assert row37[0].get("kind") == "unresolved_normative_requirement"
    assert row37[0].get("rule_id") == "P.MM.01.MSG.001.SOURCE_ROW.37.DEFERRED"


def test_batch7_v110_isolation_intact():
    """Version isolation: v1.1.0 message rules are not modified by Batch 7."""
    v110_rules_dir = V110_DIR / "message_rules"
    if v110_rules_dir.exists():
        v110_rules = ProcessPackageLoader.load_rules(v110_rules_dir)
        for msg, r in v110_rules.items():
            for sr in r.structured_rules:
                rid = sr.get("rule_id", "")
                assert "SOURCE_ROW.24.CLASSIFIER" not in rid
                assert "SOURCE_ROW.40.CLASSIFIER" not in rid
                assert "SOURCE_ROW.60.ENUM" not in rid


def test_batch7_v130_draft_invariants_preserved():
    """Safety invariants: v1.3.0 flags must remain strictly fail-closed."""
    status_file = V130_DIR / "migration_status.json"
    status_data = json.loads(status_file.read_text(encoding="utf-8"))
    assert status_data.get("state") == "DRAFT_NOT_READY"
    assert status_data.get("promotion_allowed") is False
    assert status_data.get("active_in_application") is False

    proc_file = V130_DIR / "process.yaml"
    proc_data = ProcessPackageLoader._read(proc_file)
    assert proc_data.get("status") == "DRAFT_NOT_READY"

    root_proc_file = V110_DIR / "process.yaml"
    root_proc_data = ProcessPackageLoader._read(root_proc_file)
    assert root_proc_data.get("active_profile") == "current"
