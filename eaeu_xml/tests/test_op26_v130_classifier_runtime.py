"""Component-level classifier path checks; these do not promote the draft edition."""

import json
import csv
from pathlib import Path
from types import SimpleNamespace

import pytest

from eaeu_xml.core.errors import ProcessPackageValidationError
from eaeu_xml.process_packages.body import GenerationMode, StructuredProcessBodyProvider
from eaeu_xml.process_packages.loader import ProcessPackageLoader
from eaeu_xml.process_packages.models import MessageDefinition
from eaeu_xml.process_packages.rules_engine import RuleStatus


ROOT = Path(__file__).resolve().parents[2]
V130 = ROOT / "P.MM.01_OP_26/versions/1.3.0"


def _runtime_components():
    rules = ProcessPackageLoader.load_rules(V130 / "message_rules")
    classifiers = ProcessPackageLoader.load_classifier_values(V130 / "classifiers")
    structures = ProcessPackageLoader.load_structures(V130 / "structures")
    package = SimpleNamespace(rules=rules, classifier_values=classifiers)
    return StructuredProcessBodyProvider(package), rules, classifiers, structures


def _classifier_rule(message_rules):
    return next(
        rule for rule in message_rules.structured_rules
        if rule.get("operation") == "CLASSIFIER"
    )


def test_classifier_binding_accepts_snapshot_code_and_rejects_unknown_code():
    provider, rules, classifiers, structures = _runtime_components()
    message_code = "P.MM.01.MSG.001"
    message = next(
        item for item in json.loads((V130 / "messages.yaml").read_text())['messages']
        if item['message_code'] == message_code
    )
    structure = structures[(message['structure_id'], message['structure_version'])]
    rule = _classifier_rule(rules[message_code])
    dataset = classifiers[rule['classifier_ref']]
    target_field = next(field for field in structure.fields if field.path == rule['target'])
    values = {target_field.path: next(iter(dataset))}

    valid = provider.validate_body(
        MessageDefinition(message_code, message['name'], message['structure_id']),
        structure, values, mode=GenerationMode.TEST,
    )
    evaluation = next(item for item in valid.rule_evaluations if item.rule_id == rule['rule_id'])
    assert evaluation.status is RuleStatus.PASS
    assert not any(issue.code == "CLASSIFIER_VALUE_INVALID" and issue.field_path == target_field.path
                   for issue in valid.issues)

    invalid = provider.validate_body(
        MessageDefinition(message_code, message['name'], message['structure_id']),
        structure, {target_field.path: "__NOT_A_SNAPSHOT_CODE__"}, mode=GenerationMode.TEST,
    )
    evaluation = next(item for item in invalid.rule_evaluations if item.rule_id == rule['rule_id'])
    assert evaluation.status is RuleStatus.FAIL
    assert any(issue.code == "CLASSIFIER_VALUE_INVALID" and issue.field_path == target_field.path
               for issue in invalid.issues)


def test_classifier_value_survives_xml_body_roundtrip_and_is_revalidated():
    provider, rules, classifiers, structures = _runtime_components()
    message_code = "P.MM.01.MSG.001"
    message = next(
        item for item in json.loads((V130 / "messages.yaml").read_text())['messages']
        if item['message_code'] == message_code
    )
    structure = structures[(message['structure_id'], message['structure_version'])]
    rule = _classifier_rule(rules[message_code])
    field = next(item for item in structure.fields if item.path == rule['target'])
    code = next(iter(classifiers[rule['classifier_ref']]))
    values = {field.path: code}

    # Exercise the same generic serializer/importer used by build_body without
    # imposing unrelated full-message readiness on this source-component test.
    xml = provider._serialize(structure, provider._flatten(values))
    imported = provider.extract_values(structure, xml)
    # The generic importer preserves repeated parent contexts as nested lists.
    assert code in repr(imported[field.path])
    validation = provider.validate_body(
        MessageDefinition(message_code, message['name'], message['structure_id']),
        structure, imported, mode=GenerationMode.TEST,
    )
    evaluation = next(item for item in validation.rule_evaluations if item.rule_id == rule['rule_id'])
    assert evaluation.status is RuleStatus.PASS
    assert not any(issue.code == "CLASSIFIER_VALUE_INVALID" and issue.field_path == field.path
                   for issue in validation.issues)


