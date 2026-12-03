# Current state — 2026-12-03

## 2026-12-03 — OP26 Batch 21–25 completion

- **Batch 21**: Added coherent 10-step transaction scenarios across all 28 confirmed transactions (all 41 messages) and exhaustive 25-predicate matrix tests in `tests/test_op26_v130_context_scenarios.py`, plus `CONTEXT_FAILURE_ANALYSIS_20261203.md`.
- **Batch 22**: Bound `P.MM.01.MSG.028.SOURCE_ROW.7` (`2058`) and `SOURCE_ROW.8` (`2040`) in `P.MM.01.MSG.028.yaml` (`164 -> 166` classifier bindings; `PASS: 923 -> 929`; `NOT_EVALUATED_EXTERNAL_CONTEXT: 38 -> 36`; resource/normative blocked evaluations `13 -> 11`; coherent context scenarios `35/41` complete). Verified `P.CLS.109`/`P.CLS.112` absent on live `nsi.eaeunion.org` (180 registries) and `GAP-REQ-183` genuinely ambiguous (`DosageUnitMeasure` vs `SubstanceMeasure`).
- **Batch 23**: Checked `rseds.eaeunion.org` and `eomi.eaeunion.org` (`HTTP 403 Forbidden`); fail-closed `xsd_evidence.py` and 591 QName GAPs preserved.
- **Batch 24**: Enforced fail-closed `strict_normative_mode=(mode == GenerationMode.STRICT)` for `doc_uuid_v5` in `rules_engine.py`/`body.py` and surfaced `normative_uncertainty=DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED` on `RuleEvaluation` and in `migration_status.json`. Preserved 5 v1.1.0 normative conflicts fail-closed (`25/28`).
- **Batch 25**: Backend suite (`eaeu_xml/tests` excl. 4 Qt files): `1152 passed, 1334 subtests passed`. 4 Qt GUI files in separate offscreen processes: `39 passed` (`2 + 10 + 15 + 12`). `compileall` and `git diff --check` clean.

## 2026-12-03 — OP26 Batch 16–20 completion

- **Batch 16**: Fixed `DrugSubstanceRoleCode` `any_of` values in `rule_patterns.py` and `MSG.001`/`002`/`034`/`035`, and added generic `optional_local_paths` + `complete_local_document` support in `StructuredRuleEvaluator` / `BodyProvider` / `facade.py`, eliminating all 36 `DrugSubstanceRoleName` `UNKNOWN`s while preserving 3-valued logic (`NOT_EVALUATED_EXTERNAL_CONTEXT`: `74 -> 38`, `PASS`: `911 -> 923`, `NOT_APPLICABLE`: `93 -> 117`, `FAIL=0`, `ERROR=0`).
- **Batch 17**: Added typed `ExternalProcessContext`, `SoapHeaderContext`, `OperationContext`, `UnifiedRegistryProvider`, `ProcessHistoryProvider`, and test-only `InMemoryTestRegistryProvider` / `InMemoryTestProcessHistoryProvider` in `process_packages/context.py`, implementing 25 external-context predicates while keeping standalone mode fail-closed (`30/41`) and adding separate context-aware smoke (`CONTEXT_AWARE_SMOKE_20261203.json`).
- **Batch 18**: Documented `DocUUId` lowercase SHA-1 hex as an explicit unconfirmed technical convention (`DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED`) in `doc_uuid.py` and `rules_engine.py`.
- **Batch 19–20**: Confirmed 22/47 complete classifier snapshots, no import-closed v1.3.0 XSDs, 5 v1.1.0 normative conflicts preserved fail-closed (`25/28`), no artificial `v1.2.0` process edition, and full regression passing (`1161` backend + `25` Qt GUI in separate offscreen processes).

## 2026-12-03 — OP26 Batch 11–15 completion

