# Changelog

## 2026-12-03 — OP26 v1.3.0 Batch 11–15

- Reconciled classifier binding runtime matrix (`CLASSIFIER_BINDING_CURRENT_20261203.csv`, 164 uses) and fixed `test_op26_v130_classifier_runtime.py` (`182 passed`).
- Fixed `TestDataGenerator` (`services.py`) to preserve `selection_cardinality` lists, enforce `FORBIDDEN` (including `/@*` attributes and container descendants) and `REQUIRED` field constraints, handle `AT_LEAST_ONE` via `value_contexts`, and compute `DocUUId` from actual payload bytes (`FAIL: 21 -> 0`, `v1.3.0 roundtrip: 24/41 -> 30/41`).
- Verified `doc_uuid.py` against Decision No. 140/2025 Section 11 (`00.docx`, para [133]) and added 18 independent KAT/edge-case tests (`tests/test_op26_doc_uuid.py`).
- Integrated official NSI classifier `1066` (`P.CLS.048`, 8 codes) in `P.MM.01_OP_26/versions/1.3.0/classifiers/1066.json` and activated all 14 `CLS_1066_*` rules (`NOT_EVALUATED_EXTERNAL_REFERENCE: 14 -> 0`).
- Fixed `min_occurs` applicability on `ancestors[-1]` in `rules_engine.py` and scoped `MSG.020`/`MSG.031` `DrugRegistrationFileName` with `RegistrationFileIndicator == '0'` (`NOT_EVALUATED_EXTERNAL_CONTEXT: 82 -> 74`, `PASS=911`, `NOT_APPLICABLE=93`).

## 2026-12-02 — fail-closed conditional source evaluation

- Fixed the process-agnostic structured-rule evaluator to distinguish an
  explicitly false condition from a missing condition source. A missing source
  in an existing repeated parent context now blocks as
  `NOT_EVALUATED_EXTERNAL_CONTEXT` instead of silently passing; false remains
  `NOT_APPLICABLE` and true evaluates the declared target.
- Added generic positive/negative/missing-context regressions. No
  process-specific rule, classifier, readiness gate or validation relaxation
  was introduced.
- Results: structured rules 10 passed; OP26 batch 5–7 430 passed; harness,
  classifier and XSD evidence tests 137 passed. The all-message smoke remains
  620 PASS / 32 NOT_APPLICABLE / 20 external-context blocked / 125 unsupported.

## 2026-12-02 — OP26 Body roundtrip diagnostic follow-up

- Added source-neutral TEST materialization for fixed values, compatible
  classifier intersections, supported lexical patterns, minimum cardinalities,
  AT_LEAST_ONE selections and positional values. No validation was disabled and
  no normative/classifier code was invented.
- Changed the isolated smoke gate to require valid import plus complete component
  rule evaluation before counting a roundtrip; semantic XML comparison ignores
  prefix spelling but preserves namespace QNames, ordering, attributes and text.
- Current isolated counts: v1.1.0 25/28 (three normative conflicts); v1.3.0
  16/41 complete validated semantic roundtrips. The other 25 v1.3.0 branches
  serialize/import but remain incomplete under unresolved/unsupported rule/data
  evidence and do not count as successes.
- Focused facade/generator/harness/classifier/process/XSD regressions: 178 passed;
  native Qt focused tests: 37 passed. The v1.3.0 readiness gate is unchanged.

## 2026-12-02 — OP26 component validation follow-up

- Test-data generation now preserves declared lexical length facets and
  order-independent ENUM/CLASSIFIER intersections; caller-supplied values are
  still validated without rewriting.
- Conditional structured rules report `NOT_APPLICABLE` only when their explicit
  condition is false; incomplete external context and unsupported predicates
  remain blocking outcomes.
- XSD evidence process bindings are read from the evidence catalog instead of
  a hardcoded R.007/root map. This is evidence lookup only, not XSD validation.
- Added focused regressions for MSG.001/002 datatype facets, MSG.024 enum and
  classifier overlap, conditional scope, and exact R.007 evidence binding.
