# OP26 (`P.MM.01`) v1.3.0 — Batch 26–30 Report

- **Date**: 2026-12-03
- **Branch**: `feature/op26-v1.3.0`
- **Production default**: `P.MM.01` `1.1.0` (unchanged; `1.3.0` remains `DRAFT_NOT_READY`, `promotion_allowed=false`)

## Batch 26. Independent Diagnosis of 72 Failed OP26 Tests

Full reproduction log: `codex_reports/OP26_P_MM_01/BATCH_26_30/pytest_op26_before.log` (`72 failed, 118 passed, 1666 subtests passed`).

### 26.1. Root Cause Grouping & Classification

All 72 failures belonged to 4 root causes across 7 test methods in `P.MM.01_OP_26/tests/test_v130_runtime.py`:

| Group | Count | Affected Tests / Rules | Root Cause & Category | Fix |
|---|---:|---|---|---|
| 1. Compound `condition` `KeyError: 'target'` | 5 | `test_every_message_rejects_invalid_uuid_datetime_and_header_cardinality` (`MSG.020`, `MSG.031`), `test_every_message_rejects_missing_header_identifier` (`MSG.020`, `MSG.031`), `test_arbitrary_xml_alternative_roundtrips_without_invented_wrapper` | **B (Test generator bug)**: `v130_runtime_support.py:sample_values` indexed `r['condition']['target']` directly without handling `all_of` / `any_of` compound conditions. | Added `_iter_condition_leaves`, `_condition_targets_to_include`, and recursive `cond_active` / `_register_chosen` in `v130_runtime_support.py`. |
| 2. `DocUUId` in `TEST` mode & `ET.Element` hashing | 19 | `test_all_messages_serialize_synthetic_body_through_existing_provider_in_test_mode` (9), `test_exact_namespaces_and_sequence_are_checked_for_every_message` (9), `test_actual_xml_mutation_rejects_every_compiled_constraint` (1) + `test_arbitrary_xml_alternative_roundtrips_without_invented_wrapper` | **B/D (Test generator + DocUUId `ET.Element` runtime gap)**: `sample_values` generated `'X'` for `DocCopyBinaryText` and a static UUID for `DocUUId` instead of valid base64 + matching UUIDv5; `compute_doc_uuid_from_xml` did not accept `ET.Element`. | Updated `v130_runtime_support.py` to generate valid base64 and compute matching `DocUUId`; updated `eaeu_xml/src/eaeu_xml/process_packages/doc_uuid.py` `compute_doc_uuid_from_xml` to serialize `ET.Element`. |
| 3. `any_of` / `all_of` inactive proof & `OPT_DESC_RECOGNITION` | 46 | `test_every_compiled_atom_has_positive_and_negative_value_proof` (`MSG.001`/`002` rows 48–50, `MSG.034`/`035` rows 28–30, `MSG.020`/`031` `all_of` rows, `MSG.001`/`002` `SOURCE_ROW.86.OPT_DESC_RECOGNITION`) | **B (Test generator, 44)** + **A (Rule definition, 2)**: `test_v130_runtime.py` only deactivated `rule['condition']['target']`, leaving `any_of` sibling `DrugSubstanceRoleCode` unset (`UNKNOWN` -> `NOT_EVALUATED_EXTERNAL_CONTEXT`). `OPT_DESC_RECOGNITION` had `min_occurs: 0` without `max_occurs: 1`. | Added `_activate_condition` / `_deactivate_condition` / `_apply_xml_condition` in `test_v130_runtime.py`; added `"max_occurs": 1` to `P.MM.01.MSG.001.SOURCE_ROW.86.OPT_DESC_RECOGNITION`. |
| 4. `OPT_DESC_RECOGNITION` & `REQ_ATTR_KIND_NAME` XML mutation | 2 (+4) | `test_actual_xml_mutation_rejects_every_compiled_constraint` (`OPT_DESC_RECOGNITION` in `MSG.001`/`002`, and `REQ_ATTR_KIND_NAME` in `MSG.020`/`031`) | **A (Rule definition, 2)** + **F (Mutation test bug, 4)**: `OPT_DESC_RECOGNITION` lacked `max_occurs: 1`; `test_actual_xml_mutation_rejects_every_compiled_constraint` set `'INVALID_VALUE'` instead of deleting `REQUIRED` attributes. | Added `"max_occurs": 1` to `OPT_DESC_RECOGNITION`; deleted `REQUIRED` attributes during mutation in `test_v130_runtime.py`. |

