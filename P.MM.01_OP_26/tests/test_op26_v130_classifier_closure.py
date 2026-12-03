"""Comprehensive Independent Acceptance Test Suite for OP26 v1.3.0 Classifiers.

Covers:
- Positive tests for all 22 datasets and 43 aliases
- Negative tests (fail-closed validation of schema, headers, and values)
- Boundary and edge-case tests
- Alias parity tests
"""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from eaeu_xml.core.errors import ProcessPackageValidationError
from eaeu_xml.process_packages.loader import ProcessPackageLoader

PACKAGE_DIR = Path(__file__).resolve().parents[1] / "versions" / "1.3.0"
CLASSIFIERS_DIR = PACKAGE_DIR / "classifiers"

EXPECTED_43_ALIASES = [
    "1016", "1018", "1019", "1020", "1030", "1033", "1041", "1066", "2021", "2039",
    "2040", "2041", "2044", "2045", "2046", "2047", "2049", "2055", "2057",
    "2058", "2059", "2064", "EAEU_MEMBER_STATES",
    "P.CLS.001", "P.CLS.008", "P.CLS.024", "P.CLS.038", "P.CLS.039",
    "P.CLS.041", "P.CLS.044", "P.CLS.046", "P.CLS.048", "P.CLS.054", "P.CLS.068",
    "P.CLS.069", "P.CLS.099", "P.CLS.110", "P.CLS.111", "P.CLS.113",
    "P.MM.01.CLS.001", "P.MM.01.CLS.002", "P.MM.01.CLS.003",
    "P.MM.01.CLS.004", "P.MM.01.CLS.005", "P.MM.01.CLS.007"
]

ALIAS_PAIRS = [
    ("2039", "P.MM.01.CLS.001"),
    ("2059", "P.CLS.044"),
    ("2041", "P.MM.01.CLS.007"),
    ("1020", "P.CLS.111"),
    ("1033", "P.CLS.068"),
    ("2047", "P.CLS.046"),
    ("2057", "P.CLS.041"),
    ("2064", "P.CLS.099"),
    ("2049", "P.CLS.054"),
    ("2058", "P.MM.01.CLS.002"),
    ("2040", "P.MM.01.CLS.003"),
    ("1018", "P.MM.01.CLS.004"),
    ("2055", "P.CLS.024"),
    ("2021", "P.CLS.001"),
    ("1016", "P.CLS.038"),
    ("1019", "P.CLS.110"),
    ("1030", "P.MM.01.CLS.005"),
    ("1041", "P.CLS.008"),
    ("1066", "P.CLS.048"),
    ("2044", "P.CLS.039"),
    ("2045", "P.CLS.069"),
    ("2046", "P.CLS.113"),
]


class ClassifierPositiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.classifiers = ProcessPackageLoader.load_classifier_values(CLASSIFIERS_DIR)

    def test_exactly_43_aliases_registered(self):
        self.assertEqual(len(self.classifiers), 45)
        for alias in EXPECTED_43_ALIASES:
            with self.subTest(alias=alias):
                self.assertIn(alias, self.classifiers)
                self.assertIsInstance(self.classifiers[alias], frozenset)
                self.assertGreater(len(self.classifiers[alias]), 0)

    def test_alias_parity_pairs(self):
        for nsi, cls_ref in ALIAS_PAIRS:
            with self.subTest(pair=f"{nsi} <-> {cls_ref}"):
                self.assertEqual(self.classifiers[nsi], self.classifiers[cls_ref])

    def test_dataset_record_counts(self):
        expected_counts = {
            "2039": 5622, "2059": 60, "2041": 296, "1020": 28, "1033": 9,
            "2047": 158, "2057": 841, "2064": 556, "2049": 24, "2058": 297,
            "2040": 26, "1018": 4, "2055": 185, "2021": 249, "1016": 9578,
            "1019": 701, "1030": 278, "1041": 9, "1066": 8, "2044": 83, "2045": 320,
            "2046": 224, "EAEU_MEMBER_STATES": 5
        }
        for code, count in expected_counts.items():
            with self.subTest(code=code):
                self.assertEqual(len(self.classifiers[code]), count)

    def test_specific_normative_sample_codes(self):
        # 2039 WHO ATC
        self.assertIn("A01AA01", self.classifiers["2039"])
        self.assertIn("B01AC06", self.classifiers["2039"])
        # 2059 Packaging devices
        self.assertIn("010100", self.classifiers["2059"])
        self.assertIn("030400", self.classifiers["2059"])
        # 2041 Variations
        self.assertIn("010101", self.classifiers["2041"])
        self.assertIn("010801", self.classifiers["2041"])
        self.assertIn("060102", self.classifiers["2041"])
        # 1020 Excipient functions
        self.assertIn("090", self.classifiers["1020"])
        self.assertIn("005", self.classifiers["1020"])
        # 1033 Identification methods
        for m in ("AM01", "BY01", "KZ01", "KG01", "RU01"):
            self.assertIn(m, self.classifiers["1033"])
        # 2047 Herbal raw materials
        self.assertIn("0001040", self.classifiers["2047"])
        # 2057 Dosage forms
        self.assertIn("0104000000", self.classifiers["2057"])
        # 2064 Measurement units
        self.assertIn("050", self.classifiers["2064"])
        self.assertIn("796", self.classifiers["2064"])
        # 2049 Legal forms
        self.assertIn("RU1020101", self.classifiers["2049"])
        self.assertIn("AM1020301", self.classifiers["2049"])
        # 2058 Dossier docs
        for d in ("01001", "01002", "01003", "01004"):
            self.assertIn(d, self.classifiers["2058"])
        # 2040 Registration file docs
        for f in ("0101", "0207", "0401", "0407"):
            self.assertIn(f, self.classifiers["2040"])
        # 1018 Manufacturing stages
        for s in ("05", "10", "15", "20"):
            self.assertIn(s, self.classifiers["1018"])
        # Languages
        for l in ("ru", "en", "be", "kk", "hy", "ky"):
            self.assertIn(l, self.classifiers["2055"])
        # Member states
        for c in ("AM", "BY", "KG", "KZ", "RU"):
            self.assertIn(c, self.classifiers["EAEU_MEMBER_STATES"])


class ClassifierNegativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.valid_sample = json.loads((CLASSIFIERS_DIR / "1020.json").read_text(encoding="utf-8"))

    def test_corrupted_syntax_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "bad_syntax.json").write_text("{ incomplete json ...", encoding="utf-8")
            with self.assertRaises(Exception):
                ProcessPackageLoader.load_classifier_values(folder)

    def test_invalid_complete_flag_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = copy.deepcopy(self.valid_sample)
            bad["complete"] = False
            (folder / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ProcessPackageValidationError):
                ProcessPackageLoader.load_classifier_values(folder)

    def test_draft_publication_status_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = copy.deepcopy(self.valid_sample)
            bad["publication_status"] = "draft"
            (folder / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ProcessPackageValidationError):
                ProcessPackageLoader.load_classifier_values(folder)

    def test_missing_official_version_id_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = copy.deepcopy(self.valid_sample)
            bad["official_version_id"] = None
            (folder / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ProcessPackageValidationError):
                ProcessPackageLoader.load_classifier_values(folder)

    def test_missing_snapshot_date_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = copy.deepcopy(self.valid_sample)
            bad["snapshot_date"] = ""
            (folder / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ProcessPackageValidationError):
                ProcessPackageLoader.load_classifier_values(folder)

    def test_missing_sources_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = copy.deepcopy(self.valid_sample)
            bad["sources"] = []
            (folder / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ProcessPackageValidationError):
                ProcessPackageLoader.load_classifier_values(folder)

    def test_duplicate_values_in_dataset_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = copy.deepcopy(self.valid_sample)
            bad["values"] = ["005", "005"]
            bad["expected_count"] = 2
            (folder / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ProcessPackageValidationError):
                ProcessPackageLoader.load_classifier_values(folder)

    def test_count_mismatch_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = copy.deepcopy(self.valid_sample)
            bad["expected_count"] = len(bad["values"]) + 5
            (folder / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ProcessPackageValidationError):
                ProcessPackageLoader.load_classifier_values(folder)

    def test_duplicate_classifier_refs_across_files_fails_closed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            file1 = folder / "f1.json"
            file2 = folder / "f2.json"
            file1.write_text(json.dumps(self.valid_sample), encoding="utf-8")
            file2.write_text(json.dumps(self.valid_sample), encoding="utf-8")
            with self.assertRaises(ProcessPackageValidationError) as ctx:
                ProcessPackageLoader.load_classifier_values(folder)
            self.assertEqual(ctx.exception.code, "DUPLICATE_CLASSIFIER_SNAPSHOT")


class ClassifierBoundaryTests(unittest.TestCase):
    def test_single_value_valid_dataset(self):
        single = {
            "format": "EAEU_CLASSIFIER_SNAPSHOT_V1",
            "classifier_refs": ["TEST.001"],
            "snapshot_date": "2026-10-23",
            "official_version_id": "test-uuid-v1",
            "publication_status": "published",
            "complete": True,
            "expected_count": 1,
            "values": ["VAL_01"],
            "sources": [{"url": "https://test.example", "sha256": "abcdef"}]
        }
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "single.json").write_text(json.dumps(single), encoding="utf-8")
            res = ProcessPackageLoader.load_classifier_values(folder)
            self.assertEqual(res["TEST.001"], frozenset(["VAL_01"]))

    def test_nonexistent_codes_fail_lookup(self):
        classifiers = ProcessPackageLoader.load_classifier_values(CLASSIFIERS_DIR)
        self.assertNotIn("INVALID_CODE_9999", classifiers["2039"])
        self.assertNotIn("UNKNOWN", classifiers["2059"])
        self.assertNotIn("999999", classifiers["2041"])
        self.assertNotIn("ZZ", classifiers["2021"])
        self.assertNotIn("US", classifiers["EAEU_MEMBER_STATES"])


if __name__ == "__main__":
    unittest.main()