- No production edition activation, readiness-gate change, official XSD
  validation, or normative requirement closure is claimed.

## 2026-12-02 — isolated draft-edition development harness

- Added an explicit temporary-copy harness for exercising unpromoted package
  editions without changing the source catalog, readiness passport, production
  default, or promotion gate.
- Added facade Body XML import/export and per-message capability smoke results
  for forms, model edits, XML roundtrips and component-validation availability.
- Enumerated 28 v1.1.0 / 41 v1.3.0 messages; controller forms load across both.
  TEST Body roundtrips passed 25/28 and 19/41 respectively; other cases remain
  blocked by component validation and are not reported as mapping successes.
- Kept official XSD, normative and acceptance flags false. No native window
  acceptance or production activation is claimed.

## 2026-12-02 — OP26 external resource requests and gap evidence reconciliation

- Added `../codex_reports/OP26_P_MM_01/REQUIRED_EXTERNAL_RESOURCES.md` with
  exact structure/model families, namespace/version questions, relevant
  messages and QName rows, amendment-history request, and the outstanding
  MSG.034 `SubstanceMeasureCode` branch ambiguity. Captured RSEDS schemas remain
  provenance evidence only; no guessed applicability or synthetic XSD was added.
- Reconciled seven source-traced rows to `COMPONENT_VERIFIED` in both GAP
  registers (MSG.012.14, MSG.020.6/.25, MSG.031.16/.19/.36/.39), with explicit
  limits: focused component predicates only, not official XSD or acceptance.
- Verified the GAP registers still contain 851 rows and agree. MSG.023/024
  business rules exist, while their source/dataset/XSD/acceptance blockers stay
  open; `GAP-REQ-183` remains deferred.
- Focused OP26 batch 2–5 tests passed: 176 tests. The wider batch slice
  previously recorded in the session passed 492 tests. No production gate,
  active version, or default was changed; graphify CLI was unavailable.
- Rechecked the official EEC legal-portal records and downloaded PDFs for
  Decisions No. 140/2025 and No. 77/2026; local PDF hashes match official
  downloads, and publication/effective dates are recorded in the OP26 source
  registry. Confirmed public NSI classifier 2044 (83 items; last update
  2024-12-08) as dataset evidence only, without inferring branch/edition binding.
- RSEDS/EOMI requests continue to fail at transport/TLS; no official
  import-closed OP26 XSD/applicability bundle or complete later amendment chain
  was obtained. A focused combined OP26/XSD/batch 2–3 rerun passed 192 tests /
  1,656 subtests. No normative runtime, readiness gate, or schema mapping
  changed; v1.1.0 remains default and v1.3.0 remains inactive `DRAFT_NOT_READY`.

## 2026-12-02 — classifier rule-use evidence and fail-closed coverage

- Reconciled the 47 catalog-reference audit rows (105 uses) against the
  executable catalog (108 CLASSIFIER rule uses). The difference is exactly
  three `EAEU_MEMBER_STATES` rule uses, a separate declared dataset, not an
  additional catalog row.
- Added a per-rule evidence CSV with exact message/rule/ref/path/source-row,
  snapshot identity/hash/count, and component test evidence for all 108 uses.
- Added MSG.007 positive/negative checks separating world-country membership,
  EAEU membership, and fixed `codeListId=2021`, plus fail-closed snapshot tests.
- These tests are component evidence only; GAP statuses, edition readiness,
  and production/version selection remain unchanged.

## 2026-12-02 — source-traced classifier choices in form projection

- Restored the existing repository `.venv` (Python 3.14 / pytest 9.2) as the
  development environment and installed the project's optional PySide6 GUI
  extra there; added explicit `dev` and `all` dependency groups.
- Application form projection now resolves exact classifier refs from the
  selected message's structured CLASSIFIER rules and exposes only that
  snapshot's values as select choices. Dataset availability is per-field,
  rather than inferred from the presence of any classifier file.
- Body validation resolves the same exact message-rule binding for fields that
  lack repeated `classifier_ref` structure metadata; added component tests for
  valid/invalid codes and XML serialize/import/revalidation round-trip.
