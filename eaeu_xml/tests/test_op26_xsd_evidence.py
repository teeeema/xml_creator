"""RSEDS evidence lookup is exact-match only and never promotes a schema."""

import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from eaeu_xml.process_packages.xsd_evidence import XsdEvidenceCatalog
from eaeu_xml.process_packages.body import StructuredProcessBodyProvider
from eaeu_xml.process_packages.loader import ProcessPackageLoader


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "codex_reports/OP26_P_MM_01/V130_RSEDS_EVIDENCE_20261103"


class XsdEvidenceCatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = XsdEvidenceCatalog(EVIDENCE)

    def test_exact_rse_ds_v130_candidate_matches_captured_hash(self):
        result = self.catalog.resolve(
            structure_id="R.017", version="1.3.0",
            namespace="urn:EEC:R:DrugApplicationRegistrationDetails:v1.3.0",
            root_element="DrugApplicationRegistrationDetails",
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.path.name, "EEC_R_DrugApplicationRegistrationDetails_v1.3.0.xsd")
        self.assertEqual(len(result.sha256), 64)

    def test_resource_status_binding_is_declarative_and_exact(self):
        result = self.catalog.resolve(
            structure_id="R.007", version="1.0.11",
            namespace="urn:EEC:R:ResourceStatusDetails:v1.0.11",
            root_element="ResourceStatusDetails",
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.path.name, "EEC_R_ResourceStatusDetails_v1.0.11.xsd")
        self.assertIsNone(self.catalog.resolve(
            structure_id="R.006", version="1.0.11",
            namespace="urn:EEC:R:ResourceStatusDetails:v1.0.11",
            root_element="ResourceStatusDetails",
        ))

    def test_healthcare_v12_schema_never_matches_local_v13_identity(self):
        result = self.catalog.resolve(
            structure_id="R.HC.MM.01.001", version="1.3.0",
            namespace="urn:EEC:R:HC:MM:01:DrugRegistrationDetails:v1.3.0",
            root_element="DrugRegistrationDetails",
        )
        self.assertIsNone(result)

    def test_op26_v130_006_uses_registration_dossier_root_not_nested_payload_name(self):
        namespace = (
            "urn:EEC:R:HC:MM:01:"
            "DrugApprovalApplicationRegistrationDossierDetails:v1.3.0"
        )
        self.assertIsNone(self.catalog.resolve(
            structure_id="R.HC.MM.01.006", version="1.3.0",
            namespace=namespace,
            root_element="DrugApprovalApplicationDetails",
        ))
        self.assertIsNone(self.catalog.resolve(
            structure_id="R.HC.MM.01.006", version="1.3.0",
            namespace=namespace,
            root_element="DrugApprovalApplicationRegistrationDossierDetails",
        ))

    def test_op26_v130_006_serializer_emits_correct_root_and_keeps_nested_payload(self):
        package_path = ROOT / "P.MM.01_OP_26/versions/1.3.0"
        structure = ProcessPackageLoader.load_structures(package_path / "structures")[("R.HC.MM.01.006", "1.3.0")]
        xml = StructuredProcessBodyProvider(None)._serialize(structure, {})
        self.assertEqual(
            xml.tag,
            "{urn:EEC:R:HC:MM:01:DrugApprovalApplicationRegistrationDossierDetails:v1.3.0}"
            "DrugApprovalApplicationRegistrationDossierDetails",
        )
        self.assertTrue(any(
            field.path == "DrugApprovalApplicationDetails"
            and field.xml_name == "DrugApprovalApplicationDetails"
            for field in structure.fields
        ))
        old_root = ET.Element(
            "{urn:EEC:R:HC:MM:01:DrugApprovalApplicationDetails:v1.2.0}"
            "DrugApprovalApplicationDetails"
        )
        self.assertNotEqual(old_root.tag, xml.tag)
    def test_wrong_namespace_or_root_does_not_resolve(self):
        self.assertIsNone(self.catalog.resolve(
            structure_id="R.017", version="1.3.0",
            namespace="urn:wrong", root_element="DrugApplicationRegistrationDetails",
        ))
        self.assertIsNone(self.catalog.resolve(
            structure_id="R.017", version="1.3.0",
            namespace="urn:EEC:R:DrugApplicationRegistrationDetails:v1.3.0",
            root_element="WrongRoot",
        ))

    def test_modified_xsd_fails_hash_check(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(EVIDENCE / "schemas", root / "schemas")
            catalog = json.loads((EVIDENCE / "xsd_catalog.json").read_text())
            (root / "xsd_catalog.json").write_text(json.dumps(catalog))
            target = root / "schemas/EEC_R_DrugApplicationRegistrationDetails_v1.3.0.xsd"
            target.write_bytes(target.read_bytes() + b"\n<!-- changed -->\n")
            resolver = XsdEvidenceCatalog(root)
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                resolver.resolve(
                    structure_id="R.017", version="1.3.0",
                    namespace="urn:EEC:R:DrugApplicationRegistrationDetails:v1.3.0",
                    root_element="DrugApplicationRegistrationDetails",
                )


if __name__ == "__main__":
    unittest.main()
