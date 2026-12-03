# OP №26 source and evidence registry

| Source / artifact | Scope | Status / use |
|---|---|---|
| Commission Decision No. 122 | Original P.MM.01 process basis | Historical source; verify consolidated effect in official text before final version history |
| Commission Decision No. 140 of 2025 | Edition tables, structures, classifiers and requirements | Imported source; exact official attachment references are recorded in catalog `source_refs` |
| Commission Decision No. 77 of 2026 | Amendments to message/structure/rule tables | Imported source; later amendment chain remains unconfirmed |
| Official legal portal records for Decisions No. 140/2025 and 77/2026 | Publication and effective dates; official PDF and Word ZIP attachment links | Rechecked 2026-12-02; downloaded PDF hashes match the retained local files. 140: published 2025-12-26, effective 2026-01-25. 77: published 2026-07-01, effective 2026-07-31. These two records do not prove the amendment chain is complete. |
| Local order No. 68 PDF | Local source `P.MM.01_OP_26/normative_sources/err_22042022_68_doc.pdf` | Archived source; scope/applicability must be confirmed against official consolidated materials |
| RSEDS evidence bundle, 2026-11-03 | 9 ZIP packages, 17 XSD artifacts, catalog, namespaces, imports, SHA-256 | Untracked evidence retained; not an authority to relabel schemas or infer applicability |
| NSI 2044 snapshot, 2026-10-23 | 83 values; official version ID `a9e5887b-50fb-4711-ab19-1c5b8b9caef1`; SHA-256 `f494160f498cd06b81c112b07ae26be18af9445bc56edfa3063e82b19798c5ad` for total artifact | Complete dated snapshot in classifier evidence; branch-level rule binding remains under review |
| Official EAEU NSI 2044 page | Public registry record, 83 elements, last updated 2024-12-08; public REST API documentation is linked from the portal | Rechecked 2026-12-02 at `https://nsi.eaeunion.org/portal/2044`; confirms the resource exists, but does not resolve `GAP-REQ-183` occurrence mapping or every message/version binding. |
| Official RSEDS / EOMI online sources | Registry XSD/model bundle and applicability metadata | Direct browser/curl attempts failed with transport/TLS errors; exact filename web searches found no results. This is not evidence that records are absent. |
| OP26 Stage 3 GAP register | 851 contextual entries (as recorded in prior stage evidence) | Primary current gap inventory; do not equate locally tested predicates to full acceptance |
| OP26 Stage 3 Rules coverage | 481 scoped requirement rows | 270 fully covered, 10 partial, 71 source/external-context, 130 not implemented per retained report |
| OP26 Stage 3 QName resolution | Effective expanded model QName audit | 591 unresolved rows per retained report |

URLs used by recorded source references: `https://docs.eaeunion.org/documents/446/10427/` (Decision 140 record) and `https://docs.eaeunion.org/documents/463/10765/` (Decision 77 record). This registry distinguishes official legal text, derived catalog data, dated snapshots and technical evidence. Technical bundle presence is not itself proof of a normative binding.