- Added a regression test proving exact rule-target binding, selectable values
  and isolation from a different loaded snapshot. The production readiness gate
  and OP26 version selection were not changed.

## 2026-12-02 — OP26 acceptance preparation (no promotion)

- Record focused OP26 regression result: 655 passed / 1,580 subtests, including exact XSD evidence guards; explicitly distinguish it from full acceptance.
- Record OP26 package-suite result: 120 passed / 1,656 subtests with the project source path configured.
- Review RSEDS XSD evidence and retain version/applicability blockers; do not bind v1.2.0 healthcare schemas to v1.3.0.
- Publish version/message/gap/source/blocker matrices and acceptance plan under `../codex_reports/OP26_P_MM_01/`.
- Keep 1.1.0 default and v1.3.0 blocked; preserve unresolved GAP-REQ-183 and do not claim production readiness.

## 2026-10-26 — Stage 3 completion evidence

- Preserve the conservative completeness guard: unresolved namespace diagnostics must not produce complete=true. The completion baseline reproduced 12 false-completeness failures before correction.
- Finish Stage3 reports and source/data accounting; retain the open shared-tree regression (13 failed) and DRAFT_NOT_READY.

## 2026-10-23 — OP26 Stage 3 partial GAP closure

- Extend closed source grammar, preserving all source rows and the 167 previous constraints; add cardinality, conditional, alternatives, uniqueness and positional-role checks.
- Acquire eight complete official dated classifier snapshots and 22 passports from public NSI endpoints; retain raw pages, counts, versions and SHA-256, never substitute test datasets.
- Load offline classifier indexes through the canonical package loader and invoke lookups from the existing provider/evaluator.
- Fix validation cardinality for absent None list slots and forbidden empty lists to match serialization.
- Expose read-only edition availability in application/Qt information; keep production selection/generation fail-closed.
- Preserve Stage1/Stage2 reports and legacy normative catalogs; keep DRAFT_NOT_READY and promotion_allowed=false.

## 2026-10-23 — OP26 Stage 2 partial runtime implementation

- Compile seven source-table trees (710 rows) without inventing model namespace versions.
- Bind 167 conservative local constraints, keeping all 481 raw source rows and explicit deferred diagnostics.
- Preserve nested repeatable parent axes and missing child slots in flatten/serialize/extract; reject scalar broadcast and exact-QName/order mismatches.
- Treat unexecuted rules, unresolved namespaces and unavailable classifiers as incomplete validation; retain strict readiness gate.
- Generate scalar samples for simple elements with attributes and explicitly align sample attributes; correct three OP49 positive fixture builders without weakening assertions.
- Add actual positive/negative XML component evidence, focused and cross-process regression, and separate Qt verification under V130_STAGE2. Production/XSD readiness remains unproven.

## 2026-10-23 — OP26 1.3.0 blocked source import and version gate hardening

- Recheck cached edition readiness and readiness at engine generation boundaries.
- Validate passport identity, profile paths and isolated version catalog paths.
- Preserve the default OP26 1.1.0 catalogs and API behavior.
- Import source-only catalogs from official Decisions 140/2025 and 77/2026, with source archives, delta/field/GAP registers and focused regression tests.
- Keep 1.3.0 blocked; no claim of official XSD validation or completed runtime rules/UI.

## 2026-10-27 — divergence reconciliation (not a new validation run)

Merged report evidence retains the local c765269b historical baseline, including failed focused/backend runs; the 4a84426a report variants are archived byte-for-byte under `../codex_reports/OP26_P_MM_01/V130_STAGE3/provenance/4a84426aa627db649b9017dd26a7b073425f4e0c/`. Both parent versions are preserved there under full commit identifiers. Counts above describe their original runs, not the reconciled candidate. No fresh PASS, readiness promotion, or official XSD validation is asserted. OP26 1.3.0 remains DRAFT_NOT_READY and production-blocked; default remains 1.1.0. See the Stage3 provenance README for interpretation.
