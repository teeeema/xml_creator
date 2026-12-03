# Unresolved normative rules and applicability

## 2026-12-02 — conditional source availability is not applicability

- A missing condition field in a repeated parent instance is not evidence that
  a conditional requirement is false. The generic evaluator blocks it as
  `NOT_EVALUATED_EXTERNAL_CONTEXT`; only an explicit non-matching value yields
  `NOT_APPLICABLE`.
- This runtime distinction does not resolve any P.MM.01 source row or GAP and
  does not add a process-specific condition. The affected normative source
  rows remain subject to their existing source/QName/context limitations.

## 2026-12-02 — OP26 v1.3.0

- Effective base/healthcare model versions and 591 expanded QName resolutions remain unresolved in the v1.3.0 profile.
- The RSEDS evidence package does not prove v1.3.0 applicability for the five healthcare XSDs because the captured files are v1.2.0. R.006/R.007 remain symbolic `Y.Y.Y` in the source inventory; R.017/R.022 evidence is not by itself an OP26 binding.
- GAP-REQ-183 remains deferred. `SubstanceMeasureCode` occurs under both `DosageUnitMeasure` and `SubstanceMeasure`; the authoritative rule-to-occurrence mapping is not unambiguous from the currently captured source.
- MSG.023, MSG.024 and MSG.034 require message-level source binding and full application/XSD evidence beyond component predicate tests. No production closure is asserted.
- `DocUUId` SHA-1 name representation: Decision No. 140/2025 Section 11 (para [133]) specifies ISO/IEC 9834-8 UUIDv5 with nil namespace and SHA-1 checksum of the document file, without explicitly stating lowercase hex vs uppercase hex vs raw 20-byte digest. `doc_uuid.py` uses lowercase 40-char ASCII hex (`hexdigest()`).
- The later amendment chain and complete official version inventory after Decisions 140/2025 and 77/2026 remain to be confirmed.

Do not resolve these items by inference from XML examples, local field names, schema filename similarity, or available classifier snapshots.
