"""Independent integrity tests for OP26 (P.MM.01) normative source verification evidence."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VER_DIR = ROOT / "codex_reports" / "OP26_P_MM_01" / "NORMATIVE_SOURCE_VERIFICATION"

REQUIRED_ARTIFACTS = [
    "00_EXECUTIVE_SUMMARY.md",
    "01_MASTER_SOURCE_REGISTRY.csv",
    "02_SOURCE_REFERENCE_GRAPH.json",
    "03_SOURCE_FILE_INVENTORY.csv",
    "04_OFFICIAL_DOCUMENT_VERIFICATION.csv",
    "05_EDITION_HISTORY.md",
    "06_MESSAGE_TRACEABILITY.csv",
    "07_RULE_TRACEABILITY.csv",
    "08_XSD_VERIFICATION.csv",
    "09_XSD_DEPENDENCY_CLOSURE.json",
    "10_CLASSIFIER_VERIFICATION.csv",
    "11_NORMATIVE_CONFLICTS.md",
    "12_DOC_UUID_EVIDENCE.md",
    "13_EXTERNAL_INTERFACE_SOURCES.md",
    "14_MISSING_DOCUMENTS.csv",
    "15_REQUIRED_OFFICIAL_CLARIFICATIONS.md",
    "16_DOWNLOAD_ATTEMPTS.csv",
    "17_UPDATED_BLOCKER_MATRIX.csv",
    "18_NORMATIVE_ACCEPTANCE_CHECKLIST.md",
    "19_FINAL_VERIFICATION_REPORT.md",
]


def _read_csv(name: str) -> list[dict]:
    with (VER_DIR / name).open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_all_twenty_artifacts_exist_and_nonempty():
    for name in REQUIRED_ARTIFACTS:
        p = VER_DIR / name
        assert p.exists(), f"Missing artifact: {p}"
        assert p.stat().st_size > 0, f"Empty artifact: {p}"


def test_unique_identifiers_across_registries():
    checks = [
        ("01_MASTER_SOURCE_REGISTRY.csv", "source_id"),
        ("03_SOURCE_FILE_INVENTORY.csv", "file_id"),
        ("04_OFFICIAL_DOCUMENT_VERIFICATION.csv", "doc_id"),
        ("08_XSD_VERIFICATION.csv", "schema_id"),
        ("10_CLASSIFIER_VERIFICATION.csv", "classifier_code"),
        ("14_MISSING_DOCUMENTS.csv", "missing_id"),
        ("16_DOWNLOAD_ATTEMPTS.csv", "attempt_id"),
        ("17_UPDATED_BLOCKER_MATRIX.csv", "blocker_id"),
    ]
    for fname, col in checks:
        rows = _read_csv(fname)
        vals = [r[col] for r in rows]
        assert len(vals) == len(set(vals)), f"Duplicate {col} in {fname}"


def test_file_inventory_and_manifest_sha256():
    for row in _read_csv("03_SOURCE_FILE_INVENTORY.csv"):
        p = ROOT / row["relative_path"]
        assert p.exists(), f"Missing file in inventory: {p}"
        actual = hashlib.sha256(p.read_bytes()).hexdigest()
        assert actual == row["sha256"], f"SHA256 mismatch for {p}"

    manifest = json.loads((VER_DIR / "OFFICIAL_DOWNLOAD_MANIFEST.json").read_text(encoding="utf-8"))
    assert len(manifest) >= 29
    assert len(manifest) == len({e["local_path"] for e in manifest})
    for entry in manifest:
        p = ROOT / entry["local_path"]
        assert p.exists(), f"Missing manifest file: {p}"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == entry["sha256"]


def test_message_traceability_and_readiness_gates():
    msgs = _read_csv("06_MESSAGE_TRACEABILITY.csv")
    v11 = [m for m in msgs if m["edition"] == "1.1.0"]
    v13 = [m for m in msgs if m["edition"] == "1.3.0"]
    assert len(v11) == 28
    assert len(v13) == 41

    ms = json.loads((ROOT / "P.MM.01_OP_26/versions/1.3.0/migration_status.json").read_text(encoding="utf-8"))
    assert ms["state"] == "DRAFT_NOT_READY"
    assert ms["promotion_allowed"] is False
    assert ms["active_in_application"] is False

    d5 = ROOT / "eaeu_xml/15kr0005.doc"
    assert hashlib.sha256(d5.read_bytes()).hexdigest() == "bca94f5db76962bf46f6f5569d2d18872dc6e5355b01bd77d79edb985263043e"
