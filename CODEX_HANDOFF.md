# CODEX_HANDOFF — OP26 (`P.MM.01`) v1.3.0 Batch 5–30 & Normative Verification

- **Date**: 2026-12-03
- **Branch**: `feature/op26-v1.3.0`
- **Production default**: `P.MM.01` `1.1.0` (unchanged; `1.3.0` remains `DRAFT_NOT_READY`, `promotion_allowed=false`, inactive)

## Normative Source Verification (2026-12-03)

- **Artifacts**: `codex_reports/OP26_P_MM_01/NORMATIVE_SOURCE_VERIFICATION/` (all 20 required artifacts + `OFFICIAL_DOWNLOAD_MANIFEST.json` + reproducible scripts + `eaeu_xml/tests/test_op26_normative_evidence_integrity.py`).
- **Key Findings**:
  - Verified 16 EAEU acts on `docs.eaeunion.org` (29 official PDF/Word ZIP files downloaded and SHA-256 verified) + 4 international standards/specs + 1 KTS decision + 2 EAEU portals (`23` master sources).
  - **Official `P.MM.01` edition history**: `1.0.0` (Decision 122/2016) → `1.1.0` (Decision 68/2022 + minor amendment 124/2022) → `1.2.0` (**Decision 12/2025 of 27.01.2025**, 32 messages, superseded by 140/2025; no artificial runtime v1.2.0 created) → `1.3.0` (Decision 140/2025 + amendment 77/2026, 41 messages).
  - **P0 Blockers preserved**: (1) official import-closed v1.3.0 XSDs + R.006/R.007 version confirmation (`rseds.eaeunion.org` / `eomi.eaeunion.org` HTTP 403; 591 QName GAPs); (2) 25/47 `SOURCE_BLOCKED` classifiers absent from 180 live `nsi.eaeunion.org` registries (incl. `P.CLS.109`/`112`); (3) `GAP-REQ-183` (`SubstanceMeasureCode` ambiguity); (4) `DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED`.
  - **Tests**: `test_op26_normative_evidence_integrity.py` + `test_process_packages.py` + `P.MM.01_OP_26/tests`: `159 passed, 2433 subtests passed`.

## Summary of Batch 26–30

- **Batch 26 (72 OP26 Process-Package Failures Diagnosed & Eliminated)**:
  - Reproduced `72 failed, 118 passed, 1666 subtests` in `P.MM.01_OP_26/tests`, verified worktree baselines (`60ae85a7`: 244 failed/53 errors; `a2f6bd2c`: 244 failed/53 errors, or 265 failed with `validator.py`), and grouped all 72 failures into 4 root causes: compound `all_of`/`any_of` condition `KeyError: 'target'` in `v130_runtime_support.py` (5), `DocUUId` test payload generation & `ET.Element` hashing in `doc_uuid.py` (19), `any_of`/`all_of` inactive proof in `test_v130_runtime.py` (44), and `OPT_DESC_RECOGNITION` missing `max_occurs: 1` + `REQUIRED` attribute mutation (4+2).
  - Fixed all 4 root causes; `P.MM.01_OP_26/tests` now passes `121 passed, 2433 subtests passed` (`0 failed`).
- **Batch 27 (`DocUUId` 9-Message Verification)**:
  - Added `test_doc_uuid_nine_messages_modes_and_roundtrip` in `P.MM.01_OP_26/tests/test_v130_runtime.py` covering `MSG.012`, `020`, `021`, `023`, `024`, `028`, `029`, `031`, `032` across `TEST` valid/invalid/missing-payload/roundtrip and `STRICT` fail-closed (`DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED`).
- **Batch 28 (Equivalent Rule Traceability & Context Scenarios `35/41 -> 37/41`)**:
  - Added `kind: "equivalent_rule_alias"` in `eaeu_xml/src/eaeu_xml/process_packages/rules_engine.py` (`evaluate_all` / `_resolve_equivalent_alias`) and linked the 5 duplicate-table rows (`MSG.020.SOURCE_ROW.24/31/33`, `MSG.031.SOURCE_ROW.32/33`) to their proven equivalent rules (`MSG.020.SOURCE_ROW.5/12/14`, `MSG.031.SOURCE_ROW.12/13`), bringing coherent context scenarios to `37/41`, `PASS: 929 -> 934`, `EXTERNAL_CONTEXT: 36 -> 31`, and remaining resource/normative blocked evaluations `11 -> 6` (`P.CLS.109`/`P.CLS.112` and `GAP-REQ-183` preserved).
- **Batch 29 (Edition Matrix, Native GUI & Statistics)**:
  - Generated 14-column edition matrix (`codex_reports/OP26_P_MM_01/BATCH_26_30/BATCH29_EDITION_MATRIX.csv`): `1.1.0` `25/28` roundtrip, `1.3.0` `41/41` roundtrip with coherent context (`37/41` context-complete).
  - Verified native macOS `cocoa` Qt (`env -u QT_QPA_PLATFORM .venv/bin/pytest eaeu_xml/tests/test_production_window.py`: `10 passed`); manual human click-through N/A.
  - Reconciled `1078 -> 1082` (`+4` rules in `P.MM.01.MSG.028.yaml` between `60ae85a7` and `a2f6bd2c`).