### 26.2. Worktree Verification of Pre-Existing Uncommitted Changes

Tested in isolated git worktrees (`/tmp/wt_60ae85a7`, `/tmp/wt_a2f6bd2c`):
- `60ae85a7` (before Batch 21–25): `244 failed, 29 passed, 53 errors` (`ProcessPackageValidator.validate() got an unexpected keyword argument 'allow_unverified_catalog'`).
- `a2f6bd2c` (Batch 21–25 commit): `244 failed, 29 passed, 53 errors` (same `validator.py` mismatch); with `validator.py` from working tree: `265 failed, 68 passed`.
- Working tree before Batch 26 fixes: `72 failed, 118 passed`.
- **Conclusion**: The uncommitted edits in `test_v130_runtime.py` and `v130_runtime_support.py` had actually reduced failures from 265 to 72; the remaining 72 failures were genuine defects in the test generator, XML mutation logic, `OPT_DESC_RECOGNITION`, and `ET.Element` handling in `doc_uuid.py`.

## Batch 27. DocUUId Integration & 9 Dependent Messages

- Added `test_doc_uuid_nine_messages_modes_and_roundtrip` in `P.MM.01_OP_26/tests/test_v130_runtime.py`:
  - Verifies the 8 `doc_uuid_v5` messages (`MSG.012`, `MSG.021`, `MSG.023`, `MSG.024`, `MSG.028`, `MSG.029`, `MSG.031`, `MSG.032`) across: valid `TEST` (`PASS` + `DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED`), invalid `TEST` (`FAIL`), `STRICT` (`NOT_EVALUATED_EXTERNAL_REFERENCE` + `DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED`), missing payload (`NOT_EVALUATED_EXTERNAL_CONTEXT`), and XML roundtrip in `TEST`.
  - Verifies `MSG.020` has `REQUIRED RegistrationDossierDocDetails/DocUUId` (no `doc_uuid_v5`) and passes roundtrip + negative missing-DocUUId check.
- `DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED` preserved on both `TEST` and `STRICT` evaluations.

## Batch 28. Completion of Incomplete Context Scenarios (`35/41` -> `37/41`)

The 6 previously incomplete messages in `Op26V130ContextScenariosTest` were:
- `P.MM.01.MSG.020` (`SOURCE_ROW.24`, `31`, `33`) and `P.MM.01.MSG.031` (`SOURCE_ROW.32`, `33`): **5 semantically equivalent requirements** duplicating `MSG.020.SOURCE_ROW.5`/`12`/`14` and `MSG.031.SOURCE_ROW.12`/`13`. Implemented `kind: "equivalent_rule_alias"` in `rules_engine.py` (`evaluate_all` / `_resolve_equivalent_alias`) and replaced `.DEFERRED` entries with `.ALIAS` traceability links without re-executing predicates or deleting `business_rules`. Both `MSG.020` and `MSG.031` are now complete (`37/41`).
- Remaining 4 incomplete messages (`6` blocked evaluations, down from `11`):
  - `P.MM.01.MSG.001` (`SOURCE_ROW.37.DEFERRED`) and `P.MM.01.MSG.002` (`INHERITED.001.SOURCE_ROW.37.DEFERRED`): blocked by missing official classifiers `P.CLS.109` and `P.CLS.112`.
  - `P.MM.01.MSG.001` (`SOURCE_ROW.46.DEFERRED`), `P.MM.01.MSG.002` (`INHERITED.001.SOURCE_ROW.46.DEFERRED`), `P.MM.01.MSG.034` (`SOURCE_ROW.26.DEFERRED`), and `P.MM.01.MSG.035` (`INHERITED.034.SOURCE_ROW.26.DEFERRED`): `GAP-REQ-183` preserved as required (`DosageUnitMeasure/@SubstanceMeasureCode` vs `SubstanceMeasure/@SubstanceMeasureCode` normative ambiguity).