def _classifier_cases():
    """All declared classifier operations, retaining message/target/ref identity."""
    rules = ProcessPackageLoader.load_rules(V130 / "message_rules")
    messages = {
        item['message_code']: item
        for item in json.loads((V130 / "messages.yaml").read_text())['messages']
    }
    structures = ProcessPackageLoader.load_structures(V130 / "structures")
    cases = []
    for message_code, message_rules in sorted(rules.items()):
        for rule in message_rules.structured_rules:
            if rule.get("operation") != "CLASSIFIER":
                continue
            message = messages[message_code]
            structure = structures[(message['structure_id'], message['structure_version'])]
            target = rule['target']
            if target not in {field.path for field in structure.fields}:
                prefix = f"{structure.root_element}/"
                if target.startswith(prefix):
                    target = target[len(prefix):]
            cases.append((message_code, message, structure, message_rules, rule, target))
    return cases


@pytest.mark.parametrize(
    "message_code,message,structure,message_rules,rule,target",
    _classifier_cases(),
    ids=lambda value: value if isinstance(value, str) and value.startswith("P.MM.01.MSG.") else None,
)
def test_every_classifier_rule_has_exact_runtime_binding_and_isolated_values(
    message_code, message, structure, message_rules, rule, target,
):
    _, _, classifiers, _ = _runtime_components()
    assert target in {field.path for field in structure.fields}, (message_code, target)
    ref = str(rule['classifier_ref'])
    assert ref in classifiers, (message_code, target, ref)
    allowed = classifiers[ref]
    valid_code = next(iter(allowed))
    other_sets = [values for other_ref, values in classifiers.items() if other_ref != ref]
    foreign = next((value for values in other_sets for value in values if value not in allowed), None)
    invalid_code = foreign or "__INVALID_CLASSIFIER_CODE__"

    # Isolate the selected rule so this component assertion is independent of
    # unrelated incomplete/deferred rules in this draft message.
    isolated_rules = SimpleNamespace(
        **{name: getattr(message_rules, name) for name in message_rules.__dataclass_fields__}
    )
    isolated_rules.structured_rules = (rule,)
    provider = StructuredProcessBodyProvider(SimpleNamespace(
        rules={message_code: isolated_rules}, classifier_values=classifiers,
    ))
    definition = MessageDefinition(message_code, message['name'], message['structure_id'])
    rule_values = {ancestor: {} for ancestor in rule.get('ancestors', ())}
    condition = rule.get('condition') or {}
    if condition.get('target'):
        rule_values[condition['target']] = condition.get('allowed_values', [None])[0]
    rule_values[target] = valid_code

    valid = provider.validate_body(
        definition, structure, rule_values, mode=GenerationMode.TEST,
    )
    assert next(e for e in valid.rule_evaluations if e.rule_id == rule['rule_id']).status is RuleStatus.PASS
    assert not any(issue.code == "CLASSIFIER_VALUE_INVALID" and issue.field_path == target for issue in valid.issues)

    invalid = provider.validate_body(
        definition, structure, {**rule_values, target: invalid_code}, mode=GenerationMode.TEST,
    )
    assert next(e for e in invalid.rule_evaluations if e.rule_id == rule['rule_id']).status is RuleStatus.FAIL
    assert any(issue.code == "CLASSIFIER_VALUE_INVALID" and issue.field_path == target for issue in invalid.issues)

    # Exact snapshot provenance/ref isolation: a code not in this ref must not
    # become valid merely because another classifier snapshot contains it.
    assert invalid_code not in allowed
    if foreign:
        assert any(foreign in other for other in other_sets)

    xml = provider._serialize(structure, provider._flatten(rule_values))
    imported = provider.extract_values(structure, xml)
    assert target in imported, (message_code, target, imported.keys())
    assert valid_code in repr(imported[target])
    roundtrip = provider.validate_body(definition, structure, imported, mode=GenerationMode.TEST)
    assert next(e for e in roundtrip.rule_evaluations if e.rule_id == rule['rule_id']).status is RuleStatus.PASS


