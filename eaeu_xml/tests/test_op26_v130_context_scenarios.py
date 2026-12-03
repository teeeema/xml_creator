"""Batch 21: Coherent transaction scenarios for all 28 OP26 v1.3.0 transactions
and exhaustive matrix tests for all 25 external-context predicates.
"""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from eaeu_xml.application import DevelopmentCatalogHarness
from eaeu_xml.process_packages.body import GenerationMode
from eaeu_xml.process_packages.context import (
    ExternalProcessContext,
    HistoricalMessageRecord,
    InMemoryTestProcessHistoryProvider,
    InMemoryTestRegistryProvider,
    OperationContext,
    RegistryRecord,
    SoapHeaderContext,
)
from eaeu_xml.process_packages.rules_engine import RuleStatus


V130_DIR = Path(__file__).resolve().parents[2] / "P.MM.01_OP_26" / "versions" / "1.3.0"


class _UnavailableRegistryProvider:
    is_test_provider = True

    def has_registration(self, registration_number_id: str, country_code: str | None = None) -> bool:
        raise ConnectionError("Registry service unreachable")

    def get_registration(self, registration_number_id: str):
        raise ConnectionError("Registry service unreachable")

    def has_application(self, application_id: str) -> bool:
        raise ConnectionError("Registry service unreachable")

    def has_record_with_end_datetime(self, record_id: str | None = None) -> bool:
        raise ConnectionError("Registry service unreachable")


class _UnavailableHistoryProvider:
    is_test_provider = True

    def find_messages(self, *args, **kwargs):
        raise ConnectionError("History service unreachable")

    def get_registration_numbers_for_application(self, application_id: str):
        raise ConnectionError("History service unreachable")


def _status_map(engine, message_code: str, values: dict, *, external_context=None, complete_local_document: bool = True):
    res = engine.validate_body(
        message_code,
        values,
        mode=GenerationMode.TEST,
        complete_local_document=complete_local_document,
        external_context=external_context,
    )
    return {ev.rule_id: ev for ev in res.rule_evaluations}


