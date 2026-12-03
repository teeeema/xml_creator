import base64
import binascii
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Mapping
from eaeu_xml.process_packages.doc_uuid import (
    DOC_UUID_NORMATIVE_BLOCKER,
    compute_doc_uuid_from_base64,
    compute_doc_uuid_from_xml,
    is_matching_doc_uuid,
)
from eaeu_xml.process_packages.value_context import MISSING, at_context, contexts as value_contexts, present, leaf_values, field_filled, node_values


class RuleStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_EVALUATED = "NOT_EVALUATED"
    ERROR = "ERROR"
    NOT_EVALUATED_EXTERNAL_CONTEXT = "NOT_EVALUATED_EXTERNAL_CONTEXT"
    NOT_EVALUATED_EXTERNAL_REFERENCE = "NOT_EVALUATED_EXTERNAL_REFERENCE"
    UNSUPPORTED_RULE = "UNSUPPORTED_RULE"
    # Precise semantic aliases retained alongside the established wire values.
    BLOCKED_MISSING_CONTEXT = "NOT_EVALUATED_EXTERNAL_CONTEXT"
    BLOCKED_MISSING_RESOURCE = "NOT_EVALUATED_EXTERNAL_REFERENCE"
    UNSUPPORTED = "UNSUPPORTED_RULE"


@dataclass(frozen=True)
class RuleEvaluation:
    rule_id: str | None
    status: RuleStatus
    message: str
    source_refs: tuple[Mapping[str, Any], ...] = ()
    normative_uncertainty: str | None = None


@dataclass(frozen=True)
class RuleContext:
    path: str
    indexes: tuple[int, ...]
    fields: Mapping[str, Any]