def test_classifier_binding_audit_matrix_is_reconciled_with_runtime_rules_and_snapshots():
    with (ROOT / "codex_reports/OP26_P_MM_01/V130_STAGE3/CLASSIFIER_BINDING_AUDIT_20261202.csv").open(
        newline="", encoding="utf-8-sig",
    ) as stream:
        audit = list(csv.DictReader(stream))
    assert len(audit) == 47
    with (ROOT / "codex_reports/OP26_P_MM_01/V130_STAGE3/CLASSIFIER_RULE_USE_EVIDENCE_20261202.csv").open(
        newline="", encoding="utf-8-sig",
    ) as stream:
        baseline_evidence = list(csv.DictReader(stream))
    assert len(baseline_evidence) == 108
    with (ROOT / "codex_reports/OP26_P_MM_01/V130_STAGE3/CLASSIFIER_BINDING_CURRENT_20261203.csv").open(
        newline="", encoding="utf-8-sig",
    ) as stream:
        current_matrix = list(csv.DictReader(stream))

    snapshots = ProcessPackageLoader.load_classifier_values(V130 / "classifiers")
    rules = ProcessPackageLoader.load_rules(V130 / "message_rules")
    structures = ProcessPackageLoader.load_structures(V130 / "structures")
    struct_by_id = {}
    for (sid, _sver), sdef in structures.items():
        struct_by_id.setdefault(sid, sdef)
    messages = {
        m["message_code"]: m
        for m in json.loads((V130 / "messages.yaml").read_text(encoding="utf-8"))["messages"]
    }

    runtime_classifier_rules = [
        (msg_id, rule)
        for msg_id, message_rules in sorted(rules.items())
        for rule in message_rules.structured_rules
        if rule.get("operation") == "CLASSIFIER"
    ]
    used_refs = {str(rule["classifier_ref"]) for _msg_id, rule in runtime_classifier_rules}

    # Historical Stage 3 baseline: 47-row matrix (105 catalog uses) + 3 EAEU_MEMBER_STATES = 108.
    assert sum(int(row["message_rule_use_count"] or 0) for row in audit) == 105
    baseline_ids = {row["rule_id"] for row in baseline_evidence}
    runtime_ids = [rule["rule_id"] for _msg_id, rule in runtime_classifier_rules]
    assert len(runtime_ids) == len(set(runtime_ids)), "Duplicate CLASSIFIER rule_id detected"
    assert baseline_ids.issubset(set(runtime_ids)), "Stage 3 baseline CLASSIFIER rules missing"
    assert sum(
        1 for _msg_id, rule in runtime_classifier_rules if rule.get("classifier_ref") == "EAEU_MEMBER_STATES"
    ) == 3
    assert "EAEU_MEMBER_STATES" not in {row["classifier_code"] for row in audit}

    # Reconcile delta from Stage 3 baseline (108) -> current runtime (direct additions + inheritance).
    added_rules = [(msg_id, rule) for msg_id, rule in runtime_classifier_rules if rule["rule_id"] not in baseline_ids]
    direct_added = [(msg_id, rule) for msg_id, rule in added_rules if ".INHERITED." not in rule["rule_id"]]
    inherited_added = [(msg_id, rule) for msg_id, rule in added_rules if ".INHERITED." in rule["rule_id"]]
    assert {str(rule.get("classifier_ref")) for _msg_id, rule in direct_added} <= {"1041", "1066", "2040", "2058"}
    assert {msg_id for msg_id, _rule in inherited_added} <= {"P.MM.01.MSG.002", "P.MM.01.MSG.035"}
    assert len(runtime_classifier_rules) == len(baseline_evidence) + len(direct_added) + len(inherited_added)

    # No duplicate (message_code, target, classifier_ref) bindings; every target & snapshot must resolve.
    seen_bindings = set()
    for msg_id, rule in runtime_classifier_rules:
        ref = str(rule["classifier_ref"])
        target = str(rule["target"])
        binding = (msg_id, target, ref)
        assert binding not in seen_bindings, f"Duplicate classifier binding: {binding}"
        seen_bindings.add(binding)
        msg_def = messages[msg_id]
        struct = structures.get((msg_def["structure_id"], msg_def.get("structure_version"))) or struct_by_id[msg_def["structure_id"]]
        assert target in {f.path for f in struct.fields}, f"Invalid XML target {target} in {msg_id}"
        assert ref in snapshots and len(snapshots[ref]) > 0, f"Missing runtime snapshot for {ref}"

    # Verify declarative vs runtime consistency against current matrix.
    matrix_by_id = {row["rule_id"]: row for row in current_matrix}
    assert len(matrix_by_id) == len(current_matrix) == len(runtime_classifier_rules)
    for msg_id, rule in runtime_classifier_rules:
        row = matrix_by_id[rule["rule_id"]]
        assert row["message_code"] == msg_id
        assert row["classifier_ref"] == str(rule["classifier_ref"])
        assert row["target"] == str(rule["target"])
        assert row["inherited"] == ("YES" if ".INHERITED." in rule["rule_id"] else "NO")

    for row in audit:
        ref = row["classifier_code"]
        if row["declared_status"] == "COMPLETE_OFFICIAL_SNAPSHOT":
            assert ref in snapshots or row["official_nsi_code"] in snapshots
        if row["declared_status"] == "SOURCE_BLOCKED":
            assert ref not in snapshots and row["official_nsi_code"] not in snapshots
        if row["declared_status"] == "METADATA_ONLY_NON_FLAT_CODES":
            # 1066 (P.CLS.048) was later resolved from official NSI source capture (8 codes).
            if row["official_nsi_code"] == "1066":
                assert "1066" in snapshots and len(snapshots["1066"]) == 8
            else:
                assert ref not in snapshots and row["official_nsi_code"] not in snapshots
        if row["message_rule_use_count"]:
            # Catalog-level aliases may be distinct from canonical dataset refs;
            # every actual rule ref must nevertheless resolve or remain explicitly blocked.
            matching = [candidate for candidate in (ref, row["official_nsi_code"]) if candidate]
            assert any(candidate in snapshots for candidate in matching) or ref not in used_refs