- **Batch 11**: Reconciled `CLASSIFIER` runtime rule uses (`108` Stage 3 baseline -> `150` -> `164` after `1066` integration) in `../codex_reports/OP26_P_MM_01/V130_STAGE3/CLASSIFIER_BINDING_CURRENT_20261203.csv` and `tests/test_op26_v130_classifier_runtime.py` (`182 passed`).
- **Batch 12**: Eliminated all 21 synthetic-fixture `FAIL`s in `TestDataGenerator` (`services.py`) without relaxing any validation rules (`FAIL=0`, `v1.3.0 roundtrip=30/41`).
- **Batch 13**: Verified `doc_uuid.py` against Decision No. 140/2025 Section 11 (`00.docx`, para [133]) and added 18 independent known-answer and edge-case tests in `tests/test_op26_doc_uuid.py`.
- **Batch 14**: Integrated NSI classifier `1066` (`P.CLS.048`, 8 codes `01`..`07`, `99`) from official NSI captures (`1066.passport.json`, `1066.total.json`, `1066.page_0.json`), reducing `NOT_EVALUATED_EXTERNAL_REFERENCE` from `14` to `0`.
- **Batch 15**: Fixed `min_occurs` parent-absence applicability in `rules_engine.py` and scoped `MSG.020`/`MSG.031` `DrugRegistrationFileName` with `RegistrationFileIndicator == '0'`, reducing `NOT_EVALUATED_EXTERNAL_CONTEXT` from `82` to `74` (`PASS=911`, `NOT_APPLICABLE=93`).
- `v1.1.0` remains production default (`25/28` roundtrips; 3 legacy normative conflicts preserved fail-closed); `v1.3.0` remains `DRAFT_NOT_READY`, `promotion_allowed=false`, inactive.

## 2026-12-02 — conditional predicate source handling

- Corrected the generic `field_constraint` evaluator so a conditional rule does
  not silently pass when its condition source is absent in an existing parent
  instance. Such an instance is reported as
  `NOT_EVALUATED_EXTERNAL_CONTEXT`; an explicitly false condition is reported
  as `NOT_APPLICABLE`, and an explicitly true condition evaluates the target.
- Added positive, negative and missing-source regressions in
  `tests/test_structured_rules.py`. Focused results: 10 structured-rule tests,
  430 OP26 batch 5–7 tests, and 137 harness/classifier/XSD tests passed.
- The 41-message development smoke remains fail-closed: 620 `PASS`, 32
  `NOT_APPLICABLE`, 20 `NOT_EVALUATED_EXTERNAL_CONTEXT` and 125
  `UNSUPPORTED_RULE` evaluations. The same 25 v1.3.0 branches remain
  incomplete; no GAP, readiness, active-version or default-version status was
  changed.

## 2026-12-02 — isolated all-message development harness and Body XML API

Added `DevelopmentCatalogHarness` for an explicitly selected process-package
directory. It stages a private copy, strips `migration_status.json` only from
that copy, and loads it through an explicit `allow_unverified_catalog=True`
facade option. The ordinary application default remains false. v1.1.0 remains
the production default; the v1.3.0 passport, `DRAFT_NOT_READY`, inactive state,
and `promotion_allowed=false` are unchanged.

Added facade-level modeled Body XML import/export (Body root or SOAP Envelope)
with exact structure-driven QName mapping, parsing errors, and optional component
validation. Import/export roundtrip is now measurable separately from validity.
Smoke run found 28 v1.1.0 and 41 v1.3.0 messages. All message forms and test
models load; controller form construction passed for 28/28 and 41/41. TEST Body
serialize/import/re-serialize passed for 25/28 v1.1.0 and 19/41 v1.3.0 messages.
The remaining 3 and 22 cases fail current Body validation while generating
content (including normative conflicts, unavailable/inapplicable classifier or
code evidence, unresolved component rules); these are not counted as XML mapping
failures or silently bypassed. Official XSD validation, normative verification
and acceptance remain false for both catalogs. GUI backend/controller was
exercised; no native Qt/wx window acceptance is claimed by this run.

Focused development harness, facade and process-package tests: 46 passed;
one older hardcode-scan assertion fails because the separate
`xsd_evidence.py` resolver has an explicit generic evidence root map containing
`R.007`. This pre-existing/current evidence-map assertion mismatch is unrelated
to the harness and was not altered. `graphify` CLI remains unavailable.

## 2026-12-02 — OP26 resource inventory and component evidence reconciliation

Added `../codex_reports/OP26_P_MM_01/REQUIRED_EXTERNAL_RESOURCES.md` with
versioned, import-closed official XSD/model bundle requests for the five
healthcare roots and R.006/R.007, normative amendment history, and the precise
MSG.034 `SubstanceMeasureCode` interpretation request. It records local
provenance checks and keeps all captured XSDs as evidence only unless official
OP26 applicability is confirmed. No artificial schema, guessed model version,
or QName closure was added.

