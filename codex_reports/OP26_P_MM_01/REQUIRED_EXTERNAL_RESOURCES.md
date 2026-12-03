# OP №26 — required external normative resources

**Status as of 2026-12-02.** This list is limited to external materials that
block source-backed completion. Existing local evidence and the official EEC
legal portal / EAEU NSI portal were inspected; no synthetic schemas or inferred
version bindings are used. Requesting or receiving these resources does not
authorize activating P.MM.01 1.3.0.

## 1. Versioned model dependency bundle for the five healthcare roots

**Request as one versioned, import-closed bundle** for P.MM.01 1.3.0, containing
official XSD payloads, registry identifiers, edition/applicability records, and
all direct/indirect imports/includes.

| Item | Required identifier / expected filename pattern | Target namespace | Directly affected messages | QName rows | Requirement GAP rows* |
|---|---|---|---|---:|---:|
| Healthcare root — registration details | `R.HC.MM.01.001`; `EEC_R_HC_MM_01_DrugRegistrationDetails_v<official>.xsd` | `urn:EEC:R:HC:MM:01:DrugRegistrationDetails:v<official>` | MSG.001, .002, .008, .011, .026 | 301 unresolved effective element QNames | 39 |
| Healthcare root — dossier content | `R.HC.MM.01.003`; `EEC_R_HC_MM_01_DrugRegistrationDocContentDetails_v<official>.xsd` | `urn:EEC:R:HC:MM:01:DrugRegistrationDocContentDetails:v<official>` | MSG.012, .019, .020, .021, .023, .024, .027–.032 | 34 | 80 |
| Healthcare root — registration number request | `R.HC.MM.01.004`; `EEC_R_HC_MM_01_DrugRegistrationNumberRequestDetails_v<official>.xsd` | `urn:EEC:R:HC:MM:01:DrugRegistrationNumberRequestDetails:v<official>` | MSG.013–.015, .025 | 10 | 3 |
| Healthcare root — application review and registration dossier | `R.HC.MM.01.006`; `EEC_R_HC_MM_01_DrugApprovalApplicationRegistrationDossierDetails_v<official>.xsd` | `urn:EEC:R:HC:MM:01:DrugApprovalApplicationRegistrationDossierDetails:v<official>` | MSG.016, .017, .022, .033–.036, .040, .042 | 215 | 77 |
| Healthcare root — registration status | `R.HC.MM.01.007`; `EEC_R_HC_MM_01_DrugRegistrationStatusDetails_v<official>.xsd` | `urn:EEC:R:HC:MM:01:DrugRegistrationStatusDetails:v<official>` | MSG.007, .010, .039, .041 | 11 | 6 |

\*Requirement GAP counts are rows in `GAP_REGISTER.csv` whose identifier begins
`REQ-`, grouped by their single `STRUCTURE`; they total 205 for the five roots.
They are not QName rows or classifier-dependency rows. The other six requirement
rows are attached to R.006; R.007 has none in the current requirement register.

**Normative root identity vs. XSD evidence status.** For OP26 v1.3.0, the
normative root identity for `R.HC.MM.01.006` is
`DrugApprovalApplicationRegistrationDossierDetails`, namespace
`urn:EEC:R:HC:MM:01:DrugApprovalApplicationRegistrationDossierDetails:v1.3.0`,
and filename
`EEC_R_HC_MM_01_DrugApprovalApplicationRegistrationDossierDetails_v1.3.0.xsd`.
The nested `hccdo:DrugApprovalApplicationDetails` remains a child payload and
must not be substituted for the document root. This identity confirmation is
separate from receipt of an official schema payload, its applicability record,
and a compiled import closure.

**Current evidence status.** The local RSEDS evidence bundle contains
each healthcare root only at v1.2.0 and healthcare model modules at v1.4.0;
separate v1.4.3 modules occur in R.017/R.022 bundles. This does not establish
which editions are normative dependencies of OP26 1.3.0. No v1.2.0 root has
been rebound as v1.3.0. For `.006`, the local captured v1.2.0 artifact still
has a different root identity and is not evidence for the corrected v1.3.0
root. For the other roots, the normative identity is recorded in the source
inventory; that does not prove payload applicability. The authoritative model
URI/version mapping and official root/XSD payloads are still required. Exact files examined are listed
under `V130_RSEDS_EVIDENCE_20261103/zips/` and `schemas/`; the local
`xsd_catalog.json` contains each payload's targetNamespace, declared version,
imports, SHA-256, size, and globals.