def test_msg007_country_requirements_enforce_both_country_and_member_state_sets():
    """Rows 1-2: codeListId=2021, country snapshot, and EAEU membership are distinct checks."""
    provider, rules, classifiers, structures = _runtime_components()
    message_code = "P.MM.01.MSG.007"
    message = next(item for item in json.loads((V130 / "messages.yaml").read_text())['messages']
                   if item['message_code'] == message_code)
    structure = structures[(message['structure_id'], message['structure_version'])]
    values = {
        "UnifiedCountryCode": "RU",
        "UnifiedCountryCode/@codeListId": "2021",
    }
    definition = MessageDefinition(message_code, message['name'], message['structure_id'])

    valid = provider.validate_body(definition, structure, values, mode=GenerationMode.TEST)
    row_rules = {
        (rule['source_row_id'], rule['operation']): rule
        for rule in rules[message_code].structured_rules
        if rule.get('operation') in {'FIXED', 'CLASSIFIER'}
    }
    assert len(classifiers['2021']) == 249
    assert len(classifiers['EAEU_MEMBER_STATES']) == 5
    fixed_rule = row_rules[('P.MM.01.MSG.007.SOURCE_ROW.1', 'FIXED')]
    country_rule = row_rules[('P.MM.01.MSG.007.SOURCE_ROW.1', 'CLASSIFIER')]
    member_rule = row_rules[('P.MM.01.MSG.007.SOURCE_ROW.2', 'CLASSIFIER')]
    assert member_rule['classifier_ref'] == 'EAEU_MEMBER_STATES'
    by_id = {evaluation.rule_id: evaluation for evaluation in valid.rule_evaluations}
    assert by_id[fixed_rule['rule_id']].status is RuleStatus.PASS
    assert by_id[country_rule['rule_id']].status is RuleStatus.PASS
    assert by_id[member_rule['rule_id']].status is RuleStatus.PASS

    # US is a valid world-country code and correct codeListId, but not an EAEU
    # member state; it must fail only the source-traced second requirement.
    foreign_member = provider.validate_body(
        definition, structure,
        {"UnifiedCountryCode": "US", "UnifiedCountryCode/@codeListId": "2021"},
        mode=GenerationMode.TEST,
    )
    by_id = {evaluation.rule_id: evaluation for evaluation in foreign_member.rule_evaluations}
    assert by_id[country_rule['rule_id']].status is RuleStatus.PASS
    assert by_id[member_rule['rule_id']].status is RuleStatus.FAIL

    wrong_list = provider.validate_body(
        definition, structure,
        {**values, "UnifiedCountryCode/@codeListId": "P.CLS.001"},
        mode=GenerationMode.TEST,
    )
    by_id = {evaluation.rule_id: evaluation for evaluation in wrong_list.rule_evaluations}
    assert by_id[fixed_rule['rule_id']].status is RuleStatus.FAIL