Synchronized seven source-traced requirement rows to `COMPONENT_VERIFIED` in
both GAP registers: MSG.012 row 14; MSG.020 rows 6 and 25; MSG.031 rows 16,
19, 36 and 39. The evidence is limited to executable predicates and focused
component tests; it does not claim official-XSD validation, full-message
acceptance, or readiness. Both registers remain 851 rows and now agree. Focused
batch 2–5 tests passed (176 tests); the previously recorded wider batch slice
passed 492 tests. MSG.023/024 rules are present, but their official classifier
binding, XSD closure and acceptance blockers remain open. MSG.034
`GAP-REQ-183` remains deferred because its two candidate branches are still
ambiguous.

No app code or production profile was changed in this increment. OP26 1.1.0
remains default; 1.3.0 remains `DRAFT_NOT_READY`, inactive and
`promotion_allowed=false`. `graphify` was unavailable in the shell, so the
configured `graphify update .` could not run; the saved graph was not altered.

## 2026-12-02 — classifier UI integration increment

Restored the repository `.venv` (Python 3.14.10, pytest 9.2.0) and installed
`eaeu_xml[gui]` locally; `pyproject.toml` now also declares optional `dev` and
`all` groups. The Application Facade resolves each field's exact classifier
reference from the selected message's source-traced `structured_rules` and
projects only the matching dataset into GUI select choices. Availability is
per binding, not package-wide. Targeted facade/controller/Qt/source-catalog
tests plus the OP26 component/regression batch pass (645 tests). The same
source-traced target/ref is used for Body validation; representative valid and
invalid codes and XML Body serialize/import/revalidation are covered. This
increment does not complete the 47 binding audit, does not claim every
snapshot's OP applicability, and does not change the production gate: OP26
1.1.0 remains default; 1.3.0 remains DRAFT_NOT_READY and inactive. Additional
v1.3.0 full-package test loading remains blocked by independent
source/rules/package validation issues and was not bypassed.

Classifier audit reconciliation: the 47-row CSV covers the OP26 catalog
references (21 complete snapshots, 25 source-blocked, 1 metadata-only) and
reports 105 uses. The executable rule catalog has 108 `CLASSIFIER` rule uses:
105 uses of catalog refs plus 3 uses of the separately declared
`EAEU_MEMBER_STATES` data. All 108 resolve to loaded runtime datasets; this is
not proof that all data is applicable to every OP26 context. A per-rule evidence
extract records exact message/rule/source-row/ref/path, snapshot version/date,
count/hash, and component-runtime evidence in
`../codex_reports/OP26_P_MM_01/V130_STAGE3/CLASSIFIER_RULE_USE_EVIDENCE_20261202.csv`.
`CLASSIFIER_AUDIT_RECONCILIATION_20261202.csv` separately maps the 47 catalog
rows to executable uses with exact 47/47 count matches (105/105); the three
`EAEU_MEMBER_STATES` rule uses are excluded by design.

MSG.007 rows 1–2 have direct component evidence for fixed `codeListId=2021`,
world-country membership, and the distinct EAEU-member set (including a
negative case where `US` is in the world list but not the EAEU set). Eight
fail-closed loader mutations and absent/metadata-only snapshot cases are tested.
These tests do not close the GAP register rows, certify source applicability,
or establish message readiness; official acceptance remains open.

OP26 version infrastructure uses the existing isolated catalogs and readiness passport. Direct loading validates process/version identity and profile paths. Cached selections and engine generation recheck readiness; version catalogs cannot link legacy manifests.

OP26 1.1.0 remains the default. Its normative catalogs are unchanged. Stage 1 state (superseded in part by Stage 2 below): OP26 1.3.0 was source-only and DRAFT_NOT_READY: official 140/2025 and 77/2026 tables are imported; executable structures, rules, policies and application/GUI selection remain incomplete. Do not promote it.

Evidence and limitations: `../codex_reports/OP26_P_MM_01/V130_COMPLETION/FINAL_REPORT.md` and `verification/`. The target branch did not contain `project_memory/` or the KB index/rules/source text files; original instructions were consulted before switching from the initial checkout.

## Stage 2 — partial executable structures and rules

Seven source-table trees now bind all 710 imported fields. Effective imported model QNames remain unresolved (591 element rows); 119 attribute/arbitrary-XML source interpretations are verified. No structure has complete normative/XSD closure.

