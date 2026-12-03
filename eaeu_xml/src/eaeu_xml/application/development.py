"""Isolated development harness for draft process-package editions.

The harness deliberately stages a *copy* of one explicit package into a private
temporary root.  The staged package is not versioned from the production
registry's point of view, so the normal application facade can exercise TEST
mode without weakening the readiness gate or changing the production catalog.
Every artifact returned by this module is marked test-only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from typing import Any, Mapping
import xml.etree.ElementTree as ET

from eaeu_xml.application.facade import EaeuXmlApplication
from eaeu_xml.application.models import FieldView, FormDefinition, ValidationView
from eaeu_xml.core.enums import TransactionPattern


@dataclass(frozen=True)
class DevelopmentArtifact:
    """A generated development artifact, never an acceptance result."""

    xml: str
    process_code: str
    process_version: str | None
    transaction_code: str
    message_code: str
    test_only: bool = True
    official_xsd_validation_available: bool = False
    normative_verified: bool = False
    acceptance_verified: bool = False


@dataclass(frozen=True)
class MessageSmokeResult:
    process_version: str | None
    message_code: str
    configuration_available: bool
    form_renderable: bool
    model_editable: bool
    xml_generation_available: bool
    xml_import_available: bool
    roundtrip_verified: bool
    component_validation_available: bool
    official_xsd_validation_available: bool = False
    normative_verified: bool = False
    acceptance_verified: bool = False
    blocker: str | None = None


class DevelopmentCatalogHarness:
    """Run an unpromoted process-package edition in an isolated temp catalog."""

    def __init__(self, package_path: Path, *, work_root: Path | None = None) -> None:
        package_path = Path(package_path).expanduser().resolve()
        if not package_path.is_dir():
            raise ValueError(f"Development package does not exist: {package_path}")
        self.source_package = package_path
        self._temporary_root = None if work_root is not None else TemporaryDirectory(prefix="eaeu-xml-dev-")
        if work_root is None:
            self.root = Path(self._temporary_root.name)
        else:
            base = Path(work_root).expanduser().resolve()
            base.mkdir(parents=True, exist_ok=True)
            self.root = base / f"eaeu-xml-dev-{package_path.parent.name}-{package_path.name}"
        self.staged_package = self.root / package_path.name
        self._stage()
        # This opt-in is private to the copied, temporary catalog. The normal
        # application constructor and production registry remain fail-closed.
        self.application = EaeuXmlApplication(self.root, allow_unverified_catalog=True)
        processes = self.application.list_processes()
        if len(processes) != 1:
            self.close()
            raise ValueError("Development harness requires exactly one staged process package.")
        self.process = processes[0]

    def _stage(self) -> None:
        if self.staged_package.exists():
            raise ValueError(f"Development staging target already exists: {self.staged_package}")
        self.root.mkdir(parents=True, exist_ok=True)
        # A work root must be private to this harness; never stage beside an
        # unrelated application catalog where the copied package could appear.
        if any(self.root.iterdir()):
            raise ValueError(f"Development staging root must be empty: {self.root}")
        # A version directory is not a standalone production package. Stage it
        # as a package root, preserving the edition's own manifests and data.
        shutil.copytree(self.source_package, self.staged_package)
        # The readiness passport belongs to the production versioned catalog.
        # It is intentionally not copied into the private test catalog.
        (self.staged_package / "migration_status.json").unlink(missing_ok=True)

    def close(self) -> None:
        if self._temporary_root is not None:
            self._temporary_root.cleanup()
            self._temporary_root = None

    def __enter__(self) -> "DevelopmentCatalogHarness":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    @property
    def process_code(self) -> str:
        return self.process.process_code

    @property
    def process_version(self) -> str | None:
        return self.process.version

    def transactions(self):
        return self.application.list_transactions(self.process_code)

    def message_transactions(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for transaction in self.transactions():
            for message in (transaction.initiating_message, *transaction.response_messages):
                if message:
                    result.setdefault(message, transaction.transaction_code)
        return result

    def messages(self):
        return self.application.list_messages(self.process_code)

    def select(self, message_code: str) -> tuple[str, FormDefinition]:
        transaction_code = self.message_transactions()[message_code]
        return transaction_code, self.application.get_form(self.process_code, transaction_code, message_code)

    def form(self, message_code: str) -> FormDefinition:
        return self.select(message_code)[1]

    def fill(self, message_code: str, *, seed: int = 0) -> dict[str, object]:
        transaction_code, _ = self.select(message_code)
        return self.application.generate_test_data(self.process_code, transaction_code, message_code, seed=seed)

    @staticmethod
    def _walk(fields: tuple[FieldView, ...] | list[FieldView]):
        for field in fields:
            yield field
            yield from DevelopmentCatalogHarness._walk(field.children)

    def _field(self, message_code: str, path: str) -> FieldView:
        field = next((item for item in self._walk(self.form(message_code).fields) if item.path == path), None)
        if field is None:
            raise KeyError(path)
        return field

    def add_repeatable(self, message_code: str, values: Mapping[str, object], path: str,
                       item: object | None = None) -> dict[str, object]:
        """Append one explicit repeatable slot without guessing business values."""
        field = self._field(message_code, path)
        if not field.repeatable:
            raise ValueError(f"Field is not repeatable: {path}")
        result = dict(values)
        current = result.get(path)
        if current is None:
            result[path] = [item]
        elif isinstance(current, list):
            result[path] = [*current, item]
        else:
            result[path] = [current, item]
        return result

    def export_body(self, message_code: str, values: Mapping[str, object], *, external_context: object | None = None) -> str:
        transaction_code, _ = self.select(message_code)
        return self.application.export_body_xml(self.process_code, transaction_code, message_code, values, external_context=external_context)

    def import_body(self, message_code: str, xml: str | bytes, *, external_context: object | None = None) -> dict[str, Any]:
        transaction_code, _ = self.select(message_code)
        return self.application.import_body_xml(self.process_code, transaction_code, message_code, xml, external_context=external_context)

    def roundtrip_body(self, message_code: str, *, seed: int = 0) -> tuple[dict[str, object], dict[str, object], ValidationView | None]:
        values = self.fill(message_code, seed=seed)
        xml = self.export_body(message_code, values)
        imported = self.import_body(message_code, xml)
        return values, imported["values"], imported["validation"]

    def smoke_message(self, message_code: str, *, seed: int = 0, external_context: object | None = None) -> MessageSmokeResult:
        """Probe independent per-message capabilities without implying acceptance."""
        transaction_code = self.message_transactions().get(message_code)
        if transaction_code is None:
            return MessageSmokeResult(self.process_version, message_code, False, False, False,
                                     False, False, False, False, blocker="MESSAGE_NOT_IN_CATALOG")
        form_renderable = model_editable = xml_generation = xml_import = roundtrip = component = False
        blocker = None
        try:
            form = self.application.get_form(self.process_code, transaction_code, message_code)
            form_renderable = True
            values = self.application.generate_test_data(
                self.process_code, transaction_code, message_code, seed=seed,
            )
            model_editable = isinstance(values, dict)
            validation = self.application.validate(
                self.process_code, transaction_code, message_code, values,
                external_context=external_context,
            )
            component = True  # validation executed; result validity is a separate outcome
            if not validation.is_valid:
                blocker = "BODY_VALIDATION_FAILED"
                return MessageSmokeResult(
                    self.process_version, message_code, True, form_renderable,
                    model_editable, False, False, False, component,
                    blocker=blocker,
                )
            xml = self.application.export_body_xml(
                self.process_code, transaction_code, message_code, values,
                external_context=external_context,
            )
            xml_generation = True
            imported = self.application.import_body_xml(
                self.process_code, transaction_code, message_code, xml,
                external_context=external_context,
            )
            xml_import = True
            if not imported["validation"].is_valid:
                blocker = "IMPORTED_BODY_VALIDATION_FAILED"
                return MessageSmokeResult(
                    self.process_version, message_code, True, form_renderable,
                    model_editable, xml_generation, xml_import, False, component,
                    blocker=blocker,
                )
            if not imported.get("component_validation_complete", False):
                blocker = "COMPONENT_VALIDATION_INCOMPLETE"
                return MessageSmokeResult(
                    self.process_version, message_code, True, form_renderable,
                    model_editable, xml_generation, xml_import, False, component,
                    blocker=blocker,
                )
            xml_again = self.application.export_body_xml(
                self.process_code, transaction_code, message_code, imported["values"],
                external_context=external_context,
            )
            roundtrip = self.semantic_xml_equal(message_code, xml, xml_again)
        except Exception as error:
            blocker = getattr(error, "code", type(error).__name__)
        return MessageSmokeResult(
            self.process_version, message_code, True, form_renderable, model_editable,
            xml_generation, xml_import, roundtrip, component,
            blocker=blocker,
        )

    def semantic_xml_equal(self, message_code: str, first: str, second: str) -> bool:
        """Compare XML infosets, ignoring namespace prefix choices and boolean lexical aliases."""
        structure = self.application._engine(self.process_code).get_structure(
            message_code, mode="TEST",
        )
        qnames = {
            f"{{{structure.imported_namespaces.get(field.namespace_prefix, structure.namespace)}}}{field.xml_name}":
                field.datatype
            for field in structure.fields
            if field.xml_name and field.kind != "ATTRIBUTE"
        }

        def normalized(element):
            text = element.text or ""
            datatype = (qnames.get(element.tag) or "").lower()
            if "indicator" in datatype and text in {"0", "1", "true", "false"}:
                text = "true" if text in {"1", "true"} else "false"
            return (
                element.tag,
                tuple(sorted(element.attrib.items())),
                text,
                tuple(normalized(child) for child in element),
            )

        try:
            return normalized(ET.fromstring(first)) == normalized(ET.fromstring(second))
        except ET.ParseError:
            return False

    def generate_document(self, message_code: str, *, seed: int = 0) -> DevelopmentArtifact:
        transaction_code, _ = self.select(message_code)
        transaction = next(item for item in self.transactions() if item.transaction_code == transaction_code)
        if not transaction.pattern or transaction.pattern not in TransactionPattern.__members__:
            raise ValueError(f"Transaction {transaction_code} has no verified runtime pattern.")
        if message_code == transaction.initiating_message:
            result = self.application.generate_test_xml(
                self.process_code, transaction_code, message_code, self.fill(message_code, seed=seed), seed=seed,
            )
        else:
            session = self.application.start_transaction(self.process_code, transaction_code, seed=seed)
            initial = transaction.initiating_message
            first = session.generate_initial_message(self.fill(initial, seed=seed))
            if not first.success:
                raise RuntimeError(f"Initial message failed for {transaction_code}: {first.status}")
            result = session.generate_response(message_code, self.fill(message_code, seed=seed + 1))
        if not result.success or not result.xml:
            raise RuntimeError(f"Message generation failed for {message_code}: {result.status}")
        return DevelopmentArtifact(
            result.xml, self.process_code, self.process_version, transaction_code, message_code,
        )
