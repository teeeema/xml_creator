import unittest
from eaeu_xml.process_packages.rules_engine import RuleStatus, StructuredRuleEvaluator
from eaeu_xml.process_packages.body import BodyValidationResult
from eaeu_xml.process_packages.rules_engine import RuleEvaluation

class StructuredRuleTests(unittest.TestCase):
    def setUp(self):
        self.e=StructuredRuleEvaluator(); self.p='Groups'
        self.v={'Groups':[None,None], 'Groups/Flag':[True,False], 'Groups/Amount':['1.20','0.80'], 'Groups/Country':['AA',None]}
    def test_selector_eq_ne_and_cardinality(self):
        daily={'collection':self.p,'where':{'field':'Flag','operator':'EQ','value':True}}
        monthly={'collection':self.p,'where':{'field':'Flag','operator':'NE','value':True}}
        self.assertEqual(len(self.e.select(daily,self.v)),1); self.assertEqual(len(self.e.select(monthly,self.v)),1)
        self.assertEqual(self.e.evaluate({'kind':'selection_cardinality','selector':daily,'min_occurs':1,'max_occurs':1},self.v).status,RuleStatus.PASS)
        self.assertEqual(self.e.evaluate({'kind':'selection_cardinality','selector':daily,'min_occurs':0,'max_occurs':0},self.v).status,RuleStatus.FAIL)
    def test_conditional_and_aggregate(self):
        rule={'kind':'conditional_presence','scope':{'collection':self.p},'condition':{'field':'Flag','operator':'EQ','value':True},'target':{'field':'Country'},'state':'FORBIDDEN'}
        self.assertEqual(self.e.evaluate(rule,self.v).status,RuleStatus.FAIL)
        total={'collection':self.p,'where':{'field':'Flag','operator':'EQ','value':True}}
        parts={'collection':self.p,'where':{'field':'Flag','operator':'EQ','value':False}}
        rule={'kind':'aggregate_comparison','left':{'selector':total,'value_field':'Amount','aggregation':'VALUE'},'operator':'EQ','right':{'selector':parts,'value_field':'Amount','aggregation':'SUM'}}
        self.assertEqual(self.e.evaluate(rule,self.v).status,RuleStatus.FAIL)
    def test_external_and_unsupported_are_not_pass(self):
        self.assertEqual(self.e.evaluate({'evaluation_status':'EXTERNAL_CONTEXT_REQUIRED'},{}).status,RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)
        self.assertEqual(self.e.evaluate({'kind':'unknown'},{}).status,RuleStatus.UNSUPPORTED_RULE)

    def test_selection_many_zero_and_conditional_required(self):
        selector={'collection':self.p,'where':{'field':'Flag','operator':'EQ','value':True}}
        self.assertEqual(self.e.evaluate({'kind':'selection_cardinality','selector':selector,'min_occurs':2,'max_occurs':2},self.v).status,RuleStatus.FAIL)
        empty={'collection':self.p,'where':{'field':'Flag','operator':'EQ','value':'missing'}}
        self.assertEqual(self.e.evaluate({'kind':'selection_cardinality','selector':empty,'min_occurs':0,'max_occurs':0},self.v).status,RuleStatus.PASS)
        r={'kind':'conditional_presence','scope':{'collection':self.p},'condition':{'field':'Flag','operator':'EQ','value':False},'target':{'field':'Country'},'state':'REQUIRED'}
        self.assertEqual(self.e.evaluate(r,self.v).status,RuleStatus.FAIL)

    def test_completeness_statuses(self):
        self.assertTrue(BodyValidationResult((),(RuleEvaluation('x',RuleStatus.PASS,'x'),)).is_complete)
        self.assertFalse(BodyValidationResult((),(RuleEvaluation('x',RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,'x'),)).is_complete)
        self.assertFalse(BodyValidationResult((),(RuleEvaluation('x',RuleStatus.UNSUPPORTED_RULE,'x'),)).is_complete)
        self.assertTrue(BodyValidationResult((),(RuleEvaluation('x',RuleStatus.NOT_APPLICABLE,'x'),)).is_complete)

    def test_conditional_rules_report_not_applicable_only_when_condition_is_false(self):
        rule={'kind':'conditional_presence','scope':{'collection':self.p},
              'condition':{'field':'Flag','operator':'EQ','value':'never'},
              'target':{'field':'Country'},'state':'REQUIRED'}
        self.assertEqual(self.e.evaluate(rule,self.v).status,RuleStatus.NOT_APPLICABLE)
        applicable={**rule,'condition':{'field':'Flag','operator':'EQ','value':False}}
        self.assertEqual(self.e.evaluate(applicable,self.v).status,RuleStatus.FAIL)

    def test_conditional_field_constraint_is_blocked_when_source_is_missing(self):
        rule = {
            'kind': 'field_constraint', 'operation': 'REQUIRED',
            'target': 'Group/Name', 'ancestors': ['Group'],
            'condition': {'target': 'Group/Kind', 'allowed_values': ['99']},
        }
        result = self.e.evaluate(rule, {'Group': [None], 'Group/Name': [None]})
        self.assertEqual(result.status, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)

    def test_conditional_field_constraint_is_blocked_when_parent_is_missing(self):
        rule = {
            'kind': 'field_constraint', 'operation': 'REQUIRED',
            'target': 'Group/Name', 'ancestors': ['Group'],
            'condition': {'target': 'Group/Kind', 'allowed_values': ['99']},
        }
        result = self.e.evaluate(rule, {})
        self.assertEqual(result.status, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)

    def test_conditional_field_constraint_false_condition_is_not_applicable(self):
        rule = {
            'kind': 'field_constraint', 'operation': 'REQUIRED',
            'target': 'Group/Name', 'ancestors': ['Group'],
            'condition': {'target': 'Group/Kind', 'allowed_values': ['99']},
        }
        result = self.e.evaluate(rule, {'Group': [None], 'Group/Name': [None], 'Group/Kind': ['01']})
        self.assertEqual(result.status, RuleStatus.NOT_APPLICABLE)

    def test_conditional_field_constraint_true_condition_enforces_target(self):
        rule = {
            'kind': 'field_constraint', 'operation': 'REQUIRED',
            'target': 'Group/Name', 'ancestors': ['Group'],
            'condition': {'target': 'Group/Kind', 'allowed_values': ['99']},
        }
        result = self.e.evaluate(rule, {'Group': [None], 'Group/Name': [None], 'Group/Kind': ['99']})
        self.assertEqual(result.status, RuleStatus.FAIL)

    def test_external_blocking_statuses_have_legacy_and_precise_aliases(self):
        self.assertIs(RuleStatus.BLOCKED_MISSING_CONTEXT, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)
        self.assertIs(RuleStatus.BLOCKED_MISSING_RESOURCE, RuleStatus.NOT_EVALUATED_EXTERNAL_REFERENCE)
        self.assertIs(RuleStatus.UNSUPPORTED, RuleStatus.UNSUPPORTED_RULE)

    def test_three_valued_logic_and_complete_local_document_optional_fields(self):
        any_of_rule = {
            'kind': 'field_constraint', 'operation': 'REQUIRED',
            'target': 'Group/Target', 'ancestors': ['Group'],
            'condition': {
                'any_of': [
                    {'target': 'Group/Name', 'allowed_values': ['active']},
                    {'target': 'Group/Code', 'allowed_values': ['01']},
                ]
            },
        }
        all_of_rule = {
            'kind': 'field_constraint', 'operation': 'REQUIRED',
            'target': 'Group/Target', 'ancestors': ['Group'],
            'condition': {
                'all_of': [
                    {'target': 'Group/Name', 'allowed_values': ['active']},
                    {'target': 'Group/Code', 'allowed_values': ['01']},
                ]
            },
        }
        # Incomplete model: 3-valued logic preserved
        # TRUE OR UNKNOWN = TRUE -> evaluates target -> FAIL when Target missing
        self.assertEqual(
            self.e.evaluate(any_of_rule, {'Group': [None], 'Group/Code': ['01']}).status,
            RuleStatus.FAIL,
        )
        # FALSE OR UNKNOWN = UNKNOWN -> NOT_EVALUATED_EXTERNAL_CONTEXT
        self.assertEqual(
            self.e.evaluate(any_of_rule, {'Group': [None], 'Group/Code': ['02']}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )
        # FALSE AND UNKNOWN = FALSE -> NOT_APPLICABLE
        self.assertEqual(
            self.e.evaluate(all_of_rule, {'Group': [None], 'Group/Code': ['02']}).status,
            RuleStatus.NOT_APPLICABLE,
        )
        # TRUE AND UNKNOWN = UNKNOWN -> NOT_EVALUATED_EXTERNAL_CONTEXT
        self.assertEqual(
            self.e.evaluate(all_of_rule, {'Group': [None], 'Group/Code': ['01']}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )

        # Complete local document: absent optional local field evaluates to FALSE
        complete_eval = StructuredRuleEvaluator(
            optional_local_paths={'Group', 'Group/Name', 'Group/Code'},
            complete_local_document=True,
        )
        # Group/Code='02', Group/Name absent (optional) -> FALSE OR FALSE = FALSE -> NOT_APPLICABLE
        self.assertEqual(
            complete_eval.evaluate(any_of_rule, {'Group': [None], 'Group/Code': ['02']}).status,
            RuleStatus.NOT_APPLICABLE,
        )
        # Both absent in complete document -> NOT_APPLICABLE
        self.assertEqual(
            complete_eval.evaluate(any_of_rule, {'Group': [None]}).status,
            RuleStatus.NOT_APPLICABLE,
        )
        # Optional parent absent in complete document -> NOT_APPLICABLE
        self.assertEqual(
            complete_eval.evaluate(any_of_rule, {}).status,
            RuleStatus.NOT_APPLICABLE,
        )
        # Non-optional (or external) field absent even in complete document -> still UNKNOWN
        non_opt_eval = StructuredRuleEvaluator(
            optional_local_paths={'Group/Code'},
            complete_local_document=True,
        )
        self.assertEqual(
            non_opt_eval.evaluate(any_of_rule, {'Group': [None], 'Group/Code': ['02']}).status,
            RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT,
        )

if __name__=='__main__': unittest.main()