class StructuredRuleEvaluator:
    def __init__(
        self,
        classifier_values=None,
        *,
        complex_paths=None,
        optional_local_paths=(),
        complete_local_document=False,
        external_context=None,
        strict_normative_mode=False,
    ):
        self.classifier_values = classifier_values or {}
        self._complex_paths = None if complex_paths is None else frozenset(complex_paths)
        self.optional_local_paths = frozenset(optional_local_paths)
        self.complete_local_document = bool(complete_local_document)
        self.external_context = external_context
        self.strict_normative_mode = bool(strict_normative_mode)

    def evaluate_all(self, rules, values):
        results: list[RuleEvaluation | None] = [None] * len(rules)
        by_id: dict[str, RuleEvaluation] = {}
        alias_indices: list[int] = []
        for idx, rule in enumerate(rules):
            if rule.get("kind") == "equivalent_rule_alias":
                alias_indices.append(idx)
                continue
            ev = self.evaluate(rule, values)
            results[idx] = ev
            if ev.rule_id:
                by_id[ev.rule_id] = ev
        for idx in alias_indices:
            rule = rules[idx]
            ev = self._resolve_equivalent_alias(rule, by_id)
            results[idx] = ev
            if ev.rule_id:
                by_id[ev.rule_id] = ev
        return tuple(results)

    def _resolve_equivalent_alias(self, rule, by_id: dict[str, RuleEvaluation]) -> RuleEvaluation:
        target_ids = tuple(rule.get("equivalent_to_rule_ids") or ())
        if not target_ids or any(tid not in by_id for tid in target_ids):
            return self.out(
                rule,
                RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                "Equivalent target predicate(s) missing for traceability resolution.",
            )
        target_evals = [by_id[tid] for tid in target_ids]
        failed = [ev for ev in target_evals if ev.status == RuleStatus.FAIL]
        if failed:
            return self.out(
                rule,
                RuleStatus.FAIL,
                f"Equivalent predicate(s) failed: {', '.join(ev.rule_id or '' for ev in failed)}.",
            )
        for blocked_status in (
            RuleStatus.NOT_EVALUATED_EXTERNAL_REFERENCE,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
            RuleStatus.UNSUPPORTED_RULE,
        ):
            blocked = [ev for ev in target_evals if ev.status == blocked_status]
            if blocked:
                return self.out(
                    rule,
                    blocked_status,
                    f"Equivalent predicate(s) not evaluated: {', '.join(ev.rule_id or '' for ev in blocked)}.",
                )
        if all(ev.status == RuleStatus.NOT_APPLICABLE for ev in target_evals):
            return self.out(
                rule,
                RuleStatus.NOT_APPLICABLE,
                f"Equivalent predicate(s) not applicable: {', '.join(target_ids)}.",
            )
        return self.out(
            rule,
            RuleStatus.PASS,
            f"Traced to equivalent predicate(s): {', '.join(target_ids)}.",
        )

    def evaluate(self, rule, values):
        kind = rule.get("kind")
        if kind == "equivalent_rule_alias":
            return self.out(
                rule,
                RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                "Equivalent rule alias requires evaluate_all context.",
            )
        if kind == "external_context_constraint":
            return self._evaluate_external_context_constraint(rule, values)

        external_statuses = {
            "EXTERNAL_CONTEXT_REQUIRED": RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
            "EXTERNAL_REFERENCE_REQUIRED": RuleStatus.NOT_EVALUATED_EXTERNAL_REFERENCE,
        }
        evaluation_status = rule.get("evaluation_status")
        if evaluation_status in external_statuses:
            status = external_statuses[evaluation_status]
            reason = rule.get("diagnostic", "External dependency required.")
            return self.out(rule, status, reason)
        if evaluation_status == "UNRESOLVED_NORMATIVE_REQUIREMENT":
            return self.out(rule, RuleStatus.UNSUPPORTED_RULE,
                            rule.get("diagnostic", "Unresolved normative requirement has no executable predicate."))

        kind = rule.get("kind")
        if kind == "field_constraint":
            target = rule["target"]
            contexts = value_contexts(values, rule.get("ancestors", ()))
            if rule.get("condition") and not contexts:
                condition = rule["condition"]
                ancestors = rule.get("ancestors", ())
                if (
                    "min_occurs" in condition
                    and ancestors
                    and condition.get("target") == ancestors[-1]
                    and value_contexts(values, ancestors[:-1])
                ):
                    return self.out(
                        rule,
                        RuleStatus.NOT_APPLICABLE,
                        "Conditional field constraint min_occurs not reached.",
                    )
                if (
                    self.complete_local_document
                    and ancestors
                    and ancestors[-1] in self.optional_local_paths
                    and (len(ancestors) == 1 or value_contexts(values, ancestors[:-1]))
                ):
                    return self.out(
                        rule,
                        RuleStatus.NOT_APPLICABLE,
                        "Conditional field constraint optional parent is absent in complete document.",
                    )
                return self.out(
                    rule,
                    RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                    "Conditional field constraint parent context is missing.",
                )
            condition_applicable = False
            for context in contexts:
                condition = rule.get("condition")
                if condition:
                    matched = self._field_condition_matches(condition, values, context)
                    if matched is None:
                        return self.out(
                            rule,
                            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                            "Conditional field constraint source is missing in this context.",
                        )
                    if not matched:
                        continue
                    condition_applicable = True
                else:
                    condition_applicable = True
                raw = at_context(values, target, context)
                operation = rule["operation"]
                if operation == "AT_LEAST_ONE":
                    passed = any(field_filled(values, path, context) for path in rule["targets"])
                    if not passed: return self.out(rule, RuleStatus.FAIL, rule.get("diagnostic", "At least one field is required."))
                    continue
                if operation in {"UNIQUE", "POSITIONAL_VALUES"}:
                    items = list(leaf_values(raw)) if raw is not MISSING else []
                    if operation == "UNIQUE":
                        supplied = [str(v) for v in items if v is not None]
                        passed = len(supplied) == len(set(supplied))
                    else:
                        passed = bool(items) and all(str(v) == (rule["first_value"] if i == 0 else rule["other_value"])
                                                     for i, v in enumerate(items))
                    if not passed: return self.out(rule, RuleStatus.FAIL, rule.get("diagnostic", operation))
                    continue
                exists = present(values, target, context)
                items = node_values(values, target, context)
                if operation == "CLASSIFIER":
                    allowed = self.classifier_values.get(rule["classifier_ref"])
                    if allowed is None:
                        return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_REFERENCE, "Classifier snapshot unavailable.")
                    passed = all(str(v) in allowed for v in leaf_values(items))
                elif operation == "REQUIRED":
                    passed = bool(items) and (rule.get("container") or all(v is not None and (not isinstance(v, str) or bool(v.strip())) for v in leaf_values(items)))
                elif operation == "FORBIDDEN":
                    passed = not items
                elif operation == "CARDINALITY":
                    passed = rule.get("min_occurs", 0) <= len(items) and (rule.get("max_occurs") is None or len(items) <= rule["max_occurs"])
                elif operation in {"ENUM", "FIXED"}:
                    allowed = rule.get("allowed_values", [rule.get("value")])
                    passed = (bool(items) or operation == "ENUM") and all(("1" if v is True else "0" if v is False else str(v)) in allowed for v in leaf_values(items))
                else:
                    return self.out(rule, RuleStatus.UNSUPPORTED_RULE, "Unsupported field constraint.")
                if not passed:
                    return self.out(rule, RuleStatus.FAIL, rule.get("diagnostic", f"{operation}: {target}"))
            if rule.get("condition") and not condition_applicable:
                return self.out(rule, RuleStatus.NOT_APPLICABLE, "Conditional field constraint does not apply.")
            return self.out(rule, RuleStatus.PASS, rule.get("diagnostic", "Field constraint evaluated in parent contexts."))
        if kind in {"cardinality", "presence", "fixed_value"}:
            value = values.get(rule.get("target"))
            count = len(value) if isinstance(value, list) else int(value is not None)

            if kind == "cardinality":
                minimum = rule.get("min_occurs", 0)
                maximum = rule.get("max_occurs")
                passed = minimum <= count and (maximum is None or count <= maximum)
            elif kind == "presence":
                required = rule.get("state") == "REQUIRED"
                passed = (self._target_is_filled(rule.get("target"), None, values)
                          if required else rule.get("target") not in values)
            else:
                passed = self._fixed_value_equal(value, rule.get("value"))

            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            return self.out(rule, status, "Rule evaluated.")

        if kind == "selection_cardinality":
            try:
                if "when" in rule and not self.evaluate_condition(rule["when"], None, values):
                    return self.out(rule, RuleStatus.NOT_APPLICABLE, "Selection cardinality condition does not apply.")
                selected_items = self.select(rule["selector"], values)
                count = len(selected_items)
                minimum = rule.get("min_occurs", 0)
                maximum = rule.get("max_occurs")
                passed = minimum <= count and (maximum is None or count <= maximum)
            except (KeyError, TypeError, ValueError):
                passed = False
            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            return self.out(rule, status, "Selection cardinality evaluated.")

        if kind == "conditional_presence":
            try:
                scope_items = self._select_contexts(rule["scope"], values, apply_where=False)
                target = rule["target"]
                forbidden = rule["state"] == "FORBIDDEN"
                passed = True
                for item in scope_items:
                    if not self.evaluate_condition(rule["condition"], item, values):
                        continue
                    target_is_present = (self._target_value(target, item, values) is not None
                                         if forbidden else self._target_is_filled(target, item, values))
                    if target_is_present == forbidden:
                        passed = False
                        break
            except (KeyError, TypeError, ValueError):
                passed = False
                applicable = True
            else:
                applicable = any(self.evaluate_condition(rule["condition"], item, values)
                                 for item in scope_items)
            if not applicable:
                return self.out(rule, RuleStatus.NOT_APPLICABLE, "Conditional presence condition does not apply.")
            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            message = "Conditional presence evaluated." if passed else "Conditional presence failed."
            return self.out(rule, status, message)

        if kind == "conditional_fixed_value":
            try:
                scope_items = self._select_contexts(rule["scope"], values, apply_where=False)
                passed = True
                for item in scope_items:
                    if not self.evaluate_condition(rule["condition"], item, values):
                        continue
                    target_value = self._target_value(rule["target"], item, values)
                    if target_value is None or target_value != rule.get("value"):
                        passed = False
                        break
            except (KeyError, TypeError, ValueError):
                passed = False
                applicable = True
            else:
                applicable = any(self.evaluate_condition(rule["condition"], item, values)
                                 for item in scope_items)
            if not applicable:
                return self.out(rule, RuleStatus.NOT_APPLICABLE, "Conditional fixed-value condition does not apply.")
            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            message = "Conditional fixed value evaluated." if passed else "Conditional fixed value failed."
            return self.out(rule, status, message)

        if kind == "for_each":
            try:
                contexts = self._select_contexts(rule["selector"], values)
                passed = all(
                    self._assertion_passes(assertion, context, values)
                    for context in contexts
                    for assertion in rule["assertions"]
                )
            except (KeyError, TypeError, ValueError):
                passed = False
            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            message = "For-each evaluated." if passed else "For-each assertion failed."
            return self.out(rule, status, message)

        if kind == "aggregate_comparison":
            try:
                left_value = self.agg(rule["left"], values)
                right_value = self.agg(rule["right"], values)
                passed = self.c(left_value, rule["operator"], right_value)
            except (InvalidOperation, KeyError, ValueError, TypeError):
                passed = False

            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            return self.out(rule, status, "Aggregate comparison evaluated.")

        if kind == "comparison":
            try:
                left_value = values.get(rule["left"])
                right_key = rule.get("right")
                right_value = values.get(right_key, rule.get("right_value"))
                passed = self._compare(
                    left_value,
                    rule["operator"],
                    right_value,
                    rule.get("value_type"),
                    offset_months=rule.get("offset_months", 0),
                )
            except (KeyError, TypeError, ValueError):
                passed = False

            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            return self.out(rule, status, "Comparison evaluated.")

        if kind == "cross_instance_comparison":
            try:
                if "when" in rule and not self.evaluate_condition(rule["when"], None, values):
                    return self.out(rule, RuleStatus.PASS, "Cross-instance comparison condition does not apply.")
                left_operand = rule["left"]
                right_operand = rule["right"]
                operator = rule["operator"]

                left_items = self._select_contexts(left_operand["selector"], values)
                right_items = self._select_contexts(right_operand["selector"], values)

                if len(left_items) != 1 or len(right_items) != 1:
                    passed = False
                else:
                    left_val = self._context_field_value(left_operand["field"], left_items[0])
                    right_val = self._context_field_value(right_operand["field"], right_items[0])
                    if left_val is None or right_val is None:
                        passed = bool(rule.get("allow_both_missing")) and left_val is None and right_val is None
                    else:
                        passed = self._compare(left_val, operator, right_val, rule.get("value_type"))
            except (KeyError, TypeError, ValueError):
                passed = False

            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            message = "Cross-instance comparison evaluated." if passed else "Cross-instance comparison failed."
            return self.out(rule, status, message)

        if kind == "set_equivalence":
            try:
                left_exists, left_values = self._set_operand_values(rule["left"], values)
                right_exists, right_values = self._set_operand_values(rule["right"], values)
                if not left_exists or not right_exists:
                    passed = bool(rule.get("allow_both_missing")) and not left_exists and not right_exists
                else:
                    passed = frozenset(left_values) == frozenset(right_values)
            except (KeyError, TypeError, ValueError):
                passed = False

            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            return self.out(rule, status, "Set equivalence evaluated.")

        if kind == "decoded_binary_length":
            try:
                value = self._target_value(rule["target"], None, values)
                decoded_length = self._decoded_binary_byte_length(value)
                passed = self.c(decoded_length, rule["operator"], rule["byte_length"])
            except (KeyError, TypeError, ValueError):
                passed = False

            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            return self.out(rule, status, "Decoded binary length evaluated.")

        if kind == "group_distinctness":
            try:
                contexts = self._select_contexts(rule["selector"], values)
                passed = True
                scopes = self._select_contexts(rule["scope"], values) if "scope" in rule else [None]
                for scope in scopes:
                    scoped_contexts = contexts
                    if scope is not None:
                        prefix = scope.path + "/"
                        scalar_scope = len(self._contexts_for_path(scope.path, values)) == 1
                        scoped_contexts = [
                            context
                            for context in contexts
                            if context.path.startswith(prefix)
                            and (scalar_scope or context.indexes[:len(scope.indexes)] == scope.indexes)
                        ]

                    groups = {}
                    for context in scoped_contexts:
                        key = self._context_field_value(rule["group_by"], context)
                        if key is None:
                            continue
                        groups.setdefault(key, []).append(context)

                    for group in groups.values():
                        if len(group) < 2:
                            continue
                        distinguish_by = rule["distinguish_by"]
                        if any(
                            not any(self._context_field_value(field, context) is not None for field in distinguish_by)
                            for context in group
                        ):
                            passed = False
                            break
                        if not any(
                            all(self._context_field_value(field, context) is not None for context in group)
                            and len({self._context_field_value(field, context) for context in group}) == len(group)
                            for field in distinguish_by
                        ):
                            passed = False
                            break
                    if not passed:
                        break
            except (KeyError, TypeError, ValueError):
                passed = False

            status = RuleStatus.PASS if passed else RuleStatus.FAIL
            message = "Group distinctness evaluated." if passed else "Group distinctness failed."
            return self.out(rule, status, message)

        if kind == "doc_uuid_v5":
            return self._evaluate_doc_uuid_v5(rule, values)

        if kind == "value_in_collection":
            return self._evaluate_value_in_collection(rule, values)

        return self.out(rule, RuleStatus.UNSUPPORTED_RULE, "Unsupported structured rule.")

    def _evaluate_value_in_collection(self, rule, values):
        raw_target = self._target_value(rule["target"], None, values)
        target_vals = [
            str(v).strip()
            for v in leaf_values(raw_target)
            if v is not None and str(v).strip()
        ]
        if not target_vals:
            return self.out(
                rule,
                RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                f"Target {rule['target']} is missing for collection membership check.",
            )
        items = self._select_contexts({"collection": rule["collection"]}, values, apply_where=False)
        field_name = rule["collection_field"]
        candidates = {
            str(v).strip()
            for item in items
            for v in leaf_values(self._context_field_value(field_name, item))
            if v is not None and str(v).strip()
        }
        if all(tv in candidates for tv in target_vals):
            return self.out(rule, RuleStatus.PASS, rule.get("diagnostic", "Value matches collection member."))
        return self.out(rule, RuleStatus.FAIL, rule.get("diagnostic", "Value does not match any collection member."))

    def _evaluate_doc_uuid_v5(self, rule, values):
        if self.strict_normative_mode:
            return RuleEvaluation(
                rule_id=rule.get("rule_id"),
                status=RuleStatus.NOT_EVALUATED_EXTERNAL_REFERENCE,
                message=f"{DOC_UUID_NORMATIVE_BLOCKER}: Normative SHA-1 name representation for DocUUId is unconfirmed.",
                source_refs=tuple(rule.get("source_refs") or ()),
                normative_uncertainty=DOC_UUID_NORMATIVE_BLOCKER,
            )
        contexts = value_contexts(values, rule.get("ancestors", ()))
        if not contexts:
            return self.out(
                rule,
                RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                "DocUUId parent context is missing.",
            )
        target = rule["target"]
        binary_source = rule.get("binary_source")
        xml_sources = rule.get("xml_sources") or ()
        for context in contexts:
            actual_items = node_values(values, target, context)
            actual_leaf = [v for v in leaf_values(actual_items) if v is not None and (not isinstance(v, str) or v.strip())]
            if not actual_leaf:
                return self.out(rule, RuleStatus.FAIL, rule.get("diagnostic", f"REQUIRED {target}"))
            actual_value = str(actual_leaf[0]).strip()
            expected = None
            if binary_source:
                bin_items = [
                    v for v in leaf_values(node_values(values, binary_source, context))
                    if v is not None and (not isinstance(v, str) or v.strip())
                ]
                if bin_items:
                    try:
                        expected = compute_doc_uuid_from_base64(bin_items[0])
                    except (TypeError, ValueError):
                        return self.out(rule, RuleStatus.FAIL, f"Invalid binary payload in {binary_source} for DocUUId.")
            if expected is None and xml_sources:
                for xml_source in xml_sources:
                    xml_items = [
                        v for v in leaf_values(node_values(values, xml_source, context))
                        if v is not None and (not isinstance(v, str) or v.strip())
                    ]
                    if xml_items:
                        try:
                            expected = compute_doc_uuid_from_xml(xml_items[0])
                        except (TypeError, ValueError):
                            return self.out(rule, RuleStatus.FAIL, f"Invalid XML payload in {xml_source} for DocUUId.")
                        break
            if expected is None:
                return self.out(
                    rule,
                    RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                    "Missing source document payload for DocUUId calculation.",
                )
            if not is_matching_doc_uuid(actual_value, expected):
                return self.out(
                    rule,
                    RuleStatus.FAIL,
                    f"DocUUId {actual_value} does not match expected UUIDv5 {expected}.",
                )
        return RuleEvaluation(
            rule_id=rule.get("rule_id"),
            status=RuleStatus.PASS,
            message=f"{rule.get('diagnostic', 'DocUUId matches UUIDv5')} (technical convention: lowercase SHA-1 hex; normative SHA-1 name representation unconfirmed).",
            source_refs=tuple(rule.get("source_refs") or ()),
            normative_uncertainty=DOC_UUID_NORMATIVE_BLOCKER,
        )

    def _field_condition_matches(self, condition, values, context):
        if "all_of" in condition:
            any_unknown = False
            for sub in condition["all_of"]:
                res = self._field_condition_matches(sub, values, context)
                if res is False:
                    return False
                if res is None:
                    any_unknown = True
            return None if any_unknown else True
        if "any_of" in condition:
            any_unknown = False
            for sub in condition["any_of"]:
                res = self._field_condition_matches(sub, values, context)
                if res is True:
                    return True
                if res is None:
                    any_unknown = True
            return None if any_unknown else False
        if "min_occurs" in condition:
            parent_context = tuple(c for c in context if c[0] != condition["target"])
            return len(node_values(values, condition["target"], parent_context)) >= condition["min_occurs"]
        val = at_context(values, condition["target"], context)
        if isinstance(val, list):
            items = [item for item in leaf_values(val) if item is not None]
        elif val is MISSING or val is None:
            items = []
        else:
            items = [val]
        normalized_items = [
            "1" if item is True else "0" if item is False else str(item)
            for item in items
        ]
        # Empty/whitespace strings are unfilled unless explicitly allowed.
        effective_items = [
            norm for norm in normalized_items
            if norm.strip() or norm in condition["allowed_values"]
        ]
        if not effective_items:
            if self.complete_local_document and condition["target"] in self.optional_local_paths:
                return False
            return None
        return any(norm in condition["allowed_values"] for norm in effective_items)

    def select(self, selector, values, all=False):
        return [dict(item.fields) for item in self._select_contexts(selector, values, apply_where=not all)]

    def _select_contexts(self, selector, values, *, apply_where=True, context=None):
        if "collection" in selector:
            collection = selector["collection"]
            contexts = self._contexts_for_path(collection, values)
            raw = values.get(collection)
            if isinstance(raw, list) and self._has_present_leaf(raw):
                contexts = [
                    item for item in contexts
                    if self._value_at(raw, item.indexes) is not None
                ]
            elif collection not in values:
                contexts = [
                    item for item in contexts
                    if any(value is not None for value in item.fields.values())
                ]
        elif "qname" in selector:
            qname = selector["qname"]
            under = selector.get("under")
            paths = set()
            for path in values:
                segments = path.split("/")
                for index, segment in enumerate(segments):
                    if segment != qname:
                        continue
                    candidate = "/".join(segments[:index + 1])
                    if under and candidate != under and not candidate.startswith(under + "/"):
                        continue
                    paths.add(candidate)
            contexts = []
            for path in sorted(paths):
                path_contexts = self._contexts_for_path(path, values)
                raw = values.get(path)
                if isinstance(raw, list) and self._has_present_leaf(raw):
                    path_contexts = [
                        item for item in path_contexts
                        if self._value_at(raw, item.indexes) is not None
                    ]
                elif path not in values:
                    path_contexts = [
                        item for item in path_contexts
                        if any(value is not None for value in item.fields.values())
                    ]
                contexts.extend(path_contexts)
        else:
            raise ValueError("selector requires collection or qname")

        if "parent" in selector:
            parent_selector = selector["parent"]
            if not isinstance(parent_selector, Mapping):
                raise ValueError("parent selector must be a mapping")
            parent_collection = parent_selector.get("collection")
            if not parent_collection:
                raise ValueError("parent selector requires collection")
            child_collection = selector.get("collection")
            if not child_collection:
                raise ValueError("parent-scoped selector requires collection on child")
            if not child_collection.startswith(parent_collection + "/"):
                raise ValueError(
                    f"Parent collection '{parent_collection}' is not an ancestor of '{child_collection}'"
                )
            parent_contexts = self._select_contexts(parent_selector, values, context=context)
            allowed_parent_indexes = {ctx.indexes for ctx in parent_contexts}
            scalar_parent = bool(parent_contexts) and len(self._contexts_for_path(parent_collection, values)) == 1
            contexts = [
                ctx for ctx in contexts
                if scalar_parent or any(ctx.indexes[:len(pidx)] == pidx for pidx in allowed_parent_indexes)
            ]

        if "position" in selector:
            position = selector["position"]
            if position != "last" and (type(position) is not int or position < 1):
                raise ValueError("position must be a positive one-based index or 'last'")
            siblings = {}
            for context in contexts:
                siblings.setdefault((context.path, context.indexes[:-1]), []).append(context)
            contexts = [
                item
                for group in siblings.values()
                for item in ([group[-1]] if position == "last" else group[position - 1:position])
            ]

        relative = selector.get("relative_to_context")
        if relative is not None:
            if context is None:
                raise ValueError("relative_to_context selector requires RuleContext")
            candidate_field = relative["candidate_field"]
            context_field = relative["context_field"]
            current_value = self._context_field_value(context_field, context)
            if current_value is None:
                contexts = []
            else:
                contexts = [
                    item
                    for item in contexts
                    if item.path == context.path
                    and item.indexes[:-1] == context.indexes[:-1]
                    and self._context_field_value(candidate_field, item) is not None
                    and self._compare(
                        self._context_field_value(candidate_field, item),
                        "EQ",
                        current_value,
                        relative["value_type"],
                        offset_months=relative["offset_months"],
                    )
                ]

        where = selector.get("where")
        if apply_where and where:
            contexts = [item for item in contexts if self.evaluate_condition(where, item, values)]
        return contexts

    def _contexts_for_path(self, path, values):
        missing = object()
        raw = values.get(path, missing)
        descendants = [value for key, value in values.items() if key.startswith(path + "/")]

        if raw is missing:
            if not descendants:
                return []
            index_candidates = set()
            for value in descendants:
                index_candidates.update(self._leaf_indexes(value))
            indexes = sorted(index_candidates) or [()]
        elif raw is None:
            if not descendants:
                return []
            indexes = [()]
        else:
            indexes = list(self._leaf_indexes(raw))

        return [RuleContext(path, indexes_, self._context_fields(path, indexes_, values)) for indexes_ in indexes]

    @classmethod
    def _leaf_indexes(cls, value, prefix=()):
        if isinstance(value, list):
            result = []
            for index, item in enumerate(value):
                if isinstance(item, list):
                    result.extend(cls._leaf_indexes(item, prefix + (index,)))
                else:
                    result.append(prefix + (index,))
            return tuple(result)
        return (prefix,)

    @classmethod
    def _has_present_leaf(cls, value):
        if isinstance(value, list):
            return any(cls._has_present_leaf(item) for item in value)
        return value is not None

    @staticmethod
    def _value_at(value, indexes):
        current = value
        for index in indexes:
            if not isinstance(current, list):
                return current
            if index >= len(current):
                return None
            current = current[index]
        return current

    def _context_fields(self, path, indexes, values):
        fields = {}
        if path in values:
            fields["#text"] = self._value_at(values[path], indexes)
        prefix = path + "/"
        for absolute_path, value in values.items():
            if not absolute_path.startswith(prefix):
                continue
            relative_path = absolute_path[len(prefix):]
            fields[relative_path] = self._value_at(value, indexes)
        return fields

    def evaluate_condition(self, condition, context, values):
        if "all" in condition:
            return all(self.evaluate_condition(item, context, values) for item in condition["all"])
        if "any" in condition:
            return any(self.evaluate_condition(item, context, values) for item in condition["any"])
        if "not" in condition:
            return not self.evaluate_condition(condition["not"], context, values)
        if "count" in condition:
            count = self._selected_child_count(condition["count"], context, values)
            return self.c(count, condition["operator"], condition["value"])
        left = self._field_value(condition["field"], context, values)
        if "position" in condition:
            left = self._at_position(left, condition["position"])
        return self._compare(
            left,
            condition["operator"],
            condition.get("value"),
            condition.get("value_type"),
        )

    @staticmethod
    def _at_position(value, position):
        if position != "last" and (type(position) is not int or position < 1):
            raise ValueError("position must be a positive one-based index or 'last'")
        if not isinstance(value, list):
            return value if position == 1 or position == "last" else None
        if not value:
            return None
        return value[-1] if position == "last" else (value[position - 1] if position <= len(value) else None)

    @classmethod
    def _context_field_value(cls, field, context):
        if context is not None and field in context.fields:
            return context.fields.get(field)
        if context is not None and context.path:
            prefix = context.path + "/"
            if field.startswith(prefix) and field[len(prefix):] in context.fields:
                return context.fields.get(field[len(prefix):])
        return None

    @classmethod
    def _field_value(cls, field, context, values):
        val = cls._context_field_value(field, context)
        if val is not None or (context is not None and field in context.fields):
            return val
        return values.get(field)

    def _target_value(self, target, context, values):
        if isinstance(target, Mapping):
            value = self._field_value(target["field"], context, values)
            return self._at_position(value, target["position"]) if "position" in target else value
        return self._field_value(target, context, values)

    @staticmethod
    def _target_path(target, context):
        field = target.get("field") if isinstance(target, Mapping) else target
        if not field:
            return None
        if field == "#text":
            return context.path if context is not None else None
        if context is None or not context.path:
            return field
        if field == context.path or field.startswith(context.path + "/"):
            return field
        return f"{context.path}/{field}"

    def _target_is_present(self, target, context, values):
        value = self._target_value(target, context, values)
        if isinstance(value, list):
            return bool(value)
        return value is not None

    @classmethod
    def _structural_value_is_present(cls, value):
        if isinstance(value, list):
            return any(cls._structural_value_is_present(item) for item in value)
        return value is not None

    def _complex_target_is_present(self, target, context, values):
        path = self._target_path(target, context)
        if not path or path not in values:
            return False

        raw = values[path]
        indexes = context.indexes if context is not None else ()
        selected = self._value_at(raw, indexes) if indexes else raw
        if self._structural_value_is_present(selected):
            return True

        prefix = path + "/"
        for descendant_path, descendant in values.items():
            if not descendant_path.startswith(prefix):
                continue
            selected_descendant = self._value_at(descendant, indexes) if indexes else descendant
            if self._structural_value_is_present(selected_descendant):
                return True
        return False

    @classmethod
    def _value_is_filled(cls, value):
        if isinstance(value, list):
            return any(cls._value_is_filled(item) for item in value)
        if isinstance(value, Mapping):
            return any(cls._value_is_filled(item) for item in value.values())
        if isinstance(value, str):
            return bool(value.strip())
        return value is not None

    def _target_is_filled(self, target, context, values):
        value = self._target_value(target, context, values)
        if self._complex_paths is None:
            # Without structure metadata the evaluator cannot safely distinguish
            # a scalar text value from an empty complex element marker.
            return self._target_is_present(target, context, values)
        if self._target_path(target, context) in self._complex_paths:
            return self._complex_target_is_present(target, context, values)
        return self._value_is_filled(value)

    def _operand_value(self, operand, context, values):
        if isinstance(operand, Mapping):
            if "field" not in operand:
                raise ValueError("operand requires field")
            if "selector" in operand:
                selected = self._select_contexts(operand["selector"], values, context=context)
                if len(selected) != 1:
                    raise ValueError("comparison operand requires exactly one selected owner")
                value = self._context_field_value(operand["field"], selected[0])
                if value is None:
                    raise ValueError("selected comparison field is missing")
                return value
            return self._field_value(operand["field"], context, values)
        if context is not None and operand in context.fields:
            return context.fields.get(operand)
        return values.get(operand)

    def _assertion_passes(self, assertion, context, values):
        kind = assertion.get("kind")
        if kind == "selection_cardinality":
            count = self._selected_child_count(assertion["selector"], context, values)
            minimum = assertion.get("min_occurs", 0)
            maximum = assertion.get("max_occurs")
            return minimum <= count and (maximum is None or count <= maximum)
        if kind in {"cardinality", "presence", "fixed_value"}:
            value = self._target_value(assertion["target"], context, values)
            count = len(value) if isinstance(value, list) else int(value is not None)
            if kind == "cardinality":
                minimum = assertion.get("min_occurs", 0)
                maximum = assertion.get("max_occurs")
                return minimum <= count and (maximum is None or count <= maximum)
            if kind == "presence":
                required = assertion.get("state") == "REQUIRED"
                return (self._target_is_filled(assertion["target"], context, values)
                        if required else count == 0)
            return self._fixed_value_equal(value, assertion.get("value"))

        if kind == "comparison":
            left = self._operand_value(assertion["left"], context, values)
            if "right" in assertion:
                right = self._operand_value(assertion["right"], context, values)
            else:
                right = assertion.get("right_value")
            return self._compare(
                left,
                assertion["operator"],
                right,
                assertion.get("value_type"),
                offset_months=assertion.get("offset_months", 0),
            )

        if kind == "aggregate_comparison":
            left_value = self.agg(assertion["left"], values, context=context)
            right_value = self.agg(assertion["right"], values, context=context)
            return self.c(left_value, assertion["operator"], right_value)

        if kind == "decoded_binary_length":
            value = self._target_value(assertion["target"], context, values)
            decoded_length = self._decoded_binary_byte_length(value)
            return self.c(decoded_length, assertion["operator"], assertion["byte_length"])

        if kind == "conditional_presence":
            if not self.evaluate_condition(assertion["condition"], context, values):
                return True
            forbidden = assertion["state"] == "FORBIDDEN"
            present = (self._target_value(assertion["target"], context, values) is not None
                       if forbidden else self._target_is_filled(assertion["target"], context, values))
            return present != forbidden

        if kind == "conditional_fixed_value":
            if not self.evaluate_condition(assertion["condition"], context, values):
                return True
            target = self._target_value(assertion["target"], context, values)
            return target is not None and target == assertion.get("value")

        if kind == "condition":
            return self.evaluate_condition(assertion["condition"], context, values)

        raise ValueError(f"Unsupported for_each assertion: {kind}")

    def _selected_child_count(self, selector, context, values):
        children = [
            child for child in self._select_contexts(selector, values, context=context)
            if any(self._has_present_leaf(value) for value in child.fields.values())
        ]
        if context is None:
            return len(children)
        return len(self._contexts_in_context(children, context, values))

    def agg(self, aggregate, values, context=None):
        selected_contexts = self._select_contexts(aggregate["selector"], values, context=context)
        if context is not None:
            selected_contexts = self._contexts_in_context(selected_contexts, context, values)
        try:
            decimals = [
                Decimal(str(self._context_field_value(aggregate["value_field"], item)))
                for item in selected_contexts
                if self._context_field_value(aggregate["value_field"], item) is not None
            ]
        except InvalidOperation as exc:
            raise ValueError("Invalid aggregate decimal value") from exc
        if len(decimals) != len(selected_contexts):
            raise ValueError("aggregate value field is missing")
        if aggregate["aggregation"] == "SUM":
            return sum(decimals, Decimal())
        if len(decimals) == 1:
            return decimals[0]
        raise ValueError()

    def _contexts_in_context(self, contexts, context, values):
        prefix = context.path + "/"
        scalar_parent = len(self._contexts_for_path(context.path, values)) == 1
        return [
            child
            for child in contexts
            if child.path.startswith(prefix)
            and (scalar_parent or child.indexes[:len(context.indexes)] == context.indexes)
        ]

    def _set_operand_values(self, operand, values):
        selector = operand["selector"]
        exists = self._selector_source_present(selector, values)
        contexts = self._select_contexts(selector, values)
        result = []
        for context in contexts:
            value = self._context_field_value(operand["field"], context)
            if value is None:
                raise ValueError("set operand field is missing")
            result.append(value)
        return exists, result

    @staticmethod
    def _selector_source_present(selector, values):
        collection = selector.get("collection")
        if collection:
            return collection in values or any(path.startswith(collection + "/") for path in values)
        qname = selector.get("qname")
        under = selector.get("under")
        for path in values:
            segments = path.split("/")
            for index, segment in enumerate(segments):
                if segment != qname:
                    continue
                candidate = "/".join(segments[:index + 1])
                if under and candidate != under and not candidate.startswith(under + "/"):
                    continue
                return True
        return False

    @staticmethod
    def _decoded_binary_byte_length(value):
        if not isinstance(value, str):
            raise ValueError("Base64 value must be text")
        compact = "".join(value.split())
        try:
            return len(base64.b64decode(compact, validate=True))
        except (binascii.Error, ValueError) as exc:
            raise ValueError("Invalid Base64 value") from exc

    @staticmethod
    def _fixed_value_equal(actual, expected) -> bool:
        """Compare scalar values as they serialize into an XML simple value.

        Input policies may provide an integer for an indicator while a normative
        structured rule retains its source lexical form (for example ``"1"``).
        The serializer emits both as the same XML character data.  This applies
        only to fixed-value checks; comparison rules keep their declared types.
        """
        if actual == expected:
            return True
        scalar = (str, int, float, Decimal, bool)
        return isinstance(actual, scalar) and isinstance(expected, scalar) and str(actual) == str(expected)

    @staticmethod
    def _compare(left, operator, right, value_type=None, *, offset_months=0):
        if value_type is None and operator in {"EQ", "NE"}:
            # XML extraction preserves simple-value text, while JSON rules can
            # contain native boolean literals. Match only xs:boolean lexicals;
            # leave other strings and numeric operands unchanged.
            xml_booleans = {"true": True, "false": False, "1": True, "0": False}
            if type(left) is bool and isinstance(right, str):
                right = xml_booleans.get(right.strip(" \t\r\n"), right)
            elif type(right) is bool and isinstance(left, str):
                left = xml_booleans.get(left.strip(" \t\r\n"), left)
        if value_type == "DATETIME":
            left = datetime.fromisoformat(left)
            right = datetime.fromisoformat(right)
            if (left.tzinfo is None) != (right.tzinfo is None):
                raise ValueError("Cannot compare zoned and unzoned date-times")
        elif value_type == "DATE":
            left = date.fromisoformat(left)
            right = date.fromisoformat(right)
        elif value_type == "CALENDAR_MONTH":
            left = StructuredRuleEvaluator._calendar_month_ordinal(left)
            right = StructuredRuleEvaluator._calendar_month_ordinal(right) + offset_months
        elif value_type == "DECIMAL":
            try:
                left = Decimal(str(left))
                right = Decimal(str(right))
            except InvalidOperation as exc:
                raise ValueError("Invalid decimal value") from exc
        elif value_type is not None:
            raise ValueError("Unknown comparison value_type")
        return StructuredRuleEvaluator.c(left, operator, right)

    @staticmethod
    def _calendar_month_ordinal(value):
        if not isinstance(value, str):
            raise ValueError("Calendar-month value must be text")
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            parsed = datetime.fromisoformat(value)
        return parsed.year * 12 + (parsed.month - 1)

    @staticmethod
    def c(left, operator, right):
        if operator == "EQ":
            return left == right
        if operator == "NE":
            return left != right
        if operator == "GT":
            return left > right
        if operator == "GE":
            return left >= right
        if operator == "LT":
            return left < right
        if operator == "LE":
            return left <= right
        if operator in {"IN", "NOT_IN"}:
            if not isinstance(right, (list, tuple, set, frozenset)):
                raise TypeError(f"{operator} requires a collection RHS")
            contained = left in right
            return contained if operator == "IN" else not contained
        raise ValueError(operator)

    def _evaluate_external_context_constraint(self, rule, values):
        try:
            return self._evaluate_external_context_constraint_inner(rule, values)
        except Exception as exc:
            return self.out(
                rule,
                RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                f"External provider unavailable: {exc}",
            )

    def _evaluate_external_context_constraint_inner(self, rule, values):
        ctx = self.external_context
        if ctx is None:
            return self.out(
                rule,
                RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
                rule.get("diagnostic", "External process context is required."),
            )
        predicate = rule.get("context_predicate")

        def first_text(path):
            items = [
                str(v).strip()
                for v in leaf_values(node_values(values, path))
                if v is not None and str(v).strip()
            ]
            return items[0] if items else None

        def all_texts(path):
            return [
                str(v).strip()
                for v in leaf_values(node_values(values, path))
                if v is not None and str(v).strip()
            ]

        if predicate == "msg009_query_result":
            op = getattr(ctx, "operation", None)
            reason = getattr(op, "query_failure_reason", None) if op else None
            if not reason:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "Operation query_failure_reason is required.")
            expected_reason = rule.get("expected_reason")
            if reason != expected_reason:
                return self.out(rule, RuleStatus.NOT_APPLICABLE, f"Query failure reason is {reason}, not {expected_reason}.")
            code = first_text("ProcessingResultV2Code")
            desc = first_text("DescriptionText")
            if code != rule.get("expected_code"):
                return self.out(rule, RuleStatus.FAIL, f"ProcessingResultV2Code must be {rule.get('expected_code')!r}.")
            expected_desc = rule.get("expected_description")
            if expected_desc and desc != expected_desc:
                return self.out(rule, RuleStatus.FAIL, f"DescriptionText must be {expected_desc!r}.")
            return self.out(rule, RuleStatus.PASS, rule.get("diagnostic", "MSG.009 query result matches operation context."))

        if predicate == "msg033_country_matches_reply_to":
            header = getattr(ctx, "header", None)
            sender = header.effective_sender_country() if header else None
            if not sender:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "wsa:ReplyTo / sender_country_code is required.")
            country = first_text("DrugApprovalApplicationDetails/UnifiedCountryCode")
            if country == sender:
                return self.out(rule, RuleStatus.PASS, "UnifiedCountryCode matches wsa:ReplyTo sender country.")
            return self.out(rule, RuleStatus.FAIL, f"UnifiedCountryCode {country!r} does not match sender country {sender!r}.")

        if predicate in {"msg033_app_id_required_non_initial_role", "msg033_app_id_forbidden_initial_role"}:
            header = getattr(ctx, "header", None)
            sender = header.effective_sender_country() if header else None
            if not sender:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "Sender country context is required.")
            role_code = rule.get("role_code")
            country_contexts = value_contexts(values, ("DrugApprovalApplicationDetails", "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails"))
            role_countries = {
                first_text("DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/UnifiedCountryCode")
                if not c else str(at_context(values, "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/UnifiedCountryCode", c) or "").strip()
                for c in country_contexts
                if str(at_context(values, "DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/CountryKindCode", c) or "").strip() == role_code
            }
            role_countries.discard("")
            app_status = first_text("DrugApprovalApplicationDetails/ApplicationStatusDetails/ApplicationStatusCode")
            app_id = first_text("DrugApprovalApplicationDetails/ApplicationId")
            doc_codes = set(all_texts("DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode"))

            if predicate == "msg033_app_id_required_non_initial_role":
                excluded_doc = rule.get("excluded_doc_code")
                if app_status == "01" or sender in role_countries or (excluded_doc and excluded_doc in doc_codes):
                    return self.out(rule, RuleStatus.NOT_APPLICABLE, "Non-initial ApplicationId requirement does not apply.")
                if app_id:
                    return self.out(rule, RuleStatus.PASS, "ApplicationId is filled.")
                return self.out(rule, RuleStatus.FAIL, "ApplicationId is required in this state.")

            op = getattr(ctx, "operation", None)
            is_initial = getattr(op, "is_initial_application_submission", None) if op else None
            if is_initial is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "Operation is_initial_application_submission is required.")
            required_doc = rule.get("required_doc_code")
            if not is_initial:
                return self.out(rule, RuleStatus.NOT_APPLICABLE, "Not an initial application submission.")
            if required_doc and required_doc not in doc_codes:
                return self.out(rule, RuleStatus.NOT_APPLICABLE, f"DocCode {required_doc} not present.")
            if role_code == "01" and "01003" in doc_codes and sender not in role_countries:
                return self.out(rule, RuleStatus.NOT_APPLICABLE, "Initial 01003 recognition-state branch applies instead.")
            if app_id:
                return self.out(rule, RuleStatus.FAIL, "ApplicationId must be omitted on initial submission.")
            if app_status != "01" or sender not in role_countries:
                return self.out(rule, RuleStatus.FAIL, "Initial submission must have ApplicationStatusCode='01' and matching sender country role.")
            return self.out(rule, RuleStatus.PASS, "Initial submission ApplicationId rule satisfied.")

        if predicate == "msg033_amendment_requires_active_registry_record":
            doc_codes = set(all_texts("DrugApprovalApplicationDetails/RegistrationDossierDocDetails/DrugRegistrationDocCode"))
            if not (doc_codes & {"01003", "01004"}):
                return self.out(rule, RuleStatus.NOT_APPLICABLE, "Amendment/re-registration doc code not present.")
            header = getattr(ctx, "header", None)
            sender = header.effective_sender_country() if header else None
            registry = getattr(ctx, "registry_provider", None)
            if not sender or registry is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "Registry provider and sender country are required.")
            reg_id = first_text("DrugApprovalApplicationDetails/RegistrationNumberId")
            if not reg_id:
                return self.out(rule, RuleStatus.FAIL, "RegistrationNumberId is required for 01003/01004.")
            record = registry.get_registration(reg_id)
            if record is None or not record.is_active or record.country_code != sender:
                return self.out(rule, RuleStatus.FAIL, f"Active registry record for {reg_id!r} and country {sender!r} not found.")
            return self.out(rule, RuleStatus.PASS, "Active registry record verified.")

        if predicate == "registry_absent_by_number_and_country":
            registry = getattr(ctx, "registry_provider", None)
            if registry is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "UnifiedRegistryProvider is required.")
            reg_id = first_text("DrugRegistrationDetails/RegistrationNumberId")
            countries = all_texts("DrugRegistrationDetails/DrugCountryRegistrationDetails/UnifiedCountryCode")
            if any(registry.has_registration(reg_id, c) for c in countries) if reg_id else False:
                return self.out(rule, RuleStatus.FAIL, f"Registry already contains record for {reg_id!r}.")
            return self.out(rule, RuleStatus.PASS, "No conflicting registry record.")

        if predicate == "registry_absent_by_application_id":
            registry = getattr(ctx, "registry_provider", None)
            if registry is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "UnifiedRegistryProvider is required.")
            app_id = first_text("DrugApprovalApplicationDetails/ApplicationId")
            if app_id and registry.has_application(app_id):
                return self.out(rule, RuleStatus.FAIL, f"Unified database already contains ApplicationId {app_id!r}.")
            return self.out(rule, RuleStatus.PASS, "ApplicationId not yet in unified database.")

        if predicate == "registry_present_by_number":
            registry = getattr(ctx, "registry_provider", None)
            if registry is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "UnifiedRegistryProvider is required.")
            reg_id = first_text("RegistrationNumberId")
            if not reg_id or not registry.has_registration(reg_id):
                return self.out(rule, RuleStatus.FAIL, f"Registry record for {reg_id!r} not found.")
            return self.out(rule, RuleStatus.PASS, "Registry record exists.")

        if predicate == "registry_has_record_with_end_datetime":
            registry = getattr(ctx, "registry_provider", None)
            if registry is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "UnifiedRegistryProvider is required.")
            rec_id = first_text("DrugRegistrationDetails/RegistrationNumberId") or first_text("DrugApprovalApplicationDetails/ApplicationId")
            if not registry.has_record_with_end_datetime(rec_id):
                return self.out(rule, RuleStatus.FAIL, "Registry record with EndDateTime not found.")
            return self.out(rule, RuleStatus.PASS, "Registry record with EndDateTime exists.")

        if predicate == "msg014_prc023_status_06":
            history = getattr(ctx, "history_provider", None)
            header = getattr(ctx, "header", None)
            sender = header.effective_sender_country() if header else None
            if history is None or not sender:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "ProcessHistoryProvider and sender country are required.")
            app_id = first_text("ApplicationId")
            matches = history.find_messages(
                rule.get("history_message_code"),
                application_id=app_id,
                sender_country_code=sender,
                procedure_code=rule.get("history_procedure_code"),
                application_status_code=rule.get("expected_status_code", "06"),
            )
            if not app_id or not matches:
                return self.out(rule, RuleStatus.FAIL, f"No prior status '06' message found for ApplicationId {app_id!r}.")
            return self.out(rule, RuleStatus.PASS, "Prior status '06' message verified.")

        if predicate == "msg014_unique_reg_number":
            history = getattr(ctx, "history_provider", None)
            if history is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "ProcessHistoryProvider is required.")
            app_id = first_text("ApplicationId")
            reg_id = first_text("RegistrationNumberId")
            numbers = history.get_registration_numbers_for_application(app_id) if app_id else ()
            if len(numbers) != 1 or (reg_id and numbers[0] != reg_id):
                return self.out(rule, RuleStatus.FAIL, f"ApplicationId {app_id!r} does not map to a unique RegistrationNumberId.")
            return self.out(rule, RuleStatus.PASS, "Unique RegistrationNumberId verified.")

        if predicate == "history_msg001_trade_name_matches_msg033":
            history = getattr(ctx, "history_provider", None)
            if history is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "ProcessHistoryProvider is required.")
            reg_id = first_text("DrugRegistrationDetails/RegistrationNumberId")
            lookup_msg = history.find_messages(rule.get("lookup_message_code"), registration_number_id=reg_id) if reg_id else ()
            app_id = lookup_msg[0].application_id if lookup_msg else None
            source_msgs = history.find_messages(rule.get("source_message_code"), application_id=app_id) if app_id else ()
            expected_names = {name for m in source_msgs for name in m.drug_trade_names}
            actual_names = all_texts("DrugRegistrationDetails/DrugCountryRegistrationDetails/DrugTradeName")
            if not expected_names or not actual_names or any(n not in expected_names for n in actual_names):
                return self.out(rule, RuleStatus.FAIL, "DrugTradeName does not match prior application message.")
            return self.out(rule, RuleStatus.PASS, "DrugTradeName matches prior application message.")

        if predicate == "history_msg034_sender_matches_msg013":
            history = getattr(ctx, "history_provider", None)
            header = getattr(ctx, "header", None)
            sender = header.effective_sender_country() if header else None
            if history is None or not sender:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "ProcessHistoryProvider and sender country are required.")
            app_id = first_text("DrugApprovalApplicationDetails/ApplicationId")
            source_msgs = history.find_messages(rule.get("source_message_code"), application_id=app_id) if app_id else ()
            if not source_msgs or all(m.sender_country_code != sender for m in source_msgs):
                return self.out(rule, RuleStatus.FAIL, f"Sender country {sender!r} does not match prior notice country for {app_id!r}.")
            return self.out(rule, RuleStatus.PASS, "Sender country matches prior notice.")

        if predicate == "history_msg034_trade_names_match_msg033":
            history = getattr(ctx, "history_provider", None)
            if history is None:
                return self.out(rule, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT, "ProcessHistoryProvider is required.")
            app_id = first_text("DrugApprovalApplicationDetails/ApplicationId")
            source_msgs = history.find_messages(rule.get("source_message_code"), application_id=app_id) if app_id else ()
            expected_names = {name for m in source_msgs for name in m.drug_trade_names}
            actual_names = all_texts("DrugApprovalApplicationDetails/CountryDrugRegistrationDetails/DrugTradeName")
            if not expected_names or not actual_names or any(n not in expected_names for n in actual_names):
                return self.out(rule, RuleStatus.FAIL, "DrugTradeName does not match prior application message.")
            return self.out(rule, RuleStatus.PASS, "DrugTradeName matches prior application message.")

        return self.out(rule, RuleStatus.UNSUPPORTED_RULE, f"Unknown context_predicate: {predicate!r}")

    @staticmethod
    def out(rule, status, message):
        return RuleEvaluation(
            rule.get("rule_id"),
            status,
            message,
            tuple(rule.get("source_refs", ())),
        )