## Batch 29. Edition Matrix, Native GUI & Statistics

- **Edition Matrix**: `codex_reports/OP26_P_MM_01/BATCH_26_30/BATCH29_EDITION_MATRIX.csv`
  - `1.1.0` (28 messages): `25/28` model roundtrip & component validation (3 legacy normative conflicts unchanged).
  - `1.3.0` (41 messages, `DevelopmentCatalogHarness`): `41/41` roundtrip & component validation with coherent context; `37/41` context-aware validation complete.
- **Native GUI (`cocoa`)**: `env -u QT_QPA_PLATFORM .venv/bin/pytest eaeu_xml/tests/test_production_window.py` passed `10/10` on macOS `cocoa` platform. (Manual human click-through was not performed.)
- **Standalone Evaluation Statistics (`1078 -> 1082`)**:
  - `1078 -> 1082` (`+4`): `P.MM.01.MSG.028.yaml` gained `+4` structured rules (`23 -> 27`) between `60ae85a7` and `a2f6bd2c`.
  - Batch 28 replaced 5 `.DEFERRED` entries (`MSG.020` 24/31/33, `MSG.031` 32/33) with 5 `equivalent_rule_alias` traceability links (`1082` total unchanged).
  - Current standalone counts: `PASS=934`, `NOT_APPLICABLE=117`, `EXTERNAL_CONTEXT=31`, total `1082` (`FAIL=0`, `ERROR=0`, `UNSUPPORTED_RULE=0`).

## Batch 30. Regression & Finite Blockers

| Metric | Before | After |
|---|---:|---:|
| OP26 process-package failed | 72 | 0 |
| OP26 process-package passed | 118 | 121 (2433 subtests) |
| Backend failed (excl. 5 Qt files) | 0 | 0 |
| Backend passed (excl. 5 Qt files) | 1152 | 1151 (1335 subtests) |
| Qt offscreen passed (5 suites, separate processes) | 39 | 40 |
| v1.1.0 standalone roundtrip | 25/28 | 25/28 |
| v1.3.0 context-aware coherent scenarios | 35/41 | 37/41 |
| PASS | 929 | 934 |
| NOT_APPLICABLE | 117 | 117 |
| EXTERNAL_CONTEXT (standalone) | 36 | 31 |
| Resource / normative blocked evaluations | 11 | 6 |
| UNSUPPORTED_RULE / FAIL / ERROR | 0 / 0 / 0 | 0 / 0 / 0 |
| Classifier bindings | 166 | 166 |
| Native Qt (`cocoa`) `test_production_window.py` | Not confirmed | 10 passed (manual human click-through N/A) |

### Finite Remaining Blockers (External / Normative Only)
1. **Internal software defects**: 0 (exhausted).
2. **Test defects**: 0.
3. **Missing official XSDs**: v1.3.0 import-closed XSDs (`DRAFT_MODEL_NAMESPACE_UNRESOLVED`; `591` QName GAPs; `rseds.eaeunion.org` / `eomi.eaeunion.org` return HTTP 403).
4. **Missing classifiers**: `P.CLS.109`, `P.CLS.112` (blocking `MSG.001.SOURCE_ROW.37` & `MSG.002.INHERITED.001.SOURCE_ROW.37`; plus 23 other `SOURCE_BLOCKED` entries in `classifier_references.yaml`).
5. **Normative conflicts**: 5 legacy conflicts in v1.1.0 (`NORMATIVE_CONFLICT-001..005` in `MSG.002`, `MSG.023`, `MSG.024`).
6. **DocUUId normative uncertainty**: `DOC_UUID_SHA1_NAME_REPRESENTATION_UNCONFIRMED` (Decision No. 140/2025 para [147] does not specify SHA-1 name encoding or XML canonicalization).
7. **Real external integration**: Production `UnifiedRegistryProvider` / `ProcessHistoryProvider` / SOAP endpoints.
8. **Final acceptance**: Official XSD validation & acceptance sign-off before enabling v1.3.0.