- **Batch 30 (Full Regression & Git Sync)**:
  - `P.MM.01_OP_26/tests`: `121 passed, 2433 subtests passed`.
  - Backend `eaeu_xml/tests` (excl. 5 Qt files): `1151 passed, 1335 subtests passed`.
  - 5 Qt offscreen suites (separate processes, `QT_QPA_PLATFORM=offscreen`): `40 passed`.
  - `compileall` and `git diff --check`: clean.
  - Full report: `codex_reports/OP26_P_MM_01/BATCH_26_30/BATCH_26_30_REPORT.md`.

## Summary of Batch 21–25

- **Batch 21 (Coherent Context Scenarios for All 41 Messages)**:
  - Documented all 10 messages failing the single synthetic `ctx_smoke` in `codex_reports/OP26_P_MM_01/V130_STAGE3/CONTEXT_FAILURE_ANALYSIS_20261203.md`.
  - Added `eaeu_xml/tests/test_op26_v130_context_scenarios.py` exercising all 28 confirmed transactions (all 41 messages) with coherent 10-step scenarios (initiating message, `SoapHeaderContext`, history registration, `RegistryRecord`, correlated `RelatesTo` response, XML export/import, revalidation) and exhaustive positive/negative/missing/unavailable/cross-transaction isolation matrix for all 25 external-context predicates (`35/41` `component_validation_complete=True` in coherent scenarios; `STRICT` mode rejects test providers).
- **Batch 22 (13 Resource & Normative Blockers)**:
  - Bound `P.MM.01.MSG.028.SOURCE_ROW.7` (`DrugRegistrationDocCode`, `2058`, `@codeListId == '2058'`, `ENUM`) and `SOURCE_ROW.8` (`DrugRegistrationFileCode`, `2040`, `@codeListId == '2040'`, `ENUM ['0401']`) in `P.MM.01.MSG.028.yaml`, increasing classifier bindings `164 -> 166` (`CLASSIFIER_BINDING_CURRENT_20261203.csv`), `PASS: 923 -> 929`, and reducing resource/normative blocked evaluations `13 -> 11` (`NOT_EVALUATED_EXTERNAL_CONTEXT: 38 -> 36`).
  - Confirmed remaining 11 blocked evaluations: 5 duplicate-table rows (`MSG.020` 24/31/33, `MSG.031` 32/33) already enforced by Tables 37/44; 2 rows (`MSG.001.37`, `MSG.002.INHERITED.001.37`) blocked by `P.CLS.109`/`P.CLS.112` (verified absent on live `nsi.eaeunion.org/portal/api/registries/get-list-data`, 180 registries); 4 `GAP-REQ-183` rows (`SubstanceMeasureCode`) genuinely ambiguous between `DosageUnitMeasure/@SubstanceMeasureCode` and `SubstanceMeasure/@SubstanceMeasureCode` (both types carry `@codeListId` in `EEC_M_HC_SimpleDataObjects_v1.4.3.xsd`).
- **Batch 23 (Official XSD & QName Resolution)**:
  - Checked `https://rseds.eaeunion.org/ru` and `https://eomi.eaeunion.org/` (both return `HTTP 403 Forbidden` from this environment). Local `V130_RSEDS_EVIDENCE_20261103` only contains v1.2.0 healthcare XSDs and v1.0.11 `R.006`/`R.007`. Fail-closed `xsd_evidence.py` and 591 QName GAPs preserved without guessing.
- **Batch 24 (`DocUUId` & v1.1.0 Conflicts)**:
  - Updated `StructuredRuleEvaluator` (`rules_engine.py`) and `body.py` so `GenerationMode.STRICT` fails closed (`NOT_EVALUATED_EXTERNAL_REFERENCE`, `DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED`) on `doc_uuid_v5`, while `GenerationMode.TEST` records `normative_uncertainty=DOC_UUID_NORMATIVE_BLOCKER` on `RuleEvaluation`. Recorded `doc_uuid_normative_confirmation` and the 9 dependent messages in `P.MM.01_OP_26/versions/1.3.0/migration_status.json`.
  - Confirmed all 5 v1.1.0 normative conflicts (`NORMATIVE_CONFLICT-001..005`) remain fail-closed (`25/28`).
- **Batch 25 (Regression & Integrity)**:
  - Backend suite (`eaeu_xml/tests` excl. 4 Qt files): `1152 passed, 1334 subtests passed`.
  - 4 Qt GUI test files in separate offscreen processes (`QT_QPA_PLATFORM=offscreen`): `39 passed` (`2 + 10 + 15 + 12`), zero `SIGABRT`.
  - `compileall` and `git diff --check` passed with zero issues.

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