@pytest.mark.parametrize("mutation", [
    {"complete": False},
    {"publication_status": "draft"},
    {"official_version_id": ""},
    {"snapshot_date": ""},
    {"sources": []},
    {"expected_count": 3},
    {"values": ["duplicate", "duplicate"]},
    {"classifier_refs": ["", "P.CLS.TEST"]},
])
def test_classifier_loader_rejects_missing_or_incompatible_snapshot_evidence(tmp_path, mutation):
    snapshot = {
        "format": "EAEU_CLASSIFIER_SNAPSHOT_V1",
        "classifier_refs": ["P.CLS.TEST"],
        "snapshot_date": "2026-10-23",
        "official_version_id": "OFFICIAL-V1",
        "publication_status": "published",
        "complete": True,
        "expected_count": 2,
        "values": ["A", "B"],
        "sources": [{"url": "https://example.invalid/official-source"}],
    }
    snapshot.update(mutation)
    (tmp_path / "invalid.json").write_text(json.dumps(snapshot), encoding="utf-8")
    with pytest.raises(ProcessPackageValidationError) as error:
        ProcessPackageLoader.load_classifier_values(tmp_path)
    assert error.value.code == "INVALID_CLASSIFIER_SNAPSHOT"


def test_classifier_loader_does_not_treat_unknown_or_absent_data_as_snapshot(tmp_path):
    assert ProcessPackageLoader.load_classifier_values(tmp_path) == {}
    (tmp_path / "metadata-only.json").write_text(json.dumps({
        "classifier_code": "P.CLS.TEST", "values": ["invented"],
    }), encoding="utf-8")
    assert ProcessPackageLoader.load_classifier_values(tmp_path) == {}


def test_classifier_rule_with_missing_runtime_snapshot_is_not_evaluated_as_pass():
    from eaeu_xml.process_packages.rules_engine import StructuredRuleEvaluator

    rule = {
        "kind": "field_constraint", "operation": "CLASSIFIER", "target": "Country",
        "classifier_ref": "MISSING_SNAPSHOT", "rule_id": "missing-snapshot",
    }
    evaluation = StructuredRuleEvaluator({}).evaluate(rule, {"Country": "RU"})
    assert evaluation.status is RuleStatus.NOT_EVALUATED_EXTERNAL_REFERENCE


@pytest.mark.parametrize("message_code", ["P.MM.01.MSG.001", "P.MM.01.MSG.002", "P.MM.01.MSG.034", "P.MM.01.MSG.035"])
def test_classifier_1066_address_kind_code_valid_invalid_and_missing(message_code):
    provider, rules, classifiers, structures = _runtime_components()
    assert set(classifiers["1066"]) == {"01", "02", "03", "04", "05", "06", "07", "99"}
    message = next(
        item for item in json.loads((V130 / "messages.yaml").read_text(encoding="utf-8"))["messages"]
        if item["message_code"] == message_code
    )
    structure = structures[(message["structure_id"], message["structure_version"])]
    definition = MessageDefinition(message_code, message["name"], message["structure_id"])
    cls_rules = [
        r for r in rules[message_code].structured_rules
        if r.get("operation") == "CLASSIFIER" and r.get("classifier_ref") == "1066"
    ]
    assert len(cls_rules) == (4 if message_code in {"P.MM.01.MSG.001", "P.MM.01.MSG.002"} else 3)
    rule = cls_rules[0]
    target = rule["target"]
    parent_addr = target.rpartition("/")[0]

    valid = provider.validate_body(definition, structure, {target: "01"}, mode=GenerationMode.TEST)
    assert next(e for e in valid.rule_evaluations if e.rule_id == rule["rule_id"]).status is RuleStatus.PASS

    invalid = provider.validate_body(definition, structure, {target: "88"}, mode=GenerationMode.TEST)
    assert next(e for e in invalid.rule_evaluations if e.rule_id == rule["rule_id"]).status is RuleStatus.FAIL

    req_rule = next(
        r for r in rules[message_code].structured_rules
        if r.get("operation") == "REQUIRED" and r.get("target") == target
    )
    missing = provider.validate_body(definition, structure, {parent_addr: ""}, mode=GenerationMode.TEST)
    assert next(e for e in missing.rule_evaluations if e.rule_id == req_rule["rule_id"]).status is RuleStatus.FAIL
