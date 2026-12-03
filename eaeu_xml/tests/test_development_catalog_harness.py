from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from eaeu_xml.application import DevelopmentCatalogHarness, EaeuXmlApplication
from eaeu_xml.core.errors import ProcessPackageError


PROJECT_ROOT = Path(__file__).resolve().parents[2]
V110 = PROJECT_ROOT / "P.MM.01_OP_26"
V130 = V110 / "versions" / "1.3.0"


class DevelopmentCatalogHarnessTests(unittest.TestCase):
    def test_explicit_v130_harness_is_isolated_and_test_marked(self):
        with TemporaryDirectory() as temporary:
            source_passport = (V130 / "migration_status.json").read_bytes()
            with DevelopmentCatalogHarness(V130, work_root=Path(temporary)) as harness:
                self.assertEqual(harness.process_version, "1.3.0")
                self.assertEqual(len(harness.message_transactions()), 41)
                self.assertFalse((harness.staged_package / "migration_status.json").exists())
                self.assertTrue((V130 / "migration_status.json").exists())
                self.assertEqual((V130 / "migration_status.json").read_bytes(), source_passport)
                self.assertTrue(harness.form("P.MM.01.MSG.001").fields)
                smoke = harness.smoke_message("P.MM.01.MSG.001")
                self.assertTrue(smoke.form_renderable)
                self.assertTrue(smoke.xml_generation_available)
                self.assertEqual(smoke.blocker, "COMPONENT_VALIDATION_INCOMPLETE")
                self.assertFalse(smoke.roundtrip_verified)
                self.assertFalse(smoke.official_xsd_validation_available)
                self.assertFalse(smoke.normative_verified)
                self.assertFalse(smoke.acceptance_verified)

    def test_default_application_still_excludes_unready_v130(self):
        app = EaeuXmlApplication(PROJECT_ROOT)
        editions = app.describe_process_editions("P.MM.01")
        v130 = next(item for item in editions if item["version"] == "1.3.0")
        self.assertFalse(v130["available"])
        self.assertEqual(next(item for item in editions if item["default"])["version"], "1.1.0")

    def test_body_import_rejects_unknown_qnames_and_bad_xml(self):
        with DevelopmentCatalogHarness(V110) as harness:
            values = harness.fill("P.MM.01.MSG.001")
            xml = harness.export_body("P.MM.01.MSG.001", values)
            imported = harness.import_body("P.MM.01.MSG.001", xml)
            self.assertEqual(
                harness.export_body("P.MM.01.MSG.001", imported["values"]),
                xml,
            )
            with self.assertRaises(ProcessPackageError) as unknown:
                harness.import_body("P.MM.01.MSG.001", "<BogusRoot/>")
            self.assertEqual(unknown.exception.code, "ROOT_QNAME_MISMATCH")
            with self.assertRaises(ProcessPackageError) as malformed:
                harness.import_body("P.MM.01.MSG.001", "<broken")
            self.assertEqual(malformed.exception.code, "XML_PARSE_ERROR")

    def test_semantic_xml_comparison_ignores_prefixes_and_boolean_lexical_aliases(self):
        with DevelopmentCatalogHarness(V110) as harness:
            message = "P.MM.01.MSG.001"
            first = '<Root xmlns="urn:test" xmlns:a="urn:attr"><a:Flag>true</a:Flag></Root>'
            second = '<t:Root xmlns:t="urn:test" xmlns:x="urn:attr"><x:Flag>true</x:Flag></t:Root>'
            self.assertTrue(harness.semantic_xml_equal(message, first, second))
            self.assertFalse(harness.semantic_xml_equal(message, first, '<Root xmlns="urn:test"/>'))

    def test_v130_classifier_intersection_generation_stays_inside_loaded_snapshots(self):
        with DevelopmentCatalogHarness(V130) as harness:
            message = "P.MM.01.MSG.007"
            values = harness.fill(message)
            country = values["UnifiedCountryCode"]
            package = harness.application._engine(harness.process_code).package
            self.assertIn(country, package.classifier_values["2021"])
            self.assertIn(country, package.classifier_values["EAEU_MEMBER_STATES"])
            self.assertTrue(harness.application.validate(
                harness.process_code, harness.message_transactions()[message], message, values,
            ).is_valid)

    def test_smoke_does_not_count_unresolved_rules_as_validated_roundtrip(self):
        with DevelopmentCatalogHarness(V130) as harness:
            smoke = harness.smoke_message("P.MM.01.MSG.009")
            self.assertTrue(smoke.xml_generation_available)
            self.assertTrue(smoke.xml_import_available)
            self.assertFalse(smoke.roundtrip_verified)
            self.assertEqual(smoke.blocker, "COMPONENT_VALIDATION_INCOMPLETE")

    def test_v130_required_samples_satisfy_declared_length_and_atc_pattern_facets(self):
        with DevelopmentCatalogHarness(V130) as harness:
            for message in ("P.MM.01.MSG.001", "P.MM.01.MSG.002"):
                values = harness.fill(message)
                section_path = ("DrugRegistrationDetails/DrugCountryRegistrationDetails/"
                                "DrugRegistrationCertificateDetails/DrugApplicationChangedDetails/"
                                "DossierSectionCode")
                self.assertLessEqual(len(values[section_path]), harness._field(message, section_path).max_length)
            message = "P.MM.01.MSG.002"
            atc_path = "DrugRegistrationDetails/DrugDetails/ATCCode"
            atc = harness.fill(message)[atc_path]
            self.assertRegex(atc, r"\A[ABCDGHJLMNPRSV]\d{2}[A-Z]{2}\d{2}\Z")
            self.assertTrue(harness.application.validate(
                harness.process_code, harness.message_transactions()[message], message,
                harness.fill(message),
            ).is_valid)

    def test_v130_enum_classifier_intersection_is_stable_after_literal_rules(self):
        with DevelopmentCatalogHarness(V130) as harness:
            message = "P.MM.01.MSG.024"
            path = "RegistrationDossierDocDetails/DrugRegistrationFileCode"
            values = harness.fill(message)
            field = harness._field(message, path)
            engine = harness.application._engine(harness.process_code)
            enum_rule = next(
                rule for rule in engine.rules[message].structured_rules
                if rule.get("kind") == "field_constraint"
                and rule.get("operation") == "ENUM"
                and rule.get("target") == path
            )
            self.assertIn(values[path], enum_rule["allowed_values"])
            self.assertIn(values[path], field.allowed_values)
            self.assertIn(values[path], engine.package.classifier_values["2040"])
            self.assertTrue(harness.application.validate(
                harness.process_code, harness.message_transactions()[message], message, values,
            ).is_valid)
            self.assertIsNone(harness.smoke_message(message).blocker)
            self.assertTrue(harness.smoke_message(message).roundtrip_verified)


if __name__ == "__main__":
    unittest.main()
