"""Typed external process context models and test-only provider contracts for OP26."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Protocol, runtime_checkable


_INT_COUNTRY_RE = re.compile(r"^int://([A-Z]{2})(?:/|$)")


@dataclass(frozen=True)
class SoapHeaderContext:
    """SOAP / WS-Addressing header context passed to rule evaluation."""

    message_id: str | None = None
    relates_to: str | None = None
    reply_to: str | None = None
    to: str | None = None
    action: str | None = None
    sender_country_code: str | None = None

    def effective_sender_country(self) -> str | None:
        if self.sender_country_code:
            return self.sender_country_code.strip().upper()
        if self.reply_to:
            match = _INT_COUNTRY_RE.match(self.reply_to.strip())
            if match:
                return match.group(1)
        return None


@dataclass(frozen=True)
class OperationContext:
    """Transaction/operation outcome context outside the XML Body."""

    transaction_id: str | None = None
    query_failure_reason: str | None = None
    is_initial_application_submission: bool | None = None


@dataclass(frozen=True)
class RegistryRecord:
    """Minimal unified registry/database record snapshot for contextual predicates."""

    registration_number_id: str | None = None
    application_id: str | None = None
    country_code: str | None = None
    is_active: bool = True
    end_date_time: str | None = None


@dataclass(frozen=True)
class HistoricalMessageRecord:
    """Minimal historical message record for cross-message process predicates."""

    message_code: str
    procedure_code: str | None = None
    sender_country_code: str | None = None
    application_id: str | None = None
    registration_number_id: str | None = None
    application_status_code: str | None = None
    drug_trade_names: tuple[str, ...] = ()


@runtime_checkable
class UnifiedRegistryProvider(Protocol):
    """Interface for querying the unified drug registry / unified database."""

    def has_registration(self, registration_number_id: str, country_code: str | None = None) -> bool:
        ...

    def get_registration(self, registration_number_id: str) -> RegistryRecord | None:
        ...

    def has_application(self, application_id: str) -> bool:
        ...

    def has_record_with_end_datetime(self, record_id: str | None = None) -> bool:
        ...


@runtime_checkable
class ProcessHistoryProvider(Protocol):
    """Interface for querying prior messages in a process/transaction sequence."""

    def find_messages(
        self,
        message_code: str | None = None,
        *,
        application_id: str | None = None,
        registration_number_id: str | None = None,
        sender_country_code: str | None = None,
        procedure_code: str | None = None,
        application_status_code: str | None = None,
    ) -> tuple[HistoricalMessageRecord, ...]:
        ...

    def get_registration_numbers_for_application(self, application_id: str) -> tuple[str, ...]:
        ...


@dataclass
class InMemoryTestRegistryProvider:
    """Explicit test-only in-memory registry provider (not a real external integration)."""

    records: list[RegistryRecord] = field(default_factory=list)
    is_test_provider: bool = True

    def has_registration(self, registration_number_id: str, country_code: str | None = None) -> bool:
        for rec in self.records:
            if rec.registration_number_id == registration_number_id:
                if country_code is None or rec.country_code == country_code:
                    return True
        return False

    def get_registration(self, registration_number_id: str) -> RegistryRecord | None:
        for rec in self.records:
            if rec.registration_number_id == registration_number_id:
                return rec
        return None

    def has_application(self, application_id: str) -> bool:
        return any(rec.application_id == application_id for rec in self.records)

    def has_record_with_end_datetime(self, record_id: str | None = None) -> bool:
        for rec in self.records:
            if not rec.end_date_time:
                continue
            if record_id is None or rec.registration_number_id == record_id or rec.application_id == record_id:
                return True
        return False


@dataclass
class InMemoryTestProcessHistoryProvider:
    """Explicit test-only in-memory process history provider (not a real external integration)."""

    messages: list[HistoricalMessageRecord] = field(default_factory=list)
    is_test_provider: bool = True

    def find_messages(
        self,
        message_code: str | None = None,
        *,
        application_id: str | None = None,
        registration_number_id: str | None = None,
        sender_country_code: str | None = None,
        procedure_code: str | None = None,
        application_status_code: str | None = None,
    ) -> tuple[HistoricalMessageRecord, ...]:
        matched: list[HistoricalMessageRecord] = []
        for msg in self.messages:
            if message_code is not None and msg.message_code != message_code:
                continue
            if application_id is not None and msg.application_id != application_id:
                continue
            if registration_number_id is not None and msg.registration_number_id != registration_number_id:
                continue
            if sender_country_code is not None and msg.sender_country_code != sender_country_code:
                continue
            if procedure_code is not None and msg.procedure_code != procedure_code:
                continue
            if application_status_code is not None and msg.application_status_code != application_status_code:
                continue
            matched.append(msg)
        return tuple(matched)

    def get_registration_numbers_for_application(self, application_id: str) -> tuple[str, ...]:
        numbers = {
            msg.registration_number_id
            for msg in self.messages
            if msg.application_id == application_id and msg.registration_number_id
        }
        return tuple(sorted(numbers))


@dataclass(frozen=True)
class ExternalProcessContext:
    """Combined external runtime context for context-aware Body validation."""

    header: SoapHeaderContext | None = None
    operation: OperationContext | None = None
    registry_provider: UnifiedRegistryProvider | None = None
    history_provider: ProcessHistoryProvider | None = None