167 local constraints cover 148/481 rows fully and 2 partially; 87 external-context rows and 244 unimplemented rows remain. The shared Body provider preserves repeated-parent axes and missing slots, rejects scalar broadcast, and extracts exact QNames/order. Incomplete evaluations cannot produce is_complete=true. Forty-one synthetic TEST Body roundtrips are component proof only; normal 1.3.0 engine loading remains blocked.

Stage 2 evidence: `../codex_reports/OP26_P_MM_01/V130_STAGE2/FINAL_REPORT.md`. DRAFT_NOT_READY, promotion_allowed=false, default 1.1.0, official XSD NOT_EXECUTED.

## Stage 3 — additional rules, official classifier snapshots and read-only edition status

518 local constraints fully cover 270/481 rows; 10 partial, 71 source/external-context and 130 not implemented remain. 122 of the former 333 incomplete rows are closed; 211 remain. Exact expanded model QNames still unresolved for 591 element rows; official schema validation remains unavailable. Eight complete, dated NSI snapshots are loaded through the canonical loader, checked against official payload hashes/counts and used in real classifier predicates. Four custom-code datasets and ten failed data endpoints need further work; 25 catalog references have no explicit NSI binding.

The application/Qt information view exposes edition availability without selecting/loading draft generation. Default OP26 remains 1.1.0; production engine 1.3.0 remains blocked. Cardinality now counts emitted nodes rather than missing None slots, fixing a reproduced false acceptance. New reports: `../codex_reports/OP26_P_MM_01/V130_STAGE3/`.

## 2026-12-02 — OP26 readiness and acceptance preparation

Focused OP26 selection, implementation batches 1–7, source catalog, classifier closure, runtime and exact XSD evidence guard tests passed: 655 tests / 1,580 subtests; the OP26 package suite passed 120 tests / 1,656 subtests with source path configured. This is component/regression evidence only, not whole-project acceptance or production readiness. Review of the 2026-11-03 RSEDS evidence found exact XSDs for R.006/R.007 v1.0.11 and R.017/R.022 v1.3.0, plus five healthcare roots only at v1.2.0. Those artifacts are evidence, not proof of v1.3.0 applicability; no v1.2.0 schema was adopted. The effective model QName/XSD closure, 211 incomplete requirements, 39 unresolved classifier dependencies, amendment history and full E2E remain open. GAP-REQ-183 remains deferred because `SubstanceMeasureCode` occurs in two branches. Default 1.1.0 and v1.3.0 `DRAFT_NOT_READY` / `promotion_allowed=false` are unchanged. See `../codex_reports/OP26_P_MM_01/OP26_COMPLETION_REPORT.md` and acceptance artifacts. No production promotion or sign-off is claimed.

Official EEC legal-portal records and attachments for Decisions No. 140/2025
and No. 77/2026 were rechecked; downloaded PDF hashes match the retained
official-source files. The official NSI portal confirms classifier 2044 exists
with 83 values (last updated 2024-12-08) and publishes an API description.
Direct RSEDS/EOMI requests still fail at transport/TLS. No official OP26
import-closed XSD bundle, effective model dependency mapping, or complete later
amendment chain was obtained. A combined OP26 package + focused XSD/batch 2–3
rerun passed 192 tests / 1,656 subtests. These results do not change readiness.
No normative rules, process runtime behavior, or XSD evidence resolver mapping
were changed. See `../codex_reports/OP26_P_MM_01/REQUIRED_EXTERNAL_RESOURCES.md`
for outstanding resources and source links.

Stage 3 completion (2026-10-26): focused 33 passed / 1231 subtests; Qt 14 passed; latest all-backend run 13 failed / 731 passed / 2424 subtests. Shared-tree regression remains open. Do not interpret earlier green counts as current whole-project readiness. Completeness must remain false for unresolved namespace/data diagnostics.

Final recorded Stage3 evidence: focused 12 failed / 33 passed / 1219 subtests; backend 31 failed / 725 passed / 2417 subtests; isolated Qt14 passed. Frozen logs under Stage3/verification/final_snapshot override earlier intermediate counts. Shared completeness semantics and concurrent changes remain unresolved; no release readiness claim.

## 2026-10-27 — divergence reconciliation (not a new validation run)