**Please ask the EEC/RSEDS maintainer for:** (1) official registry record ID and
download URL for each root and model XSD; (2) exact revision/approval/effective
date; (3) the official P.MM.01 1.3.0 dependency mapping, including whether model
versions differ from process version; (4) complete import closure for `M.CDO`,
`M.SDO`, `M.HC-CDO`, `M.HC-SDO`, and `M.CDT`/base data types, including exact
namespace URIs and schemaLocations; (5) confirmation that no later amendment
supersedes those records; and (6) official sample or test vectors suitable for
positive/negative validation.

**Sources checked:** official EEC legal-portal records and downloaded PDF/ZIP
attachments for Decision No. 140 of 24.12.2025 (published 26.12.2025, effective
25.01.2026; [record](https://docs.eaeunion.org/documents/446/10427/)) and
Decision No. 77 of 29.06.2026 (published 01.07.2026, effective 31.07.2026;
[record](https://docs.eaeunion.org/documents/463/10765/)); local payload hashes
match the files downloaded from the official PDF URLs. The official attachment
ZIPs contain the process amendment and the OP26 v1.3.0 source material, but do
not provide an official import-closed XSD package. The official EAEU NSI portal
record for classifier 2044 was also checked: 83 items, last updated 08.12.2024,
with an unauthenticated REST API documented at [NSI 2044](https://nsi.eaeunion.org/portal/2044).
The date-stamped local classifier snapshot is evidence of a captured dataset,
not a version/applicability binding to every OP26 occurrence.

Captured RSEDS ZIPs/schema payloads/catalog, Git history, all local XSD/ZIP
archives, and targeted searches were checked. Direct browser and curl attempts
to `https://rseds.eaeunion.org/ru` and `https://eomi.eaeunion.org/` failed with
transport/TLS errors; targeted web searches did not locate the required exact
OP26 XSD filenames. Earlier network attempts are retained under
`V130_STAGE3/verification/`. Transport failure or failed search is not evidence
that official artifacts do not exist.

**Blocked artifacts:** all seven local v1.3.0 structure trees remain without
normative schema validation; the five healthcare roots above block 571 of the
591 unresolved element QName rows. The remaining 20 rows belong to R.006/R.007.
Affected requirement GAPs include requirement-to-field occurrence/type
interpretation in those messages; see `V130_STAGE3/GAP_REGISTER.csv`, IDs
`NS-R.HC.MM.01.*-*` and `REQ-*` for exact paths/source rows. The 591 exact rows,
including parent path, local name, source prefix, expected type, and requirement
source trace, are in `V130_STAGE3/QNAME_RESOLUTION.csv`.

## 2. Baseline model XSD set for R.006 and R.007

| Item | Required identifier / expected filename | Expected target namespace | Messages | QName rows | Requirement GAP rows* |
|---|---|---|---|---:|---:|
| Processing result | `R.006`; `EEC_R_ProcessingResultDetails_v<approved>.xsd` | `urn:EEC:R:ProcessingResultDetails:v<approved>` | MSG.004, .009, .018 | 10 | 6 |
| Resource status | `R.007`; `EEC_R_ResourceStatusDetails_v<approved>.xsd` | `urn:EEC:R:ResourceStatusDetails:v<approved>` | MSG.005, .006, .037, .038 | 10 | 0 |

\*Same requirement-row counting method as section 1. R.006's six requirement
rows currently map to MSG.009's source/context rules.

The OP26 source records these root versions as `Y.Y.Y` and base model imports
as `X.X.X`; do not replace placeholders with the captured RSEDS v1.0.11 roots
without an official applicability record. Captured v1.0.11 R.006/R.007 XSDs
have hashes and imports in the local catalog, but no OP26 binding is confirmed.
Request the effective root versions, exact M.CDO/M.SDO/M.CDT versions, and
official statement linking them to the relevant P.MM.01 edition. Exact unresolved
rows are in `QNAME_RESOLUTION.csv` for structures R.006/R.007.

## 3. Normative amendment history and effective message inventory

Request the complete official amendment chain for P.MM.01 after Decisions
140/2025 and 77/2026 (including amendment IDs, publication/effective dates,
repeal/transitional provisions, and consolidated text). The current v1.3.0
catalog has 41 messages; v1.1.0 has 28. Local records establish the imported
140/2025 and 77/2026 scope but not completeness of later amendments. This blocks
normative verification of all versioned message, operation, transaction,
requirement, classifier and structure inventories, and the claim that 1.3.0 is
the current official edition. The relevant consolidated source and amendment
schedule should be provided as official PDF/Word plus their attachment hashes.
The message matrix lists 41/41 as `PARTIAL_NOT_READY`, with
`NOT_EXECUTED_NO_OFFICIAL_SET` for official XSD validation and
`BLOCKED_READINESS_GATE` for application E2E. Component synthetic positive tests
are not full-message acceptance. v1.1.0 remains the default and is not to be
replaced while amendment history or the new-edition gate remains unresolved.

## 4. GAP-REQ-183 — `SubstanceMeasureCode` occurrence and decision rule

Request the authoritative occurrence mapping and rule interpretation for
`SubstanceMeasureCode` / `SubstanceMeasureName` in both paths:

- `.../DrugDosageUnitDetails/DosageUnitMeasure/@SubstanceMeasureCode`;
- `.../DrugSubstanceDetails/SubstanceMeasure/@SubstanceMeasureCode`.

Existing Decision 77/2026 source text refers to the shared attribute, but does
not disambiguate which occurrence(s) the conditional “другое” naming rule
governs. Ask for an official corrigendum, interpretive response, or table/field
mapping that explicitly identifies the branch(es), classifier reference,
codeListId, and condition. The current field names are insufficient to choose.
Blocked GAP: `GAP-REQ-183` / MSG.034 source row 26 and any inherited
MSG.035 requirement. This is separate from the unresolved healthcare XSD
version bundle above.

## 5. Counted GAP inventory and internal scope still open

The Stage 3 GAP register has 851 rows separated as 591 QName (`NS-*`), 211
requirement (`REQ-*`), 39 classifier dependency (`CLS-*`), 7 XSD closure
(`XSD-*`), 1 history, 1 E2E, and 1 regression row. Do not add these types and
call the result a requirement count; the 211 requirement rows are the scoped
requirement denominator. Seven requirements are `COMPONENT_VERIFIED`, but remain
within the 211 incomplete rows until official XSD/message/application evidence
exists.

Message validation matrix coverage is 41/41 partial/not ready; official XSD was
not executed for any, application E2E remains gated for all, and GUI coverage
is only `PASS_LEGACY_ONLY_DRAFT_READ_ONLY_METADATA`. Existing local tests cover
component XML/body generation, facade/controller, repeatable/nested field
projection, classifier runtime, XML persistence/restore and version selection.
They do not prove all 41 messages through import/edit/export and GUI on both
editions. The current validation plan explicitly leaves whole-repository
backend/GUI regression, all-message application E2E, import/export acceptance,
full official-XSD positive/negative cases, and v1.1.0 cross-regression
unexecuted. Only these remaining local tasks that can be completed without
inventing semantics should be attempted; neither the readiness gate nor active
version may be changed to make tests pass.

## 6. Other external runtime evidence (non-XSD)

The 211 incomplete requirement rows comprise 120 `NEEDS_NORMATIVE_INTERPRETATION`,
37 `BLOCKED_OFFICIAL_DATASET_OR_BINDING`, 22
`NOT_IMPLEMENTED_AVAILABLE_CLASSIFIER_BINDING`, 11 `BLOCKED_EXTERNAL_RESOURCE`,
10 `PARTIALLY_IMPLEMENTED`, 3 `NOT_IMPLEMENTED_LOCAL_CONSTRAINT`, and 1
`NOT_IMPLEMENTED_HEADER_CONTEXT`. Seven additional rows are `COMPONENT_VERIFIED`;
they are not acceptance closures. Separately, all 39 classifier-dependency rows
are `BLOCKED_OFFICIAL_DATASET_OR_BINDING`. The requirement rows and classifier
dependencies are not all blocked by the XSD resources above. Their exact per-row classification is in
`V130_STAGE3/GAP_REGISTER.csv`; do not count the 591 QName rows or 39 classifier
dependencies as requirement rows. Further external requests should be made only
for GAPs explicitly marked `BLOCKED_EXTERNAL_RESOURCE`, missing official dataset
or source interpretation. In particular, MSG.009 response-code rules need an
authoritative transaction outcome/context contract; MSG.014 and MSG.033 header
correlation rules need the official cross-message/header context contract;
document UUID calculation needs the exact version of section 11 algorithm and
its byte/encoding input definition. These must not be simulated as user-entered
fields or inferred from example XML.

## 7. Required package format from the external maintainer

For every XSD/model item above, request a single archive preserving the official
relative filenames and schemaLocations, plus a signed/official catalog with
record ID, edition, targetNamespace, root global element, direct imports and
includes, effective dates, source URL, retrieval/publication timestamp, and
SHA-256 for every payload. Include an explicit P.MM.01 edition-to-model/XSD
applicability statement. This lets the existing fail-closed XSD evidence
resolver be extended without version guessing or replacing the captured
evidence.