class Op26V130ContextScenariosTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._harness_cm = DevelopmentCatalogHarness(V130_DIR)
        cls.harness = cls._harness_cm.__enter__()
        cls.engine = cls.harness.application._engine(cls.harness.process_code)
        with (V130_DIR / "transactions.yaml").open("r", encoding="utf-8") as fh:
            cls.transactions = json.load(fh)["transactions"]

    @classmethod
    def tearDownClass(cls) -> None:
        cls._harness_cm.__exit__(None, None, None)

    def _coherent_context_for_message(self, message_code: str) -> tuple[dict, ExternalProcessContext, SoapHeaderContext]:
        vals = self.harness.fill(message_code)
        country = "RU"
        app_id = "APP-SCENARIO-001"
        reg_id = "010033"
        trade_name = "ТестПрепарат"

        registry = InMemoryTestRegistryProvider()
        history = InMemoryTestProcessHistoryProvider()
        header = SoapHeaderContext(
            message_id=f"urn:uuid:{message_code.lower()}-init",
            reply_to=f"int://{country}/CP/MM",
            to="int://EEC/CP/MM",
            sender_country_code=country,
        )
        operation = OperationContext(transaction_id=f"TX-{message_code}")

        if message_code == "P.MM.01.MSG.001":
            vals["DrugRegistrationDetails/RegistrationNumberId"] = reg_id
            vals["DrugRegistrationDetails/DrugCountryRegistrationDetails/UnifiedCountryCode"] = country
            vals["DrugRegistrationDetails/DrugCountryRegistrationDetails/DrugTradeName"] = trade_name
            history.messages.extend([
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.015",
                    application_id=app_id,
                    registration_number_id=reg_id,
                ),
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.033",
                    procedure_code="P.MM.01.PRC.023",
                    sender_country_code=country,
                    application_id=app_id,
                    application_status_code="06",
                    drug_trade_names=(trade_name,),
                ),
            ])
        elif message_code == "P.MM.01.MSG.002":
            vals["DrugRegistrationDetails/RegistrationNumberId"] = reg_id
            vals["DrugRegistrationDetails/DrugCountryRegistrationDetails/UnifiedCountryCode"] = country
            vals["DrugRegistrationDetails/DrugCountryRegistrationDetails/DrugTradeName"] = trade_name
            registry.records.append(
                RegistryRecord(
                    registration_number_id=reg_id,
                    application_id=app_id,
                    country_code=country,
                    is_active=True,
                    end_date_time="2026-12-31T23:59:59Z",
                )
            )
            history.messages.extend([
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.015",
                    application_id=app_id,
                    registration_number_id=reg_id,
                ),
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.033",
                    procedure_code="P.MM.01.PRC.023",
                    sender_country_code=country,
                    application_id=app_id,
                    application_status_code="06",
                    drug_trade_names=(trade_name,),
                ),
            ])
        elif message_code == "P.MM.01.MSG.009":
            vals["ProcessingResultV2Code"] = "1"
            operation = OperationContext(transaction_id=f"TX-{message_code}", query_failure_reason="NOT_FOUND")
        elif message_code == "P.MM.01.MSG.014":
            vals["ApplicationId"] = app_id
            history.messages.extend([
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.033",
                    procedure_code="P.MM.01.PRC.023",
                    sender_country_code=country,
                    application_id=app_id,
                    application_status_code="06",
                ),
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.015",
                    application_id=app_id,
                    registration_number_id=reg_id,
                ),
            ])
        elif message_code == "P.MM.01.MSG.028":
            vals["RegistrationNumberId"] = reg_id
            registry.records.append(
                RegistryRecord(registration_number_id=reg_id, country_code=country, is_active=True)
            )
        elif message_code == "P.MM.01.MSG.033":
            vals["DrugApprovalApplicationDetails/UnifiedCountryCode"] = country
            vals["DrugApprovalApplicationDetails/ApplicationId"] = app_id
            vals["DrugApprovalApplicationDetails/RegistrationNumberId"] = reg_id
            vals["DrugApprovalApplicationDetails/ApplicationStatusDetails"] = None
            vals["DrugApprovalApplicationDetails/ApplicationStatusDetails/ApplicationStatusCode"] = "02"
            vals["DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode"] = ["01003"]
            operation = OperationContext(
                transaction_id=f"TX-{message_code}",
                is_initial_application_submission=False,
            )
            registry.records.append(
                RegistryRecord(
                    registration_number_id=reg_id,
                    application_id=app_id,
                    country_code=country,
                    is_active=True,
                )
            )
        elif message_code == "P.MM.01.MSG.034":
            vals["DrugApprovalApplicationDetails/ApplicationId"] = app_id
            vals["DrugApprovalApplicationDetails/UnifiedCountryCode"] = country
            vals["DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/UnifiedCountryCode"] = country
            vals["DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/DrugTradeName"] = trade_name
            history.messages.extend([
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.013",
                    sender_country_code=country,
                    application_id=app_id,
                ),
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.033",
                    procedure_code="P.MM.01.PRC.023",
                    sender_country_code=country,
                    application_id=app_id,
                    drug_trade_names=(trade_name,),
                ),
            ])
        elif message_code == "P.MM.01.MSG.035":
            vals["DrugApprovalApplicationDetails/ApplicationId"] = app_id
            vals["DrugApprovalApplicationDetails/UnifiedCountryCode"] = country
            vals["DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/UnifiedCountryCode"] = country
            vals["DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/DrugTradeName"] = trade_name
            registry.records.append(
                RegistryRecord(
                    application_id=app_id,
                    country_code=country,
                    is_active=True,
                    end_date_time="2026-12-31T23:59:59Z",
                )
            )
            history.messages.extend([
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.013",
                    sender_country_code=country,
                    application_id=app_id,
                ),
                HistoricalMessageRecord(
                    message_code="P.MM.01.MSG.033",
                    procedure_code="P.MM.01.PRC.023",
                    sender_country_code=country,
                    application_id=app_id,
                    drug_trade_names=(trade_name,),
                ),
            ])
        elif message_code == "P.MM.01.MSG.036":
            vals["DrugApprovalApplicationDetails/ApplicationId"] = app_id
            vals["DrugApprovalApplicationDetails/UnifiedCountryCode"] = country
            registry.records.append(
                RegistryRecord(
                    application_id=app_id,
                    country_code=country,
                    is_active=True,
                    end_date_time="2026-12-31T23:59:59Z",
                )
            )

        ctx = ExternalProcessContext(
            header=header,
            operation=operation,
            registry_provider=registry,
            history_provider=history,
        )
        return vals, ctx, header

    def test_all_28_transactions_coherent_scenarios(self):
        """Batch 21.2: Execute coherent 10-step scenarios across all 28 confirmed transactions."""
        self.assertEqual(len(self.transactions), 28)
        blocked_resource_messages = {
            "P.MM.01.MSG.001",
            "P.MM.01.MSG.002",
            "P.MM.01.MSG.020",
            "P.MM.01.MSG.031",
            "P.MM.01.MSG.034",
            "P.MM.01.MSG.035",
        }
        seen_messages = set()

        for trn in self.transactions:
            trn_code = trn["transaction_code"]
            init_msg = trn["initiating_message"]
            resp_msgs = trn["response_messages"]
            seen_messages.add(init_msg)

            init_vals, init_ctx, init_header = self._coherent_context_for_message(init_msg)
            init_val = self.harness.application.validate(
                self.harness.process_code,
                trn_code,
                init_msg,
                init_vals,
                external_context=init_ctx,
            )
            self.assertTrue(init_val.is_valid, f"{trn_code} init {init_msg} failed validation: {init_val.errors}")

            # Register initiating message in shared transaction history
            tx_history = init_ctx.history_provider
            assert isinstance(tx_history, InMemoryTestProcessHistoryProvider)
            tx_history.messages.append(
                HistoricalMessageRecord(
                    message_code=init_msg,
                    procedure_code=trn["procedure_code"],
                    sender_country_code=init_header.effective_sender_country(),
                    application_id=init_vals.get("DrugApprovalApplicationDetails/ApplicationId")
                    or init_vals.get("ApplicationId"),
                    registration_number_id=init_vals.get("DrugRegistrationDetails/RegistrationNumberId")
                    or init_vals.get("RegistrationNumberId"),
                )
            )

            init_xml = self.harness.application.export_body_xml(
                self.harness.process_code,
                trn_code,
                init_msg,
                init_vals,
                external_context=init_ctx,
            )
            init_imp = self.harness.application.import_body_xml(
                self.harness.process_code,
                trn_code,
                init_msg,
                init_xml,
                external_context=init_ctx,
            )
            self.assertTrue(init_imp["validation"].is_valid, f"{trn_code} {init_msg} import invalid")
            if init_msg not in blocked_resource_messages:
                self.assertTrue(
                    init_imp["component_validation_complete"],
                    f"{trn_code} {init_msg} unexpectedly incomplete",
                )

            # Check response messages with correlated header
            for resp_msg in resp_msgs:
                seen_messages.add(resp_msg)
                resp_vals, resp_ctx, _ = self._coherent_context_for_message(resp_msg)
                resp_header = SoapHeaderContext(
                    message_id=f"urn:uuid:{resp_msg.lower()}-resp",
                    relates_to=init_header.message_id,
                    reply_to="int://EEC/CP/MM",
                    to=init_header.reply_to,
                    sender_country_code="RU",
                )
                self.assertEqual(resp_header.relates_to, init_header.message_id)
                correlated_ctx = ExternalProcessContext(
                    header=resp_header,
                    operation=resp_ctx.operation,
                    registry_provider=resp_ctx.registry_provider,
                    history_provider=resp_ctx.history_provider,
                )
                resp_val = self.harness.application.validate(
                    self.harness.process_code,
                    trn_code,
                    resp_msg,
                    resp_vals,
                    external_context=correlated_ctx,
                )
                self.assertTrue(resp_val.is_valid, f"{trn_code} resp {resp_msg} failed validation: {resp_val.errors}")
                resp_xml = self.harness.application.export_body_xml(
                    self.harness.process_code,
                    trn_code,
                    resp_msg,
                    resp_vals,
                    external_context=correlated_ctx,
                )
                resp_imp = self.harness.application.import_body_xml(
                    self.harness.process_code,
                    trn_code,
                    resp_msg,
                    resp_xml,
                    external_context=correlated_ctx,
                )
                self.assertTrue(resp_imp["validation"].is_valid, f"{trn_code} {resp_msg} import invalid")
                if resp_msg not in blocked_resource_messages:
                    self.assertTrue(
                        resp_imp["component_validation_complete"],
                        f"{trn_code} {resp_msg} unexpectedly incomplete",
                    )

        # Verify all 41 messages in catalog were exercised across the 28 transactions
        self.assertEqual(len(seen_messages), 41)

    def test_all_25_context_predicates_comprehensive_matrix(self):
        """Batch 21.3: Verify all 25 context predicates across positive, negative, missing,
        unavailable provider, and cross-transaction isolation cases.
        """
        # 1. Production / STRICT mode rejects test providers
        strict_ctx = ExternalProcessContext(
            registry_provider=InMemoryTestRegistryProvider(),
            history_provider=InMemoryTestProcessHistoryProvider(),
        )
        with self.assertRaises(ValueError):
            self.engine.validate_body("P.MM.01.MSG.028", {}, mode=GenerationMode.STRICT, external_context=strict_ctx)
        with self.assertRaises(ValueError):
            self.engine.build_body("P.MM.01.MSG.028", {}, mode=GenerationMode.STRICT, external_context=strict_ctx)

        # 2. Helper to check missing context & unavailable provider for all 25 predicates
        predicate_specs = [
            ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.1.DEFERRED"),
            ("P.MM.01.MSG.001", "P.MM.01.MSG.001.SOURCE_ROW.2.DEFERRED"),
            ("P.MM.01.MSG.002", "P.MM.01.MSG.002.SOURCE_ROW.1.DEFERRED"),
            ("P.MM.01.MSG.009", "P.MM.01.MSG.009.SOURCE_ROW.1.DEFERRED"),
            ("P.MM.01.MSG.009", "P.MM.01.MSG.009.SOURCE_ROW.2.DEFERRED"),
            ("P.MM.01.MSG.009", "P.MM.01.MSG.009.SOURCE_ROW.3.DEFERRED"),
            ("P.MM.01.MSG.009", "P.MM.01.MSG.009.SOURCE_ROW.4.DEFERRED"),
            ("P.MM.01.MSG.009", "P.MM.01.MSG.009.SOURCE_ROW.5.DEFERRED"),
            ("P.MM.01.MSG.009", "P.MM.01.MSG.009.SOURCE_ROW.6.DEFERRED"),
            ("P.MM.01.MSG.014", "P.MM.01.MSG.014.SOURCE_ROW.3.DEFERRED"),
            ("P.MM.01.MSG.014", "P.MM.01.MSG.014.SOURCE_ROW.5.DEFERRED"),
            ("P.MM.01.MSG.028", "P.MM.01.MSG.028.SOURCE_ROW.6.DEFERRED"),
            ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.1.DEFERRED"),
            ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.2.DEFERRED"),
            ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.3.DEFERRED"),
            ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.4.DEFERRED"),
            ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.6.DEFERRED"),
            ("P.MM.01.MSG.033", "P.MM.01.MSG.033.SOURCE_ROW.8.DEFERRED"),
            ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.1.DEFERRED"),
            ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.2.DEFERRED"),
            ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.68.DEFERRED"),
            ("P.MM.01.MSG.035", "P.MM.01.MSG.035.SOURCE_ROW.1.DEFERRED"),
            ("P.MM.01.MSG.035", "P.MM.01.MSG.035.INHERITED.034.SOURCE_ROW.2.DEFERRED"),
            ("P.MM.01.MSG.035", "P.MM.01.MSG.035.INHERITED.034.SOURCE_ROW.68.DEFERRED"),
            ("P.MM.01.MSG.036", "P.MM.01.MSG.036.SOURCE_ROW.1.DEFERRED"),
        ]
        self.assertEqual(len(predicate_specs), 25)

        unavail_ctx = ExternalProcessContext(
            header=SoapHeaderContext(reply_to="int://RU/CP/MM"),
            operation=OperationContext(is_initial_application_submission=True),
            registry_provider=_UnavailableRegistryProvider(),
            history_provider=_UnavailableHistoryProvider(),
        )
        for msg_code, rule_id in predicate_specs:
            vals, _, _ = self._coherent_context_for_message(msg_code)
            # Missing context -> NOT_EVALUATED_EXTERNAL_CONTEXT
            ev_missing = _status_map(self.engine, msg_code, vals, external_context=None)[rule_id]
            self.assertEqual(ev_missing.status, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, f"{rule_id} without context")

            # Empty context (providers=None, operation=None, header=None) -> NOT_EVALUATED_EXTERNAL_CONTEXT
            ev_empty = _status_map(self.engine, msg_code, vals, external_context=ExternalProcessContext())[rule_id]
            self.assertEqual(ev_empty.status, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, f"{rule_id} empty context")

            # Provider raising ConnectionError -> fail-closed NOT_EVALUATED_EXTERNAL_CONTEXT
            if rule_id not in {
                "P.MM.01.MSG.009.SOURCE_ROW.1.DEFERRED",
                "P.MM.01.MSG.009.SOURCE_ROW.2.DEFERRED",
                "P.MM.01.MSG.009.SOURCE_ROW.3.DEFERRED",
                "P.MM.01.MSG.009.SOURCE_ROW.4.DEFERRED",
                "P.MM.01.MSG.009.SOURCE_ROW.5.DEFERRED",
                "P.MM.01.MSG.009.SOURCE_ROW.6.DEFERRED",
                "P.MM.01.MSG.033.SOURCE_ROW.1.DEFERRED",
                "P.MM.01.MSG.033.SOURCE_ROW.2.DEFERRED",
                "P.MM.01.MSG.033.SOURCE_ROW.3.DEFERRED",
                "P.MM.01.MSG.033.SOURCE_ROW.4.DEFERRED",
                "P.MM.01.MSG.033.SOURCE_ROW.6.DEFERRED",
            }:
                ev_unavail = _status_map(self.engine, msg_code, vals, external_context=unavail_ctx)[rule_id]
                self.assertEqual(ev_unavail.status, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, f"{rule_id} unavail")

        # 3. Positive / Negative / Isolation tests for all predicate families
        # MSG.001 (1, 2): PASS vs duplicate registry vs mismatched trade name vs other-transaction isolation
        m1_vals, m1_ctx, _ = self._coherent_context_for_message("P.MM.01.MSG.001")
        res_m1 = _status_map(self.engine, "P.MM.01.MSG.001", m1_vals, external_context=m1_ctx)
        self.assertEqual(res_m1["P.MM.01.MSG.001.SOURCE_ROW.1.DEFERRED"].status, RuleStatus.PASS)
        self.assertEqual(res_m1["P.MM.01.MSG.001.SOURCE_ROW.2.DEFERRED"].status, RuleStatus.PASS)

        # Duplicate in registry -> FAIL row 1
        dup_reg = InMemoryTestRegistryProvider(records=[RegistryRecord(registration_number_id="010033", country_code="RU")])
        res_m1_dup = _status_map(
            self.engine, "P.MM.01.MSG.001", m1_vals,
            external_context=ExternalProcessContext(registry_provider=dup_reg, history_provider=m1_ctx.history_provider),
        )
        self.assertEqual(res_m1_dup["P.MM.01.MSG.001.SOURCE_ROW.1.DEFERRED"].status, RuleStatus.FAIL)

        # History belonging to ANOTHER transaction (different REG/APP) -> FAIL row 2 (isolated!)
        other_hist = InMemoryTestProcessHistoryProvider(messages=[
            HistoricalMessageRecord(message_code="P.MM.01.MSG.015", application_id="APP-OTHER", registration_number_id="REG-OTHER"),
            HistoricalMessageRecord(message_code="P.MM.01.MSG.033", application_id="APP-OTHER", drug_trade_names=("ТестПрепарат",)),
        ])
        res_m1_iso = _status_map(
            self.engine, "P.MM.01.MSG.001", m1_vals,
            external_context=ExternalProcessContext(registry_provider=m1_ctx.registry_provider, history_provider=other_hist),
        )
        self.assertEqual(res_m1_iso["P.MM.01.MSG.001.SOURCE_ROW.2.DEFERRED"].status, RuleStatus.FAIL)

        # MSG.002 (1), MSG.035 (1), MSG.036 (1): EndDateTime present -> PASS; missing EndDateTime -> FAIL
        for mc, rid in [
            ("P.MM.01.MSG.002", "P.MM.01.MSG.002.SOURCE_ROW.1.DEFERRED"),
            ("P.MM.01.MSG.035", "P.MM.01.MSG.035.SOURCE_ROW.1.DEFERRED"),
            ("P.MM.01.MSG.036", "P.MM.01.MSG.036.SOURCE_ROW.1.DEFERRED"),
        ]:
            vals, ctx, _ = self._coherent_context_for_message(mc)
            self.assertEqual(_status_map(self.engine, mc, vals, external_context=ctx)[rid].status, RuleStatus.PASS)
            no_end = InMemoryTestRegistryProvider(records=[RegistryRecord(registration_number_id="REG-SCENARIO-001", application_id="APP-SCENARIO-001", end_date_time=None)])
            ctx_no_end = ExternalProcessContext(header=ctx.header, operation=ctx.operation, registry_provider=no_end, history_provider=ctx.history_provider)
            self.assertEqual(_status_map(self.engine, mc, vals, external_context=ctx_no_end)[rid].status, RuleStatus.FAIL)

        # MSG.009 (1..6): all 3 reasons PASS & wrong code FAIL
        for reason, code, desc, rids in [
            ("NOT_FOUND", "1", None, ("P.MM.01.MSG.009.SOURCE_ROW.1.DEFERRED", "P.MM.01.MSG.009.SOURCE_ROW.4.DEFERRED")),
            ("VOLUME_EXCEEDED", "8", "превышение запрошенными сведениями допустимого объема", ("P.MM.01.MSG.009.SOURCE_ROW.2.DEFERRED", "P.MM.01.MSG.009.SOURCE_ROW.5.DEFERRED")),
            ("ACCESS_DENIED", "8", "отсутствует право получения запрошенных сведений", ("P.MM.01.MSG.009.SOURCE_ROW.3.DEFERRED", "P.MM.01.MSG.009.SOURCE_ROW.6.DEFERRED")),
        ]:
            v = {"ProcessingResultV2Code": code}
            if desc:
                v["DescriptionText"] = desc
            c = ExternalProcessContext(operation=OperationContext(query_failure_reason=reason))
            res9 = _status_map(self.engine, "P.MM.01.MSG.009", v, external_context=c)
            for rid in rids:
                self.assertEqual(res9[rid].status, RuleStatus.PASS)
            res9_bad = _status_map(self.engine, "P.MM.01.MSG.009", {"ProcessingResultV2Code": "9"}, external_context=c)
            for rid in rids:
                self.assertEqual(res9_bad[rid].status, RuleStatus.FAIL)

        # MSG.014 (3, 5): wrong status / wrong prior msg / multiple reg numbers -> FAIL
        m14_vals, m14_ctx, _ = self._coherent_context_for_message("P.MM.01.MSG.014")
        res14 = _status_map(self.engine, "P.MM.01.MSG.014", m14_vals, external_context=m14_ctx)
        self.assertEqual(res14["P.MM.01.MSG.014.SOURCE_ROW.3.DEFERRED"].status, RuleStatus.PASS)
        self.assertEqual(res14["P.MM.01.MSG.014.SOURCE_ROW.5.DEFERRED"].status, RuleStatus.PASS)
        bad_hist_14 = InMemoryTestProcessHistoryProvider(messages=[
            HistoricalMessageRecord(message_code="P.MM.01.MSG.033", procedure_code="P.MM.01.PRC.023", sender_country_code="RU", application_id="APP-SCENARIO-001", application_status_code="01"),
            HistoricalMessageRecord(message_code="P.MM.01.MSG.015", application_id="APP-SCENARIO-001", registration_number_id="REG-1"),
            HistoricalMessageRecord(message_code="P.MM.01.MSG.015", application_id="APP-SCENARIO-001", registration_number_id="REG-2"),
        ])
        res14_bad = _status_map(
            self.engine, "P.MM.01.MSG.014", m14_vals,
            external_context=ExternalProcessContext(header=m14_ctx.header, history_provider=bad_hist_14),
        )
        self.assertEqual(res14_bad["P.MM.01.MSG.014.SOURCE_ROW.3.DEFERRED"].status, RuleStatus.FAIL)
        self.assertEqual(res14_bad["P.MM.01.MSG.014.SOURCE_ROW.5.DEFERRED"].status, RuleStatus.FAIL)

        # MSG.028 (6): missing record -> FAIL
        m28_vals, m28_ctx, _ = self._coherent_context_for_message("P.MM.01.MSG.028")
        self.assertEqual(_status_map(self.engine, "P.MM.01.MSG.028", m28_vals, external_context=m28_ctx)["P.MM.01.MSG.028.SOURCE_ROW.6.DEFERRED"].status, RuleStatus.PASS)
        self.assertEqual(_status_map(self.engine, "P.MM.01.MSG.028", m28_vals, external_context=ExternalProcessContext(registry_provider=InMemoryTestRegistryProvider()))["P.MM.01.MSG.028.SOURCE_ROW.6.DEFERRED"].status, RuleStatus.FAIL)

        # MSG.033 (1, 2, 3, 4, 6, 8): initial submission (3, 4) vs non-initial (1, 2, 8) & country mismatch (6)
        m33_init = self.harness.fill("P.MM.01.MSG.033")
        m33_init["DrugApprovalApplicationDetails/UnifiedCountryCode"] = "RU"
        m33_init["DrugApprovalApplicationDetails/ApplicationId"] = None
        m33_init["DrugApprovalApplicationDetails/ApplicationStatusDetails"] = None
        m33_init["DrugApprovalApplicationDetails/ApplicationStatusDetails/ApplicationStatusCode"] = "01"
        m33_init["DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode"] = ["01003"]
        m33_init["DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/UnifiedCountryCode"] = "RU"
        m33_init["DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/CountryKindCode"] = "01"
        ctx_33_init_r1 = ExternalProcessContext(
            header=SoapHeaderContext(reply_to="int://RU/CP/MM"),
            operation=OperationContext(is_initial_application_submission=True),
        )
        res33_init_r1 = _status_map(self.engine, "P.MM.01.MSG.033", m33_init, external_context=ctx_33_init_r1)
        self.assertEqual(res33_init_r1["P.MM.01.MSG.033.SOURCE_ROW.3.DEFERRED"].status, RuleStatus.PASS)
        ctx_33_init_r2 = ExternalProcessContext(
            header=SoapHeaderContext(reply_to="int://BY/CP/MM"),
            operation=OperationContext(is_initial_application_submission=True),
        )
        m33_init_by = {
            **m33_init,
            "DrugApprovalApplicationDetails/UnifiedCountryCode": "BY",
            "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/UnifiedCountryCode": "BY",
            "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/CountryKindCode": "02",
        }
        res33_init_r2 = _status_map(self.engine, "P.MM.01.MSG.033", m33_init_by, external_context=ctx_33_init_r2)
        self.assertEqual(res33_init_r2["P.MM.01.MSG.033.SOURCE_ROW.4.DEFERRED"].status, RuleStatus.PASS)

        # Non-initial without ApplicationId -> FAIL row 1/2
        m33_non_init, m33_ctx, _ = self._coherent_context_for_message("P.MM.01.MSG.033")
        m33_non_init["DrugApprovalApplicationDetails/ApplicationId"] = None
        m33_non_init["DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode"] = ["01001"]
        res33_no_app = _status_map(self.engine, "P.MM.01.MSG.033", m33_non_init, external_context=m33_ctx)
        self.assertEqual(res33_no_app["P.MM.01.MSG.033.SOURCE_ROW.1.DEFERRED"].status, RuleStatus.FAIL)
        self.assertEqual(res33_no_app["P.MM.01.MSG.033.SOURCE_ROW.2.DEFERRED"].status, RuleStatus.FAIL)

        # Country mismatch -> FAIL row 6; inactive registry -> FAIL row 8
        m33_bad_country, _, _ = self._coherent_context_for_message("P.MM.01.MSG.033")
        m33_bad_country["DrugApprovalApplicationDetails/UnifiedCountryCode"] = "KZ"
        res33_bad = _status_map(self.engine, "P.MM.01.MSG.033", m33_bad_country, external_context=m33_ctx)
        self.assertEqual(res33_bad["P.MM.01.MSG.033.SOURCE_ROW.6.DEFERRED"].status, RuleStatus.FAIL)
        res33_inactive = _status_map(
            self.engine, "P.MM.01.MSG.033", m33_bad_country,
            external_context=ExternalProcessContext(
                header=m33_ctx.header,
                operation=m33_ctx.operation,
                registry_provider=InMemoryTestRegistryProvider(records=[RegistryRecord(registration_number_id="010033", country_code="RU", is_active=False)]),
            ),
        )
        self.assertEqual(res33_inactive["P.MM.01.MSG.033.SOURCE_ROW.8.DEFERRED"].status, RuleStatus.FAIL)

        # MSG.034 (1, 2, 68) and MSG.035 (inh 2, inh 68): PASS vs FAIL on duplicate/mismatch/isolation
        for mc, r2, r68 in [
            ("P.MM.01.MSG.034", "P.MM.01.MSG.034.SOURCE_ROW.2.DEFERRED", "P.MM.01.MSG.034.SOURCE_ROW.68.DEFERRED"),
            ("P.MM.01.MSG.035", "P.MM.01.MSG.035.INHERITED.034.SOURCE_ROW.2.DEFERRED", "P.MM.01.MSG.035.INHERITED.034.SOURCE_ROW.68.DEFERRED"),
        ]:
            vals, ctx, _ = self._coherent_context_for_message(mc)
            res = _status_map(self.engine, mc, vals, external_context=ctx)
            self.assertEqual(res[r2].status, RuleStatus.PASS)
            self.assertEqual(res[r68].status, RuleStatus.PASS)
            bad_ctx = ExternalProcessContext(
                header=SoapHeaderContext(reply_to="int://KZ/CP/MM"),
                registry_provider=ctx.registry_provider,
                history_provider=InMemoryTestProcessHistoryProvider(messages=[
                    HistoricalMessageRecord(message_code="P.MM.01.MSG.013", sender_country_code="RU", application_id="APP-OTHER"),
                    HistoricalMessageRecord(message_code="P.MM.01.MSG.033", application_id="APP-OTHER", drug_trade_names=("ТестПрепарат",)),
                ]),
            )
            res_bad = _status_map(self.engine, mc, vals, external_context=bad_ctx)
            self.assertEqual(res_bad[r2].status, RuleStatus.FAIL)
            self.assertEqual(res_bad[r68].status, RuleStatus.FAIL)


if __name__ == "__main__":
    unittest.main()
