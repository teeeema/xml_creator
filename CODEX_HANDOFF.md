# CODEX_HANDOFF — OP26 (`P.MM.01`) v1.3.0 Batch 5–20

- **Date**: 2026-12-03
- **Branch**: `feature/op26-v1.3.0`
- **Production default**: `P.MM.01` `1.1.0` (unchanged; `1.3.0` remains `DRAFT_NOT_READY`, `promotion_allowed=false`, inactive)

## Summary of Batch 16–20

- **Batch 16 (Eliminated all 36 `DrugSubstanceRoleName` `UNKNOWN`s)**:
  - Fixed `P.MM.01_OP_26/versions/1.3.0/tools/rule_patterns.py` and `P.MM.01.MSG.001`/`002`/`034`/`035` so `DrugSubstanceRoleCode` in `any_of` checks `["01"]`, `["02"]`, `["03"]` (matching row 47/27) rather than Russian role names.
  - Added generic `optional_local_paths` + `complete_local_document` support to `StructuredRuleEvaluator`, `BodyProvider`, `ProcessEngine`, and `EaeuXmlApplication` (`build_body`, `export_body_xml`, `import_body_xml` pass `complete_local_document=True`; incomplete/editing dicts keep `complete_local_document=False`), preserving 3-valued logic (`TRUE OR UNKNOWN = TRUE`, `FALSE OR UNKNOWN = UNKNOWN`, `FALSE AND UNKNOWN = FALSE`, `TRUE AND UNKNOWN = UNKNOWN`) while resolving absent optional local fields in completed XML documents to `False` (`NOT_APPLICABLE`).
  - Reduced `NOT_EVALUATED_EXTERNAL_CONTEXT` from `74` to `38` (`PASS`: `911 -> 923`, `NOT_APPLICABLE`: `93 -> 117`, `FAIL=0`, `ERROR=0`).
- **Batch 17 (Typed External Process Context & Context-Aware Mode)**:
  - Added `eaeu_xml/src/eaeu_xml/process_packages/context.py` (`SoapHeaderContext`, `OperationContext`, `RegistryRecord`, `HistoricalMessageRecord`, `UnifiedRegistryProvider`, `ProcessHistoryProvider`, and explicit test-only `InMemoryTestRegistryProvider` / `InMemoryTestProcessHistoryProvider`).
  - Wired `external_context` through `StructuredRuleEvaluator`, `BodyProvider`, `ProcessEngine`, `EaeuXmlApplication`, and `DevelopmentCatalogHarness.smoke_message` without hardcoding process IDs in `eaeu_xml`.
  - Implemented 25 external-context predicates (`MSG.001` 1–2, `MSG.002` 1, `MSG.009` 1–6, `MSG.014` 3 & 5, `MSG.028` 6, `MSG.033` 1–4, 6, 8, `MSG.034` 1, 2, 68, `MSG.035` 1 & inh 2, 68, `MSG.036` 1). Standalone mode remains 100% fail-closed (`30/41`, `38` `EXTERNAL_CONTEXT`).
  - Added separate context-aware smoke (`codex_reports/OP26_P_MM_01/V130_STAGE3/CONTEXT_AWARE_SMOKE_20261203.json`: `31/41` on default `smoke_message`, plus `MSG.009` and `MSG.033` verified with matched contextual values).
- **Batch 18 (`DocUUId` Normative Clarification)**:
  - Confirmed Decision No. 140/2025 Section 11 para [147] specifies ISO/IEC 9834-8 UUIDv5, nil UUID, and SHA-1 of the document file, without specifying SHA-1 name encoding (lowercase hex vs uppercase hex vs raw 20-byte digest) or nested XML canonicalization.
  - Marked `lowercase_hex` as an explicit technical convention (`DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED`) in `doc_uuid.py` and `rules_engine.py` `PASS` diagnostics; 9 messages depend on this convention (`MSG.012`, `MSG.020`, `MSG.021`, `MSG.023`, `MSG.024`, `MSG.028`, `MSG.029`, `MSG.031`, `MSG.032`).
