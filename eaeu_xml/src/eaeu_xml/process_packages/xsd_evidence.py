"""Fail-closed lookup for provenance-captured XSD evidence.

This module does not imply normative applicability and does not validate XML.
It only returns an artifact when caller-supplied edition identity exactly
matches the captured catalog and the artifact still matches its recorded hash.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class XsdEvidence:
    structure_id: str
    version: str
    namespace: str
    root_element: str
    path: Path
    sha256: str


class XsdEvidenceCatalog:
    """Read verified schema artifacts without inferring a version mapping."""

    def __init__(self, evidence_dir: Path):
        self.root = evidence_dir.expanduser().resolve()
        self.catalog_path = self.root / "xsd_catalog.json"

    def resolve(
        self,
        *,
        structure_id: str,
        version: str,
        namespace: str,
        root_element: str,
    ) -> XsdEvidence | None:
        """Return an exact artifact match; return None for unknown/mismatched data.

        Raises ValueError for malformed catalogs, unsafe paths, or hash drift.
        Multiple exact matches are treated as ambiguity and fail closed.
        """
        if not all(isinstance(value, str) and value for value in
                   (structure_id, version, namespace, root_element)):
            return None
        if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) is None:
            return None
        if not self.catalog_path.is_file() or self.catalog_path.is_symlink():
            return None
        try:
            rows = json.loads(self.catalog_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError("XSD evidence catalog is unreadable or invalid") from error
            if not isinstance(rows, list):
                raise ValueError("XSD evidence catalog root must be a list")

        # Process bindings are declarative catalog data.  An unbound artifact
        # may still be useful as generic evidence, but cannot satisfy a
        # process-structure lookup.

        # The evidence bundle records schema artifacts rather than OP bindings.
        # Infer only the well-defined RSEDS filename/namespace convention; no
        # schema version is ever rewritten to match the requested version.
        candidates = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            filename = row.get("file")
            actual_version = row.get("version")
            actual_namespace = row.get("targetNamespace")
            elements = row.get("elements")
            if not isinstance(filename, str) or not isinstance(actual_version, str):
                continue
            if row.get("sha256") is None or not re.fullmatch(r"[0-9a-f]{64}", str(row["sha256"])):
                continue
            if (actual_version != version or actual_namespace != namespace
                    or row.get("structure_id") != structure_id
                    or not isinstance(elements, list)
                    or not any(isinstance(element, dict) and element.get("name") == root_element
                               for element in elements)):
                continue
            candidates.append(row)

        if len(candidates) > 1:
            raise ValueError("Ambiguous exact XSD evidence match")
        if not candidates:
            return None
        row = candidates[0]
        relative = Path(row["file"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Unsafe XSD evidence path")
        artifact_unresolved = self.root / "schemas" / relative
        if artifact_unresolved.is_symlink():
            raise ValueError("XSD evidence path cannot be a symbolic link")
        artifact = artifact_unresolved.resolve()
        schemas_root = (self.root / "schemas").resolve()
        if artifact.parent != schemas_root or not artifact.is_file() or artifact.is_symlink():
            return None
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        if digest != row["sha256"]:
            raise ValueError(f"XSD evidence hash mismatch: {relative.name}")
        return XsdEvidence(
            structure_id=structure_id,
            version=version,
            namespace=namespace,
            root_element=root_element,
            path=artifact,
            sha256=digest,
        )