Merged report evidence retains the local c765269b historical baseline, including failed focused/backend runs; the 4a84426a report variants are archived byte-for-byte under `../codex_reports/OP26_P_MM_01/V130_STAGE3/provenance/4a84426aa627db649b9017dd26a7b073425f4e0c/`. Both parent versions are preserved there under full commit identifiers. Counts above describe their original runs, not the reconciled candidate. No fresh PASS, readiness promotion, or official XSD validation is asserted. OP26 1.3.0 remains DRAFT_NOT_READY and production-blocked; default remains 1.1.0. See the Stage3 provenance README for interpretation.

## OP26 Body roundtrip follow-up (2026-12-02)

- Improved generic TEST-data generation for explicit fixed values, classifier
  intersections, simple declared lexical patterns, AT_LEAST_ONE, positional
  constraints and cardinality. Generated classifier values are drawn only from
  the intersection of the exact loaded datasets; no normative value was added.
- Harness now rejects roundtrips when imported component validation is invalid
  or incomplete, and compares XML infosets rather than namespace prefix spelling.
  v1.1.0: 25/28 validated semantic roundtrips; MSG.002/023/024 remain blocked by
  explicit source-traced normative conflicts. v1.3.0: 16/41 strict complete
  component roundtrips; 25 branches are still incomplete due to unresolved or
  unsupported rules/data, though 41/41 generated forms can serialize/import.
- Focused facade/generator/harness/classifier/process/XSD tests: 178 passed;
  Qt native-window focused tests: 37 passed. `compileall` and `git diff --check`
  pass. Full-project suite was not run.
- v1.3.0 remains DRAFT_NOT_READY and production-blocked; v1.1.0 remains default.
  Official XSD validation and normative/user acceptance remain unverified.
- Hardcode scan still flags the explicit R.007 root entry in the fail-closed XSD
  evidence catalog; the existing test now permits R.007 only in that evidence
  catalog. Graphify CLI was unavailable, so the graph update could not be run.

## OP26 component validation follow-up (2026-12-02)

- Test generator carries `minLength`/`maxLength` from structure facets and
  chooses values in the intersection of field values, explicit ENUMs and loaded
  CLASSIFIER snapshots. Reconciliation after literal rule application prevents
  rule-order overwrites. Existing caller values are not rewritten.
- MSG.024's generated code now satisfies its explicit ENUM and classifier
  constraints simultaneously. Focused regressions: 178 passed. Smoke: v1.1.0
  **25/28** (3 `BODY_VALIDATION_FAILED`), v1.3.0 **16/41** (25
  `COMPONENT_VALIDATION_INCOMPLETE`, zero Body-validation failures).
- The v1.3.0 incomplete branches are MSG.001, MSG.002, MSG.008, MSG.009,
  MSG.011, MSG.012, MSG.014, MSG.016, MSG.017, MSG.020, MSG.021, MSG.022,
  MSG.023, MSG.024, MSG.026, MSG.027, MSG.028, MSG.029, MSG.030, MSG.031,
  MSG.032, MSG.033, MSG.034, MSG.035 and MSG.036. They remain uncounted because
  evaluations are UNSUPPORTED_RULE and/or NOT_EVALUATED_EXTERNAL_CONTEXT.
- Conditional structured predicates use `NOT_APPLICABLE` only when a machine
  condition is explicitly false; component completeness accepts PASS and proven
  NOT_APPLICABLE only. Missing context/resources and unsupported rules block.
- XSD process identity bindings are catalog metadata; lookup remains exact and
  fail-closed and is not an XSD validation claim.
- v1.3.0 remains draft/unavailable and v1.1.0 remains production default.
- OP26/process regression suite: **788 passed**. Backend/project suite with Qt
  platform modules excluded: **1061 passed, 10 skipped, 1 deselected, 1269
  subtests passed**. GUI controller + Qt view-model focused run: **19 passed**.
- Full-project `pytest -q` is not clean in this environment: it first reports
  one unrelated fixture failure, `ApplicationFacadeTests.test_ds01_test_data_satisfies_executable_structured_rules`, because the test expects adjacent `P.DS.01` process data that is absent; continuing then aborts in PySide6 `QFontDatabase` during `test_validation_page_qml.py` (`SIGABRT`).
  `compileall` and `git diff --check` pass. No tests are represented as skipped
  unless pytest reports them as skipped/deselected.