- **Batch 19 (Classifiers, XSDs, and v1.1.0 Conflicts)**:
  - Audited all 25 `SOURCE_BLOCKED` entries in `classifier_references.yaml` (22/47 `COMPLETE_OFFICIAL_SNAPSHOT`; none of the 25 have local official NSI codes/snapshots or executable bindings).
  - Confirmed no import-closed v1.3.0 XSD bundle is locally available; fail-closed `xsd_evidence.py` preserved.
  - Confirmed all 5 v1.1.0 normative conflicts (`NORMATIVE_CONFLICT-001..005` in `MSG.002`, `MSG.023`, `MSG.024`) remain genuine source conflicts and stay fail-closed (`25/28`).
- **Batch 20 (Regression & Reconciliation)**:
  - Confirmed `P.MM.01` has no standalone `v1.2.0` process edition (`v1.2.0` is only the captured healthcare XSD version in `V130_RSEDS_EVIDENCE_20261103`).
  - Backend suite (`eaeu_xml/tests` excl. 4 Qt files): `1161 passed, 1324 subtests passed`.
  - 4 Qt GUI test files in separate processes (`QT_QPA_PLATFORM=offscreen`): `25 passed` (`12 + 10 + 2 + 1`), zero `SIGABRT`.

## Summary of Batch 11–15

- **Batch 11 (Classifier Runtime Regression Fixed)**: Reconciled the historical Stage 3 baseline (`108` `CLASSIFIER` uses in `CLASSIFIER_BINDING_AUDIT_20261202.csv` + `CLASSIFIER_RULE_USE_EVIDENCE_20261202.csv`) against the current catalog (`150` after `1041` + inheritance, then `164` after `1066` integration) in `codex_reports/OP26_P_MM_01/V130_STAGE3/CLASSIFIER_BINDING_CURRENT_20261203.csv`. Updated `eaeu_xml/tests/test_op26_v130_classifier_runtime.py` to check baseline preservation, zero duplicate bindings, XML structure target validity, snapshot existence, and declarative-vs-runtime parity (`182 passed`).
- **Batch 12 (21 FAILs -> 0 on Positive Synthetic Fixtures)**: Fixed `TestDataGenerator` in `eaeu_xml/src/eaeu_xml/application/services.py`:
  - Preserved `selection_cardinality` list values across the second `visit()` pass and post-literal intersection reconciliation (`MSG.033` `SEL_APP_DOC_CODE`).
  - Added `_finalize_test_constraints` to enforce `FORBIDDEN` (including `/@*` attributes and `container: true` descendants, fixing `MSG.020`/`MSG.031` `DrugRegistrationFileCode` and `MSG.001`/`002`/`034`/`035` `PackageMeasureDetails`), `REQUIRED` (`MSG.028` `DrugRegistrationDocCode`), `AT_LEAST_ONE` using `value_contexts` and preferring explicit examples before fallback (`MSG.001`/`002` `DrugNameDetails`), and `doc_uuid_v5` `DocUUId` calculation from actual payload bytes across all 9 `DocUUId` messages.
