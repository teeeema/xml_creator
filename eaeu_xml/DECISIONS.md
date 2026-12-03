# Architecture decisions

## 2026-12-02 — conditional predicates require an evaluable source

- A declarative conditional field constraint is applicable only when its
  condition source is present and matches one of the declared values.
- An explicitly non-matching condition is `NOT_APPLICABLE`; a missing or
  otherwise non-evaluable source inside an existing parent/repeatable context
  is `NOT_EVALUATED_EXTERNAL_CONTEXT` and remains incomplete.
- The evaluator must never turn absent context into a passing local predicate.
  This decision is generic and does not infer any P.MM.01 business rule from
  source prose.

Rationale: treating a missing conditional source as a non-match can produce a
false PASS for required/forbidden fields. Fail-closed evaluation preserves the
distinction between proven inapplicability and unavailable normative context.

## 2026-12-02 — component-complete semantic Body roundtrip criterion

- A development roundtrip counts only when generated values pass component
  validation, re-imported values pass component validation, and the imported
  component evaluation is complete (no unsupported/unresolved rule outcomes).
- XML equality is infoset-based: namespace prefixes may differ, while expanded
  QNames, element order, attributes, text and values must remain equivalent.
- This changes diagnostic counting only; it does not relax validator policy,
  resolve unsupported rules, or establish official XSD/normative acceptance.

## 2026-12-02 — isolated development loading for draft editions

- Unpromoted editions are exercised only through `DevelopmentCatalogHarness`,
  which copies one explicit package into a private temporary root and removes
  the production readiness passport from that copy only.
- The harness uses the normal facade with an explicit `allow_unverified_catalog`
  opt-in. The default remains false; production registry/version selection and
  readiness checks remain fail-closed.
- Per-message capability probes report configuration, form/model, Body
  serialize/import/roundtrip, and component-validation availability
  independently. Component success does not mean normative verification,
  official XSD validation, acceptance, or promotion.
- Body import/export is a structure-driven application API for an XML Body root
  or SOAP Envelope; exact QName mapping remains in the generic Body provider.

Rationale: an unpromoted package needs real form/model/XML development coverage
without becoming visible to production discovery or weakening its readiness
gate. A temporary copy also prevents test markings/passport edits from touching
the source edition.

## 2026-12-02 — classifier bindings resolve from the selected message rules

- A classifier select and its runtime code validation must use the same exact
  `CLASSIFIER` rule binding for the selected message and structure field.
- The projection matches only the rule's declared target against the structure's
  canonical field path (allowing the documented root-prefixed form); it must not
  infer bindings from an XML local name, another field, or mere package-wide
  snapshot availability.
- More than one distinct classifier ref for a field is ambiguous and must not
  merge datasets or silently choose one.
- This is a generic runtime integration decision only. It adds no normative
  classifier assignments and does not affect package readiness or promotion.

Rationale: source-traced message rules already carry classifier refs, while
some external structure rows do not repeat that metadata. Resolving once from
the exact rule target lets the form, validation, XML generation and import
round-trip share the same binding without fabricating StructureDefinition data.

## 2026-12-02 — Evidence-only, fail-closed XSD lookup for OP26

- RSEDS XSD artifacts are treated as provenance evidence, not as an automatic normative binding.
- A schema may be returned only when the captured artifact has the expected known root, exact namespace and exact version, is inside the evidence `schemas/` directory, is not a symlink, and matches the recorded SHA-256.
- A v1.2.0 healthcare schema must never be relabelled or used as a v1.3.0 schema. Unknown or mismatched evidence resolves to no schema; hash drift raises a fail-closed error.
- The resolver does not perform XSD validation and does not change the v1.3.0 readiness gate. Full XML/XSD validation remains an acceptance-stage task after authoritative applicability and import closure are established.

Rationale: the captured bundle contains exact R.006/R.007 and R.017/R.022 artifacts, but the five healthcare root artifacts are v1.2.0 while the local OP26 source trees are v1.3.0. Silent substitution would violate the source-to-model-to-code traceability rule.

## 2026-12-02 — Generated enum/classifier intersection is order-independent

- Test-data generation must satisfy the intersection of explicit ENUM and
  CLASSIFIER constraints for a field, plus the field's declared allowed values.
- Later literal/test-data generation passes must not overwrite that candidate
  with a value outside the intersection. Caller-supplied values remain untouched
  and are evaluated normally by validation.
- An empty intersection is not converted into PASS or a fabricated value; the
  structured validator remains authoritative.

Rationale: MSG.024 has source-backed enum and classifier constraints on the same
field. Sequential generation allowed an unrelated literal rule to overwrite a
valid intersection candidate, causing a false test-fixture failure.
