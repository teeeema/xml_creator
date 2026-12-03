import unittest

from eaeu_xml.process_packages.rules_engine import RuleStatus, StructuredRuleEvaluator


class Op26V130DeferredBatchesTests(unittest.TestCase):
    def setUp(self):
        self.evaluator = StructuredRuleEvaluator()

    def test_any_of_condition_positive_negative_missing_and_not_applicable(self):
        rule = {
            "rule_id": "TEST.ANY_OF",
            "kind": "field_constraint",
            "operation": "REQUIRED",
            "target": "Group/Active",
            "ancestors": ["Group"],
            "container": True,
            "condition": {
                "target": "Group/RoleName",
                "allowed_values": ["действующее вещество"],
                "any_of": [
                    {"target": "Group/RoleName", "allowed_values": ["действующее вещество"]},
                    {"target": "Group/RoleCode", "allowed_values": ["01", "действующее вещество"]},
                ],
            },
        }
        # Positive: first branch matches and target is present
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Group": None, "Group/RoleName": "действующее вещество", "Group/Active": None}).status,
            RuleStatus.PASS,
        )
        # Positive: second branch matches and target is present
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Group": None, "Group/RoleCode": "01", "Group/Active": None}).status,
            RuleStatus.PASS,
        )
        # Negative: condition matches, target missing -> FAIL
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Group": None, "Group/RoleCode": "01"}).status,
            RuleStatus.FAIL,
        )
        # Conditional applicability: one branch FALSE, other UNKNOWN -> NOT_EVALUATED_EXTERNAL_CONTEXT
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Group": None, "Group/RoleCode": "02"}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )
        # Conditional applicability: both branches FALSE -> NOT_APPLICABLE
        self.assertEqual(
            self.evaluator.evaluate(
                rule,
                {"Group": None, "Group/RoleName": "вспомогательное вещество", "Group/RoleCode": "02"},
            ).status,
            RuleStatus.NOT_APPLICABLE,
        )
        # Missing data: all condition fields missing -> NOT_EVALUATED_EXTERNAL_CONTEXT
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Group": None, "Group/Active": None}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )

    def test_min_occurs_condition_positive_negative_and_not_applicable(self):
        rule = {
            "rule_id": "TEST.MIN_OCCURS",
            "kind": "field_constraint",
            "operation": "REQUIRED",
            "target": "Root/Item/Name",
            "ancestors": ["Root", "Root/Item"],
            "container": False,
            "condition": {"target": "Root/Item", "min_occurs": 2},
        }
        # Positive: 2 instances, both have Name
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Root": None, "Root/Item": [None, None], "Root/Item/Name": ["a", "b"]}).status,
            RuleStatus.PASS,
        )
        # Negative: 2 instances, one missing Name -> FAIL
        self.assertEqual(
            self.evaluator.evaluate(
                rule,
                {"Root": None, "Root/Item": [None, None], "Root/Item/Code": ["1", "2"], "Root/Item/Name": ["a", None]},
            ).status,
            RuleStatus.FAIL,
        )
        # Conditional applicability: only 1 instance -> NOT_APPLICABLE
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Root": None, "Root/Item": [None]}).status,
            RuleStatus.NOT_APPLICABLE,
        )

    def test_single_element_list_condition_normalization(self):
        rule = {
            "rule_id": "TEST.LIST_COND",
            "kind": "field_constraint",
            "operation": "REQUIRED",
            "target": "Root/Details",
            "ancestors": ["Root"],
            "container": True,
            "condition": {"target": "Root/Country/KindCode", "allowed_values": ["01"]},
        }
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Root": None, "Root/Country/KindCode": ["01"], "Root/Details": None}).status,
            RuleStatus.PASS,
        )
        self.assertEqual(
            self.evaluator.evaluate(rule, {"Root": None, "Root/Country/KindCode": ["02"]}).status,
            RuleStatus.NOT_APPLICABLE,
        )

    def test_batch5_three_valued_logic_and_edge_cases(self):
        any_of_rule = {
            "rule_id": "TEST.3VL",
            "kind": "field_constraint",
            "operation": "REQUIRED",
            "target": "Group/Target",
            "ancestors": ["Group"],
            "container": False,
            "condition": {
                "any_of": [
                    {"target": "Group/A", "allowed_values": ["1"]},
                    {"target": "Group/B", "allowed_values": ["2"]},
                ],
            },
        }
        # TRUE OR UNKNOWN = TRUE -> evaluates target (FAIL when missing)
        self.assertEqual(
            self.evaluator.evaluate(any_of_rule, {"Group": None, "Group/A": "1"}).status,
            RuleStatus.FAIL,
        )
        # UNKNOWN OR TRUE = TRUE -> evaluates target (PASS when present)
        self.assertEqual(
            self.evaluator.evaluate(any_of_rule, {"Group": None, "Group/B": "2", "Group/Target": "ok"}).status,
            RuleStatus.PASS,
        )
        # FALSE OR UNKNOWN = UNKNOWN
        self.assertEqual(
            self.evaluator.evaluate(any_of_rule, {"Group": None, "Group/A": "0"}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )
        # FALSE OR FALSE = FALSE -> NOT_APPLICABLE
        self.assertEqual(
            self.evaluator.evaluate(any_of_rule, {"Group": None, "Group/A": "0", "Group/B": "0"}).status,
            RuleStatus.NOT_APPLICABLE,
        )
        # UNKNOWN OR UNKNOWN = UNKNOWN
        self.assertEqual(
            self.evaluator.evaluate(any_of_rule, {"Group": None}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )
        # Empty / whitespace values are treated as UNKNOWN
        self.assertEqual(
            self.evaluator.evaluate(any_of_rule, {"Group": None, "Group/A": "", "Group/B": "   "}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )
        # Missing parent container -> NOT_EVALUATED_EXTERNAL_CONTEXT
        self.assertEqual(
            self.evaluator.evaluate(any_of_rule, {}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )

    def test_batch5_repeating_instances_nested_min_occurs_and_multi_value_lists(self):
        # Multiple instances of repeating structure: per-instance scope
        any_of_rule = {
            "rule_id": "TEST.REPEAT",
            "kind": "field_constraint",
            "operation": "REQUIRED",
            "target": "Group/Target",
            "ancestors": ["Group"],
            "container": False,
            "condition": {
                "any_of": [
                    {"target": "Group/A", "allowed_values": ["1"]},
                    {"target": "Group/B", "allowed_values": ["2"]},
                ],
            },
        }
        # Instance 0: FALSE OR FALSE (NOT_APPLICABLE); Instance 1: TRUE OR UNKNOWN (FAIL)
        self.assertEqual(
            self.evaluator.evaluate(
                any_of_rule,
                {"Group": [None, None], "Group/A": ["0", "1"], "Group/B": ["0", None], "Group/Target": [None, None]},
            ).status,
            RuleStatus.FAIL,
        )
        # Instance 0: FALSE OR FALSE; Instance 1: TRUE OR UNKNOWN (PASS)
        self.assertEqual(
            self.evaluator.evaluate(
                any_of_rule,
                {"Group": [None, None], "Group/A": ["0", "1"], "Group/B": ["0", None], "Group/Target": [None, "ok"]},
            ).status,
            RuleStatus.PASS,
        )
        # Instance 0: FALSE OR FALSE; Instance 1: FALSE OR UNKNOWN -> NOT_EVALUATED_EXTERNAL_CONTEXT
        self.assertEqual(
            self.evaluator.evaluate(
                any_of_rule,
                {"Group": [None, None], "Group/A": ["0", "0"], "Group/B": ["0", None]},
            ).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )

        # Nested min_occurs on Outer -> Inner
        nested_min_occurs = {
            "rule_id": "TEST.NESTED_MIN_OCCURS",
            "kind": "field_constraint",
            "operation": "REQUIRED",
            "target": "Outer/Inner/Label",
            "ancestors": ["Outer", "Outer/Inner"],
            "container": False,
            "condition": {"target": "Outer/Inner", "min_occurs": 2},
        }
        # Outer[0] has 2 Inner with Label, Outer[1] has 1 Inner without Label -> PASS
        self.assertEqual(
            self.evaluator.evaluate(
                nested_min_occurs,
                {
                    "Outer": [None, None],
                    "Outer/Inner": [[None, None], [None]],
                    "Outer/Inner/Label": [["a", "b"], [None]],
                },
            ).status,
            RuleStatus.PASS,
        )
        # Outer[0] has 2 Inner, second missing Label -> FAIL
        self.assertEqual(
            self.evaluator.evaluate(
                nested_min_occurs,
                {
                    "Outer": [None, None],
                    "Outer/Inner": [[None, None], [None]],
                    "Outer/Inner/Label": [["a", None], [None]],
                    "Outer/Inner/Code": [["1", "2"], ["3"]],
                },
            ).status,
            RuleStatus.FAIL,
        )

        # Multi-value list on single parent condition field
        list_rule = {
            "rule_id": "TEST.MULTI_LIST",
            "kind": "field_constraint",
            "operation": "REQUIRED",
            "target": "Root/Details",
            "ancestors": ["Root"],
            "container": True,
            "condition": {"target": "Root/Code", "allowed_values": ["01"]},
        }
        self.assertEqual(
            self.evaluator.evaluate(list_rule, {"Root": None, "Root/Code": ["02", "01"], "Root/Details": None}).status,
            RuleStatus.PASS,
        )
        self.assertEqual(
            self.evaluator.evaluate(list_rule, {"Root": None, "Root/Code": ["02", "03"]}).status,
            RuleStatus.NOT_APPLICABLE,
        )
        self.assertEqual(
            self.evaluator.evaluate(list_rule, {"Root": None, "Root/Code": [None, None]}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )

    def test_batch6_msg020_and_msg031_doc_code_99999_all_six_scenarios(self):
        from pathlib import Path
        from eaeu_xml.application import DevelopmentCatalogHarness

        v130 = Path(__file__).resolve().parents[2] / "P.MM.01_OP_26" / "versions" / "1.3.0"
        target_rule_ids = {
            "P.MM.01.MSG.020": [
                "P.MM.01.MSG.020.SOURCE_ROW.11.A8351cdf5aa1a",
                "P.MM.01.MSG.020.SOURCE_ROW.30.A8351cdf5aa1a",
            ],
            "P.MM.01.MSG.031": [
                "P.MM.01.MSG.031.SOURCE_ROW.14.A8351cdf5aa1a",
                "P.MM.01.MSG.031.SOURCE_ROW.34.A8351cdf5aa1a",
            ],
        }
        with DevelopmentCatalogHarness(v130) as harness:
            engine = harness.application._engine(harness.process_code)
            for msg_code, rule_ids in target_rule_ids.items():
                # Scenario 1: RegistrationFileIndicator='0', DocCode absent -> NOT_APPLICABLE
                s1 = {"RegistrationDossierDocDetails": None, "RegistrationDossierDocDetails/RegistrationFileIndicator": "0"}
                res1 = {ev.rule_id: ev.status for ev in engine.validate_body(msg_code, s1, mode="TEST").rule_evaluations}
                for rid in rule_ids:
                    self.assertEqual(res1[rid], RuleStatus.NOT_APPLICABLE)

                # Scenario 2: RegistrationFileIndicator='1', DocCode absent -> NOT_EVALUATED_EXTERNAL_CONTEXT
                s2 = {"RegistrationDossierDocDetails": None, "RegistrationDossierDocDetails/RegistrationFileIndicator": "1"}
                res2 = {ev.rule_id: ev.status for ev in engine.validate_body(msg_code, s2, mode="TEST").rule_evaluations}
                for rid in rule_ids:
                    self.assertEqual(res2[rid], RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)

                # Scenario 3: DocCode == '99999' (Indicator='1') -> FAIL without DocName, PASS with DocName
                s3_fail = {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/RegistrationFileIndicator": "1",
                    "RegistrationDossierDocDetails/DrugRegistrationDocCode": "99999",
                }
                res3_fail = {ev.rule_id: ev.status for ev in engine.validate_body(msg_code, s3_fail, mode="TEST").rule_evaluations}
                for rid in rule_ids:
                    self.assertEqual(res3_fail[rid], RuleStatus.FAIL)
                s3_pass = {**s3_fail, "RegistrationDossierDocDetails/DrugRegistrationDocName": "Другой документ"}
                res3_pass = {ev.rule_id: ev.status for ev in engine.validate_body(msg_code, s3_pass, mode="TEST").rule_evaluations}
                for rid in rule_ids:
                    self.assertEqual(res3_pass[rid], RuleStatus.PASS)

                # Scenario 4: DocCode has another valid value -> NOT_APPLICABLE
                s4 = {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/RegistrationFileIndicator": "1",
                    "RegistrationDossierDocDetails/DrugRegistrationDocCode": "01001",
                }
                res4 = {ev.rule_id: ev.status for ev in engine.validate_body(msg_code, s4, mode="TEST").rule_evaluations}
                for rid in rule_ids:
                    self.assertEqual(res4[rid], RuleStatus.NOT_APPLICABLE)

                # Scenario 5: DocCode present in forbidden branch (Indicator='0') -> rule NOT_APPLICABLE, FORBIDDEN rule FAIL
                s5 = {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/RegistrationFileIndicator": "0",
                    "RegistrationDossierDocDetails/DrugRegistrationDocCode": "99999",
                }
                evals5 = engine.validate_body(msg_code, s5, mode="TEST").rule_evaluations
                res5 = {ev.rule_id: ev.status for ev in evals5}
                for rid in rule_ids:
                    self.assertEqual(res5[rid], RuleStatus.NOT_APPLICABLE)
                forbidden_fails = [
                    ev for ev in evals5
                    if ev.status == RuleStatus.FAIL and "FORBIDDEN RegistrationDossierDocDetails/DrugRegistrationDocCode" in ev.message
                ]
                self.assertTrue(forbidden_fails)

                # Scenario 6: Parent structure absent -> NOT_EVALUATED_EXTERNAL_CONTEXT
                res6 = {ev.rule_id: ev.status for ev in engine.validate_body(msg_code, {}, mode="TEST").rule_evaluations}
                for rid in rule_ids:
                    self.assertEqual(res6[rid], RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)

    def test_batch7_doc_uuid_v5_service_and_predicate(self):
        import base64
        import hashlib
        import uuid
        from eaeu_xml.process_packages.doc_uuid import (
            NIL_UUID,
            compute_doc_uuid_from_base64,
            compute_doc_uuid_from_bytes,
            compute_doc_uuid_from_xml,
        )

        payload = b"DBF-or-PDF-binary-content-\x00\x01\xff"
        b64 = base64.b64encode(payload).decode("ascii")
        expected_sha1 = hashlib.sha1(payload).hexdigest()
        expected_uuid = str(uuid.uuid5(NIL_UUID, expected_sha1))

        # Determinism & exact normative vector
        self.assertEqual(compute_doc_uuid_from_bytes(payload), expected_uuid)
        self.assertEqual(compute_doc_uuid_from_base64(b64), expected_uuid)
        self.assertEqual(compute_doc_uuid_from_bytes(payload), compute_doc_uuid_from_bytes(payload))

        # Encoding specifics for XML payload (UTF-8 non-ASCII)
        xml_text = "<Doc>Тест</Doc>"
        self.assertEqual(
            compute_doc_uuid_from_xml(xml_text),
            compute_doc_uuid_from_bytes(xml_text.encode("utf-8")),
        )

        # Invalid base64 / empty payload
        with self.assertRaises(ValueError):
            compute_doc_uuid_from_base64("not-valid-base64!!!")
        with self.assertRaises(ValueError):
            compute_doc_uuid_from_base64("   ")

        rule = {
            "rule_id": "TEST.DOC_UUID",
            "kind": "doc_uuid_v5",
            "target": "RegistrationDossierDocDetails/DocUUId",
            "ancestors": ["RegistrationDossierDocDetails"],
            "binary_source": "RegistrationDossierDocDetails/DocCopyBinaryText",
            "xml_sources": ["RegistrationDossierDocDetails/AnyDetails/*", "RegistrationDossierDocDetails/AnyDetails"],
        }
        # Valid DocUUId -> PASS
        self.assertEqual(
            self.evaluator.evaluate(
                rule,
                {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/DocCopyBinaryText": b64,
                    "RegistrationDossierDocDetails/DocUUId": expected_uuid.upper(),
                },
            ).status,
            RuleStatus.PASS,
        )
        # Modified source file -> FAIL
        modified_b64 = base64.b64encode(payload + b"!").decode("ascii")
        self.assertEqual(
            self.evaluator.evaluate(
                rule,
                {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/DocCopyBinaryText": modified_b64,
                    "RegistrationDossierDocDetails/DocUUId": expected_uuid,
                },
            ).status,
            RuleStatus.FAIL,
        )
        # Invalid UUID format -> FAIL
        self.assertEqual(
            self.evaluator.evaluate(
                rule,
                {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/DocCopyBinaryText": b64,
                    "RegistrationDossierDocDetails/DocUUId": "not-a-uuid",
                },
            ).status,
            RuleStatus.FAIL,
        )
        # Invalid base64 format -> FAIL
        self.assertEqual(
            self.evaluator.evaluate(
                rule,
                {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/DocCopyBinaryText": "!!!",
                    "RegistrationDossierDocDetails/DocUUId": expected_uuid,
                },
            ).status,
            RuleStatus.FAIL,
        )
        # Missing source file -> NOT_EVALUATED_EXTERNAL_CONTEXT
        self.assertEqual(
            self.evaluator.evaluate(
                rule,
                {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/DocUUId": expected_uuid,
                },
            ).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )
        # Missing parent context -> NOT_EVALUATED_EXTERNAL_CONTEXT
        self.assertEqual(
            self.evaluator.evaluate(rule, {}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )
        # XML source fallback -> PASS
        self.assertEqual(
            self.evaluator.evaluate(
                rule,
                {
                    "RegistrationDossierDocDetails": None,
                    "RegistrationDossierDocDetails/AnyDetails": xml_text,
                    "RegistrationDossierDocDetails/DocUUId": compute_doc_uuid_from_xml(xml_text),
                },
            ).status,
            RuleStatus.PASS,
        )

    def test_batch8_declarative_table_inheritance_and_guards(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from eaeu_xml.core.errors import ProcessPackageValidationError
        from eaeu_xml.process_packages.loader import ProcessPackageLoader

        with TemporaryDirectory() as tmp:
            rules_dir = Path(tmp)
            (rules_dir / "M1.yaml").write_text(json.dumps({
                "message_code": "M1",
                "structure_id": "S1",
                "structured_rules": [
                    {"rule_id": "M1.SOURCE_ROW.1.A", "source_row_id": "M1.SOURCE_ROW.1", "kind": "field_constraint", "operation": "REQUIRED", "target": "A"},
                    {"rule_id": "M1.SOURCE_ROW.2.B", "source_row_id": "M1.SOURCE_ROW.2", "kind": "field_constraint", "operation": "REQUIRED", "target": "B"},
                    {"rule_id": "M1.SOURCE_ROW.3.C", "source_row_id": "M1.SOURCE_ROW.3", "kind": "field_constraint", "operation": "REQUIRED", "target": "C"},
                ],
            }))
            (rules_dir / "M2.yaml").write_text(json.dumps({
                "message_code": "M2",
                "structure_id": "S1",
                "structured_rules": [
                    {"rule_id": "M2.SOURCE_ROW.1.B", "source_row_id": "M2.SOURCE_ROW.1", "inherited_source_row": "M1.SOURCE_ROW.2", "kind": "field_constraint", "operation": "REQUIRED", "target": "B"},
                    {"rule_id": "M2.SOURCE_ROW.2.INHERIT", "source_row_id": "M2.SOURCE_ROW.2", "kind": "table_inheritance", "source_message": "M1", "row_range": [2, 3], "exclude_source_rows": []},
                ],
            }))
            loaded = ProcessPackageLoader.load_rules(rules_dir)
            m2_inherited = [r.get("inherited_source_row") for r in loaded["M2"].structured_rules]
            # Row 1 excluded by range, Row 2 deduplicated, Row 3 inherited
            self.assertEqual(m2_inherited, ["M1.SOURCE_ROW.2", "M1.SOURCE_ROW.3"])

            # Structure mismatch must fail closed
            (rules_dir / "M3.yaml").write_text(json.dumps({
                "message_code": "M3",
                "structure_id": "S_OTHER",
                "structured_rules": [
                    {"rule_id": "M3.INHERIT", "kind": "table_inheritance", "source_message": "M1", "row_range": [1, 3]},
                ],
            }))
            with self.assertRaises(ProcessPackageValidationError) as err:
                ProcessPackageLoader.load_rules(rules_dir)
            self.assertEqual(err.exception.code, "INHERITANCE_STRUCTURE_MISMATCH")
            (rules_dir / "M3.yaml").unlink()

            # Cycle detection must fail closed
            (rules_dir / "M1.yaml").write_text(json.dumps({
                "message_code": "M1",
                "structure_id": "S1",
                "structured_rules": [
                    {"rule_id": "M1.INHERIT", "kind": "table_inheritance", "source_message": "M2", "row_range": [1, 3]},
                ],
            }))
            with self.assertRaises(ProcessPackageValidationError) as cyc:
                ProcessPackageLoader.load_rules(rules_dir)
            self.assertEqual(cyc.exception.code, "CYCLIC_RULE_INHERITANCE")

        # Verify MSG.002 and MSG.035 in v1.3.0 no longer emit INHERITED_RANGE_PARTIAL
        from eaeu_xml.application import DevelopmentCatalogHarness
        v130 = Path(__file__).resolve().parents[2] / "P.MM.01_OP_26" / "versions" / "1.3.0"
        with DevelopmentCatalogHarness(v130) as harness:
            engine = harness.application._engine(harness.process_code)
            for msg_code in ("P.MM.01.MSG.002", "P.MM.01.MSG.035"):
                rules = engine.package.rules[msg_code].structured_rules
                self.assertFalse(any("INHERITED_RANGE_PARTIAL" in (r.get("diagnostic") or "") for r in rules))

    def test_batch9_section_vii_classifiers_1041_and_1066(self):
        from pathlib import Path
        from eaeu_xml.application import DevelopmentCatalogHarness

        v130 = Path(__file__).resolve().parents[2] / "P.MM.01_OP_26" / "versions" / "1.3.0"
        with DevelopmentCatalogHarness(v130) as harness:
            engine = harness.application._engine(harness.process_code)

            # CommunicationChannelCode (1041): EM passes, INVALID fails
            comm_path = "DrugRegistrationDetails/RegistrationCertificateHolderDetails/CommunicationDetails/CommunicationChannelCode"
            comm_base = {
                "DrugRegistrationDetails": None,
                "DrugRegistrationDetails/RegistrationCertificateHolderDetails": None,
                "DrugRegistrationDetails/RegistrationCertificateHolderDetails/CommunicationDetails": None,
            }
            pass_evals = {
                ev.rule_id: ev.status
                for ev in engine.validate_body("P.MM.01.MSG.001", {**comm_base, comm_path: "EM"}, mode="TEST").rule_evaluations
            }
            self.assertEqual(pass_evals["P.MM.01.MSG.001.SOURCE_ROW.73.CLS_1041_4"], RuleStatus.PASS)

            fail_evals = {
                ev.rule_id: ev.status
                for ev in engine.validate_body("P.MM.01.MSG.001", {**comm_base, comm_path: "BAD_CODE"}, mode="TEST").rule_evaluations
            }
            self.assertEqual(fail_evals["P.MM.01.MSG.001.SOURCE_ROW.73.CLS_1041_4"], RuleStatus.FAIL)

            # AddressKindCode: REQUIRED when AddressV4Details present, CLASSIFIER 1066 -> NOT_EVALUATED_EXTERNAL_REFERENCE
            addr_prefix = "DrugRegistrationDetails/RegistrationCertificateHolderDetails/AddressV4Details"
            addr_missing = {
                "DrugRegistrationDetails": None,
                "DrugRegistrationDetails/RegistrationCertificateHolderDetails": None,
                addr_prefix: None,
            }
            req_fail = {
                ev.rule_id: ev.status
                for ev in engine.validate_body("P.MM.01.MSG.001", addr_missing, mode="TEST").rule_evaluations
            }
            self.assertEqual(req_fail["P.MM.01.MSG.001.SOURCE_ROW.68.REQ_ADDR_KIND_4"], RuleStatus.FAIL)

            addr_filled = {**addr_missing, f"{addr_prefix}/AddressKindCode": "01"}
            cls_evals = {
                ev.rule_id: ev.status
                for ev in engine.validate_body("P.MM.01.MSG.001", addr_filled, mode="TEST").rule_evaluations
            }
            self.assertEqual(cls_evals["P.MM.01.MSG.001.SOURCE_ROW.68.REQ_ADDR_KIND_4"], RuleStatus.PASS)
            self.assertEqual(cls_evals["P.MM.01.MSG.001.SOURCE_ROW.68.CLS_1066_4"], RuleStatus.PASS)
            bad_1066 = {**addr_missing, f"{addr_prefix}/AddressKindCode": "88"}
            bad_evals = {
                ev.rule_id: ev.status
                for ev in engine.validate_body("P.MM.01.MSG.001", bad_1066, mode="TEST").rule_evaluations
            }
            self.assertEqual(bad_evals["P.MM.01.MSG.001.SOURCE_ROW.68.CLS_1066_4"], RuleStatus.FAIL)

    def test_batch10_local_disambiguated_rules_and_zero_unsupported(self):
        from pathlib import Path
        from eaeu_xml.application import DevelopmentCatalogHarness

        # Generic value_in_collection predicate
        vic_rule = {
            "rule_id": "TEST.VIC",
            "kind": "value_in_collection",
            "target": "App/UnifiedCountryCode",
            "collection": "App/CountryRegs",
            "collection_field": "UnifiedCountryCode",
        }
        self.assertEqual(
            self.evaluator.evaluate(
                vic_rule,
                {"App": None, "App/UnifiedCountryCode": "RU", "App/CountryRegs": [None, None], "App/CountryRegs/UnifiedCountryCode": ["BY", "RU"]},
            ).status,
            RuleStatus.PASS,
        )
        self.assertEqual(
            self.evaluator.evaluate(
                vic_rule,
                {"App": None, "App/UnifiedCountryCode": "KZ", "App/CountryRegs": [None], "App/CountryRegs/UnifiedCountryCode": ["RU"]},
            ).status,
            RuleStatus.FAIL,
        )
        self.assertEqual(
            self.evaluator.evaluate(vic_rule, {"App": None}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )

        v130 = Path(__file__).resolve().parents[2] / "P.MM.01_OP_26" / "versions" / "1.3.0"
        with DevelopmentCatalogHarness(v130) as harness:
            engine = harness.application._engine(harness.process_code)

            # Verify zero UNSUPPORTED_RULE across all 41 v1.3.0 messages
            for msg_code in sorted(harness.message_transactions()):
                res = engine.validate_body(msg_code, harness.fill(msg_code), mode="TEST")
                unsupported = [ev for ev in res.rule_evaluations if ev.status == RuleStatus.UNSUPPORTED_RULE]
                self.assertEqual(unsupported, [], f"{msg_code} still has UNSUPPORTED_RULE: {unsupported}")

            # MSG.033.22 selection_cardinality with IN operator
            msg33_pass = {
                "DrugApprovalApplicationDetails": None,
                "DrugApprovalApplicationDetails/RegistrationDossierDocDetails": [None],
                "DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode": ["01003"],
                "DrugApprovalApplicationDetails/RegistrationNumberId": "REG-1",
            }
            ev33_pass = {ev.rule_id: ev.status for ev in engine.validate_body("P.MM.01.MSG.033", msg33_pass, mode="TEST").rule_evaluations}
            self.assertEqual(ev33_pass["P.MM.01.MSG.033.SOURCE_ROW.22.SEL_APP_DOC_CODE"], RuleStatus.PASS)
            self.assertEqual(ev33_pass["P.MM.01.MSG.033.SOURCE_ROW.8.REQ_REG_NUM_01003_01004"], RuleStatus.PASS)
            self.assertEqual(ev33_pass["P.MM.01.MSG.033.SOURCE_ROW.8.DEFERRED"], RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)

            msg33_fail = {
                "DrugApprovalApplicationDetails": None,
                "DrugApprovalApplicationDetails/RegistrationDossierDocDetails": [None],
                "DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode": ["01002"],
                "DrugApprovalApplicationDetails/RegistrationNumberId": "REG-1",
            }
            ev33_fail = {ev.rule_id: ev.status for ev in engine.validate_body("P.MM.01.MSG.033", msg33_fail, mode="TEST").rule_evaluations}
            self.assertEqual(ev33_fail["P.MM.01.MSG.033.SOURCE_ROW.7.FORBID_REG_NUM_01002"], RuleStatus.FAIL)

            # MSG.020 attribute 99 -> AttributeKindName REQUIRED
            msg20_fail = {
                "RegistrationDossierDocDetails": None,
                "RegistrationDossierDocDetails/DrugAttributeEnumText": None,
                "RegistrationDossierDocDetails/DrugAttributeEnumText/@DrugAttributeKindEnumCode": "99",
            }
            ev20 = {ev.rule_id: ev.status for ev in engine.validate_body("P.MM.01.MSG.020", msg20_fail, mode="TEST").rule_evaluations}
            self.assertEqual(ev20["P.MM.01.MSG.020.SOURCE_ROW.7.REQ_ATTR_KIND_NAME"], RuleStatus.FAIL)

    def test_batch15_applicability_min_occurs_and_file_name_scope(self):
        from pathlib import Path
        from eaeu_xml.application import DevelopmentCatalogHarness

        v130 = Path(__file__).resolve().parents[2] / "P.MM.01_OP_26" / "versions" / "1.3.0"
        with DevelopmentCatalogHarness(v130) as harness:
            engine = harness.application._engine(harness.process_code)
            # ShelfLifeDurationDetails absent while PackageDetails present -> min_occurs=2 is FALSE -> NOT_APPLICABLE
            msg01_vals = {
                "DrugRegistrationDetails": None,
                "DrugRegistrationDetails/DrugDetails": None,
                "DrugRegistrationDetails/DrugDetails/PackageFormDetails": None,
                "DrugRegistrationDetails/DrugDetails/PackageFormDetails/PackageDetails": None,
            }
            ev01 = {ev.rule_id: ev.status for ev in engine.validate_body("P.MM.01.MSG.001", msg01_vals, mode="TEST").rule_evaluations}
            self.assertEqual(ev01["P.MM.01.MSG.001.SOURCE_ROW.87.Afae84880ed4a"], RuleStatus.NOT_APPLICABLE)

            # MSG.020 DrugRegistrationFileName: RegistrationFileIndicator == '1' -> NOT_APPLICABLE; '0' + missing code -> EXTERNAL_CONTEXT
            ev20_ind1 = {
                ev.rule_id: ev.status
                for ev in engine.validate_body(
                    "P.MM.01.MSG.020",
                    {"RegistrationDossierDocDetails": None, "RegistrationDossierDocDetails/RegistrationFileIndicator": "1"},
                    mode="TEST",
                ).rule_evaluations
            }
            self.assertEqual(ev20_ind1["P.MM.01.MSG.020.SOURCE_ROW.9.A7722f638870d"], RuleStatus.NOT_APPLICABLE)

            ev20_ind0 = {
                ev.rule_id: ev.status
                for ev in engine.validate_body(
                    "P.MM.01.MSG.020",
                    {"RegistrationDossierDocDetails": None, "RegistrationDossierDocDetails/RegistrationFileIndicator": "0"},
                    mode="TEST",
                ).rule_evaluations
            }
            self.assertEqual(ev20_ind0["P.MM.01.MSG.020.SOURCE_ROW.9.A7722f638870d"], RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)

    def test_batch16_drug_substance_role_matrix(self):
        from pathlib import Path
        from eaeu_xml.application import DevelopmentCatalogHarness

        v130 = Path(__file__).resolve().parents[2] / "P.MM.01_OP_26" / "versions" / "1.3.0"
        base_prefix = "DrugRegistrationDetails/DrugDetails/PackageFormDetails/PackageDetails/DrugDosageDetails/DrugSubstanceDetails"
        parent_vals = {
            "DrugRegistrationDetails": None,
            "DrugRegistrationDetails/DrugDetails": None,
            "DrugRegistrationDetails/DrugDetails/PackageFormDetails": None,
            "DrugRegistrationDetails/DrugDetails/PackageFormDetails/PackageDetails": None,
            "DrugRegistrationDetails/DrugDetails/PackageFormDetails/PackageDetails/DrugDosageDetails": None,
            base_prefix: [None],
        }
        r48_req = "P.MM.01.MSG.001.SOURCE_ROW.48.Ab803e364499a"
        r49_req = "P.MM.01.MSG.001.SOURCE_ROW.49.Addb1a274afc8"
        r50_req = "P.MM.01.MSG.001.SOURCE_ROW.50.A399ab8f03296"

        with DevelopmentCatalogHarness(v130) as harness:
            engine = harness.application._engine(harness.process_code)

            def eval_complete(extra):
                vals = {**parent_vals, **extra}
                return {
                    ev.rule_id: ev.status
                    for ev in engine.validate_body(
                        "P.MM.01.MSG.001", vals, mode="TEST", complete_local_document=True
                    ).rule_evaluations
                }

            def eval_incomplete(extra):
                vals = {**parent_vals, **extra}
                return {
                    ev.rule_id: ev.status
                    for ev in engine.validate_body(
                        "P.MM.01.MSG.001", vals, mode="TEST", complete_local_document=False
                    ).rule_evaluations
                }

            # 1. Only code '01' + ActiveSubstanceDetails (complete XML) -> r48 PASS, r49/r50 NOT_APPLICABLE
            res_code_only = eval_complete({
                f"{base_prefix}/DrugSubstanceRoleCode": ["01"],
                f"{base_prefix}/ActiveSubstanceDetails": [None],
                f"{base_prefix}/ActiveSubstanceDetails/ActiveSubstanceName": ["Substance A"],
            })
            self.assertEqual(res_code_only[r48_req], RuleStatus.PASS)
            self.assertEqual(res_code_only[r49_req], RuleStatus.NOT_APPLICABLE)
            self.assertEqual(res_code_only[r50_req], RuleStatus.NOT_APPLICABLE)

            # 2. Only code '01' in incomplete model -> r48 PASS, r49/r50 EXTERNAL_CONTEXT (3-valued FALSE OR UNKNOWN)
            res_inc = eval_incomplete({
                f"{base_prefix}/DrugSubstanceRoleCode": ["01"],
                f"{base_prefix}/ActiveSubstanceDetails": [None],
                f"{base_prefix}/ActiveSubstanceDetails/ActiveSubstanceName": ["Substance A"],
            })
            self.assertEqual(res_inc[r48_req], RuleStatus.PASS)
            self.assertEqual(res_inc[r49_req], RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)
            self.assertEqual(res_inc[r50_req], RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)

            # 3. Only name 'реагент' + ReagentName (complete XML) -> r49 PASS, r48/r50 NOT_APPLICABLE
            res_name_only = eval_complete({
                f"{base_prefix}/DrugSubstanceRoleName": ["реагент"],
                f"{base_prefix}/ReagentName": ["Water"],
            })
            self.assertEqual(res_name_only[r49_req], RuleStatus.PASS)
            self.assertEqual(res_name_only[r48_req], RuleStatus.NOT_APPLICABLE)
            self.assertEqual(res_name_only[r50_req], RuleStatus.NOT_APPLICABLE)

            # 4. Both compatible ('02' + 'вспомогательное вещество') -> r50 PASS
            res_both = eval_complete({
                f"{base_prefix}/DrugSubstanceRoleCode": ["02"],
                f"{base_prefix}/DrugSubstanceRoleName": ["вспомогательное вещество"],
                f"{base_prefix}/AuxiliarySubstanceDetails": [None],
                f"{base_prefix}/AuxiliarySubstanceDetails/AuxiliarySubstanceName": ["Starch"],
            })
            self.assertEqual(res_both[r50_req], RuleStatus.PASS)
            self.assertEqual(res_both[r48_req], RuleStatus.NOT_APPLICABLE)
            self.assertEqual(res_both[r49_req], RuleStatus.NOT_APPLICABLE)

            # 5. Incompatible code ('01') and name ('реагент') -> both r48 and r49 trigger -> FAIL
            res_incompat = eval_complete({
                f"{base_prefix}/DrugSubstanceRoleCode": ["01"],
                f"{base_prefix}/DrugSubstanceRoleName": ["реагент"],
                f"{base_prefix}/ActiveSubstanceDetails": [None],
                f"{base_prefix}/ActiveSubstanceDetails/ActiveSubstanceName": ["Substance A"],
            })
            self.assertEqual(res_incompat[r48_req], RuleStatus.PASS)
            self.assertEqual(res_incompat[r49_req], RuleStatus.FAIL)
            self.assertEqual(res_incompat["P.MM.01.MSG.001.SOURCE_ROW.49.A908f81e96e97"], RuleStatus.FAIL)

            # 6. Both absent in complete XML -> all 3 NOT_APPLICABLE
            res_none = eval_complete({})
            self.assertEqual(res_none[r48_req], RuleStatus.NOT_APPLICABLE)
            self.assertEqual(res_none[r49_req], RuleStatus.NOT_APPLICABLE)
            self.assertEqual(res_none[r50_req], RuleStatus.NOT_APPLICABLE)

            # 7. Repeated groups with different roles ('01', '03', '02')
            nested_multi = {
                "DrugRegistrationDetails": {
                    "DrugDetails": {
                        "PackageFormDetails": {
                            "PackageDetails": {
                                "DrugDosageDetails": {
                                    "DrugSubstanceDetails": [
                                        {"DrugSubstanceRoleCode": "01", "ActiveSubstanceDetails": {"ActiveSubstanceName": "A"}},
                                        {"DrugSubstanceRoleCode": "03", "ReagentName": "EtOH"},
                                        {"DrugSubstanceRoleCode": "02", "AuxiliarySubstanceDetails": {"AuxiliarySubstanceName": "B"}},
                                    ]
                                }
                            }
                        }
                    }
                }
            }
            res_nested = {
                ev.rule_id: ev.status
                for ev in engine.validate_body(
                    "P.MM.01.MSG.001", nested_multi, mode="TEST", complete_local_document=True
                ).rule_evaluations
            }
            self.assertEqual(res_nested[r48_req], RuleStatus.PASS)
            self.assertEqual(res_nested[r49_req], RuleStatus.PASS)
            self.assertEqual(res_nested[r50_req], RuleStatus.PASS)

            # 8. Missing parent DrugSubstanceDetails: complete -> NOT_APPLICABLE, incomplete -> EXTERNAL_CONTEXT
            no_parent = {k: v for k, v in parent_vals.items() if k != base_prefix}
            res_no_parent_complete = {
                ev.rule_id: ev.status
                for ev in engine.validate_body(
                    "P.MM.01.MSG.001", no_parent, mode="TEST", complete_local_document=True
                ).rule_evaluations
            }
            self.assertEqual(res_no_parent_complete[r48_req], RuleStatus.NOT_APPLICABLE)
            res_no_parent_inc = {
                ev.rule_id: ev.status
                for ev in engine.validate_body(
                    "P.MM.01.MSG.001", no_parent, mode="TEST", complete_local_document=False
                ).rule_evaluations
            }
            self.assertEqual(res_no_parent_inc[r48_req], RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)

    def test_batch17_external_process_context_and_contextual_smoke(self):
        from pathlib import Path
        from eaeu_xml.application import DevelopmentCatalogHarness
        from eaeu_xml.process_packages.context import (
            ExternalProcessContext,
            HistoricalMessageRecord,
            InMemoryTestProcessHistoryProvider,
            InMemoryTestRegistryProvider,
            OperationContext,
            RegistryRecord,
            SoapHeaderContext,
        )

        v130 = Path(__file__).resolve().parents[2] / "P.MM.01_OP_26" / "versions" / "1.3.0"
        with DevelopmentCatalogHarness(v130) as harness:
            engine = harness.application._engine(harness.process_code)

            # 1. Standalone (no external_context) stays fail-closed
            standalone_33 = harness.smoke_message("P.MM.01.MSG.033")
            self.assertFalse(standalone_33.roundtrip_verified)
            self.assertEqual(standalone_33.blocker, "COMPONENT_VALIDATION_INCOMPLETE")

            # 2. MSG.009 rules 1-6
            for reason, code, desc, pass_rid in [
                ("NOT_FOUND", "1", None, "P.MM.01.MSG.009.SOURCE_ROW.1.DEFERRED"),
                ("VOLUME_EXCEEDED", "8", "превышение запрошенными сведениями допустимого объема", "P.MM.01.MSG.009.SOURCE_ROW.2.DEFERRED"),
                ("ACCESS_DENIED", "8", "отсутствует право получения запрошенных сведений", "P.MM.01.MSG.009.SOURCE_ROW.3.DEFERRED"),
            ]:
                vals = {"ProcessingResultV2Code": code}
                if desc:
                    vals["DescriptionText"] = desc
                ctx = ExternalProcessContext(operation=OperationContext(query_failure_reason=reason))
                res = {
                    ev.rule_id: ev.status
                    for ev in engine.validate_body("P.MM.01.MSG.009", vals, mode="TEST", external_context=ctx).rule_evaluations
                }
                self.assertEqual(res[pass_rid], RuleStatus.PASS)
                for other_rid in [
                    "P.MM.01.MSG.009.SOURCE_ROW.1.DEFERRED",
                    "P.MM.01.MSG.009.SOURCE_ROW.2.DEFERRED",
                    "P.MM.01.MSG.009.SOURCE_ROW.3.DEFERRED",
                ]:
                    if other_rid != pass_rid:
                        self.assertEqual(res[other_rid], RuleStatus.NOT_APPLICABLE)

            # 3. MSG.014 rules 3 and 5
            history_14 = InMemoryTestProcessHistoryProvider(
                messages=[
                    HistoricalMessageRecord(
                        message_code="P.MM.01.MSG.033",
                        procedure_code="P.MM.01.PRC.023",
                        sender_country_code="RU",
                        application_id="APP-14",
                        application_status_code="06",
                    ),
                    HistoricalMessageRecord(
                        message_code="P.MM.01.MSG.015",
                        application_id="APP-14",
                        registration_number_id="REG-14",
                    ),
                ]
            )
            ctx_14 = ExternalProcessContext(
                header=SoapHeaderContext(reply_to="int://RU/CP/MM"),
                history_provider=history_14,
            )
            res_14 = {
                ev.rule_id: ev.status
                for ev in engine.validate_body(
                    "P.MM.01.MSG.014",
                    {"ApplicationId": "APP-14", "RegistrationNumberId": "REG-14"},
                    mode="TEST",
                    external_context=ctx_14,
                ).rule_evaluations
            }
            self.assertEqual(res_14["P.MM.01.MSG.014.SOURCE_ROW.3.DEFERRED"], RuleStatus.PASS)
            self.assertEqual(res_14["P.MM.01.MSG.014.SOURCE_ROW.5.DEFERRED"], RuleStatus.PASS)

            # 4. MSG.033 rules 1-4, 6, 8 + context-aware roundtrip
            msg33_vals = harness.fill("P.MM.01.MSG.033")
            msg33_country = msg33_vals.get("DrugApprovalApplicationDetails/UnifiedCountryCode", "RU")
            msg33_reg_id = "010033"
            registry = InMemoryTestRegistryProvider(
                records=[
                    RegistryRecord(
                        registration_number_id=msg33_reg_id,
                        country_code=msg33_country,
                        is_active=True,
                        end_date_time="2026-01-01T00:00:00Z",
                    )
                ]
            )
            ctx_33 = ExternalProcessContext(
                header=SoapHeaderContext(reply_to=f"int://{msg33_country}/CP/MM"),
                operation=OperationContext(is_initial_application_submission=False),
                registry_provider=registry,
            )
            msg33_vals["DrugApprovalApplicationDetails/RegistrationNumberId"] = msg33_reg_id
            msg33_vals["DrugApprovalApplicationDetails/ApplicationId"] = "APP-33"
            msg33_vals["DrugApprovalApplicationDetails/ApplicationStatusDetails"] = None
            msg33_vals["DrugApprovalApplicationDetails/ApplicationStatusDetails/ApplicationStatusCode"] = "02"
            msg33_vals["DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode"] = ["01003"]
            res_33 = {
                ev.rule_id: ev.status
                for ev in engine.validate_body(
                    "P.MM.01.MSG.033", msg33_vals, mode="TEST", external_context=ctx_33
                ).rule_evaluations
            }
            self.assertEqual(res_33["P.MM.01.MSG.033.SOURCE_ROW.6.DEFERRED"], RuleStatus.PASS)
            self.assertEqual(res_33["P.MM.01.MSG.033.SOURCE_ROW.8.DEFERRED"], RuleStatus.PASS)

            # Context-aware roundtrip on MSG.009, MSG.014, MSG.036
            ctx_smoke = ExternalProcessContext(
                header=SoapHeaderContext(reply_to="int://RU/CP/MM"),
                operation=OperationContext(query_failure_reason="NOT_FOUND", is_initial_application_submission=False),
                registry_provider=InMemoryTestRegistryProvider(
                    records=[RegistryRecord(registration_number_id="TEST", application_id="TEST", country_code="RU", end_date_time="2026-01-01T00:00:00Z")]
                ),
                history_provider=InMemoryTestProcessHistoryProvider(
                    messages=[
                        HistoricalMessageRecord(
                            message_code="P.MM.01.MSG.033",
                            procedure_code="P.MM.01.PRC.023",
                            sender_country_code="RU",
                            application_id="TEST",
                            application_status_code="06",
                            drug_trade_names=("TEST",),
                        ),
                        HistoricalMessageRecord(
                            message_code="P.MM.01.MSG.015",
                            application_id="TEST",
                            registration_number_id="TEST",
                        ),
                        HistoricalMessageRecord(
                            message_code="P.MM.01.MSG.013",
                            sender_country_code="RU",
                            application_id="TEST",
                        ),
                    ]
                ),
            )
            for msg_code in ("P.MM.01.MSG.014", "P.MM.01.MSG.036"):
                s_ctx = harness.smoke_message(msg_code, external_context=ctx_smoke)
                self.assertTrue(s_ctx.roundtrip_verified, f"{msg_code} failed context-aware roundtrip: {s_ctx.blocker}")

            # Context-aware Body export -> import -> component_validation_complete for MSG.009 & MSG.033
            m9_vals = {**harness.fill("P.MM.01.MSG.009"), "ProcessingResultV2Code": "1"}
            m9_xml = harness.export_body("P.MM.01.MSG.009", m9_vals, external_context=ctx_smoke)
            m9_imp = harness.import_body("P.MM.01.MSG.009", m9_xml, external_context=ctx_smoke)
            self.assertTrue(m9_imp["component_validation_complete"])

            m33_xml = harness.export_body("P.MM.01.MSG.033", msg33_vals, external_context=ctx_33)
            m33_imp = harness.import_body("P.MM.01.MSG.033", m33_xml, external_context=ctx_33)
            self.assertTrue(m33_imp["component_validation_complete"])


if __name__ == "__main__":
    unittest.main()