- **Batch 13 (DocUUId Independent Normative Verification)**: Verified `eaeu_xml/src/eaeu_xml/process_packages/doc_uuid.py` against Decision No. 140/2025 (`00.docx`, Section 11, para [133]): ISO/IEC 9834-8 UUIDv5, nil UUID namespace (`00000000-0000-0000-0000-000000000000`), and SHA-1 checksum of the document file. Documented that lowercase 40-char hex (`hexdigest()`) is used as the `name` convention since the normative text does not explicitly specify hex case vs raw 20-byte digest. Added 18 independent known-answer and edge-case tests in `eaeu_xml/tests/test_op26_doc_uuid.py` (`18 passed`).
- **Batch 14 (NSI Classifier `1066` / `P.CLS.048` Integrated)**: Confirmed `1066` (*Перечень видов адреса*, Decision No. 8 of 14.01.2025, `HierLevelCount: 1`, `methodDisplay: 1-линейный вид`, 8 codes `01`..`07`, `99`) from official NSI captures (`1066.passport.json`, `1066.total.json`, `1066.page_0.json`) and live NSI passport API. Added `P.MM.01_OP_26/versions/1.3.0/classifiers/1066.json`, updated `classifier_references.yaml` (`P.CLS.048` -> `COMPLETE_OFFICIAL_SNAPSHOT`, `22` of `47`), and activated all 14 `CLS_1066_*` rules across `MSG.001`, `MSG.002`, `MSG.034`, `MSG.035` (`NOT_EVALUATED_EXTERNAL_REFERENCE`: `14 -> 0`).
- **Batch 15 (Applicability & Inheritance Verification)**:
  - Fixed `eaeu_xml/src/eaeu_xml/process_packages/rules_engine.py` so a `min_occurs` condition on `ancestors[-1]` returns `NOT_APPLICABLE` (rather than `NOT_EVALUATED_EXTERNAL_CONTEXT`) when the parent exists and `ancestors[-1]` has 0 occurrences (`MSG.001`/`002` `SOURCE_ROW.87`, `MSG.034`/`035` `SOURCE_ROW.69`).
  - Scoped `DrugRegistrationFileName` in `MSG.020` (`SOURCE_ROW.9`, `28`) and `MSG.031` (`SOURCE_ROW.15`, `35`) with `all_of: [RegistrationFileIndicator == '0', ...]` so `RegistrationFileIndicator == '1'` (where `DrugRegistrationFileCode` is `FORBIDDEN`) yields `NOT_APPLICABLE`.
  - Verified `MSG.002` (69 inherited rules) and `MSG.035` (66 inherited rules) have zero duplicate rule IDs and 100% valid target XML paths.

## Verification Metrics (All-Message Smoke on `DevelopmentCatalogHarness`)

- **v1.1.0 roundtrip**: `25/28` (3 legacy normative conflicts in `MSG.002`, `MSG.023`, `MSG.024` unchanged)
- **v1.3.0 roundtrip**: `30/41` (was `24/41`)
- **v1.3.0 rule counts**: `481` normative `business_rules`, `1078` atomic `structured_rules` predicates
- **v1.3.0 evaluations (`h.fill(m)` synthetic data)**: `PASS=911`, `NOT_APPLICABLE=93`, `NOT_EVALUATED_EXTERNAL_CONTEXT=74`, `NOT_EVALUATED_EXTERNAL_REFERENCE=0`, `UNSUPPORTED_RULE=0`, `FAIL=0`, `ERROR=0`
- **Artifacts**:
  - `codex_reports/OP26_P_MM_01/V130_STAGE3/CLASSIFIER_BINDING_CURRENT_20261203.csv` (164 rows)
  - `codex_reports/OP26_P_MM_01/V130_STAGE3/ALL_MESSAGE_SMOKE_20261203.json`
  - `codex_reports/OP26_P_MM_01/V130_STAGE3/REMAINING_PROBLEMATIC_EVALUATIONS_20261203.csv` (74 rows)

## Remaining Blockers for v1.3.0 Readiness

- Official import-closed XSDs & effective model QNames (`DRAFT_MODEL_NAMESPACE_UNRESOLVED`; captured healthcare XSDs in RSEDS evidence are v1.2.0)
- External registry / process-history / sender-header context for the 38 `EXTERNAL_CONTEXT_REQUIRED` rules + 36 `DrugSubstanceRoleName` 3-valued `UNKNOWN` evaluations
- Remaining 25 source-blocked NSI classifiers in `classifier_references.yaml`
