import copy
from pathlib import Path
import json
import unittest
from xml.etree import ElementTree as ET

from eaeu_xml.process_packages import EaeuXmlEngine, GenerationMode
from eaeu_xml.process_packages.doc_uuid import (
    DOC_UUID_NORMATIVE_BLOCKER,
    compute_doc_uuid_from_xml,
)
from eaeu_xml.process_packages.rules_engine import RuleStatus, StructuredRuleEvaluator
from eaeu_xml.core.errors import BodyValidationError, ProcessPackageValidationError
from v130_runtime_support import PACKAGE, catalogs, sample_values, provider, CLASSIFIER_VALUES


def _activate_condition(cond, values):
    if not cond:
        return
    if 'all_of' in cond:
        for sub in cond['all_of']:
            _activate_condition(sub, values)
        return
    if 'any_of' in cond:
        _activate_condition(cond['any_of'][0], values)
        return
    if 'min_occurs' in cond:
        values[cond['target']] = [{} for _ in range(cond['min_occurs'])]
    else:
        values[cond['target']] = cond['allowed_values'][0]


def _deactivate_condition(cond, values, target_values):
    if not cond:
        return
    if 'all_of' in cond:
        for sub in cond['all_of']:
            _deactivate_condition(sub, values, target_values)
        return
    if 'any_of' in cond:
        for sub in cond['any_of']:
            _deactivate_condition(sub, values, target_values)
        return
    if 'min_occurs' in cond:
        values[cond['target']] = [] if cond['min_occurs'] <= 1 else [{}]
    else:
        values[cond['target']] = 'not the triggering value'


def _condition_has_min_occurs(cond):
    if not cond:
        return False
    if 'min_occurs' in cond:
        return True
    return any(_condition_has_min_occurs(sub) for sub in list(cond.get('all_of', ())) + list(cond.get('any_of', ())))


def _apply_xml_condition(cond, root, fields, structure):
    if not cond:
        return
    if 'all_of' in cond:
        for sub in cond['all_of']:
            _apply_xml_condition(sub, root, fields, structure)
        return
    if 'any_of' in cond:
        _apply_xml_condition(cond['any_of'][0], root, fields, structure)
        return
    condition_path = cond['target'].split('/')
    cond_parent = root
    for ci in range(len(condition_path)):
        cp = '/'.join(condition_path[:ci + 1])
        cf = fields[cp]
        if cf.kind == 'ATTRIBUTE':
            cond_parent.set(cf.xml_name, cond['allowed_values'][0] if 'allowed_values' in cond else 'value')
            return
        ctag = f"{{{structure.imported_namespaces[cf.namespace_prefix]}}}{cf.xml_name}"
        cnode = next((n for n in cond_parent if n.tag == ctag), None)
        if cnode is None:
            cnode = ET.Element(ctag)
            siblings = {g.xml_name: g.order for g in structure.fields if g.parent == cf.parent}
            pos = next((j for j, n in enumerate(cond_parent) if siblings.get(str(n.tag).split('}')[-1], 10**9) > cf.order), len(cond_parent))
            cond_parent.insert(pos, cnode)
        cond_parent = cnode
    if 'min_occurs' in cond:
        xpath = '/'.join(f"{{{structure.imported_namespaces[fields['/'.join(condition_path[:i + 1])].namespace_prefix]}}}{fields['/'.join(condition_path[:i + 1])].xml_name}" for i in range(len(condition_path)))
        parent_node = root.find('/'.join(xpath.split('/')[:-1])) if '/' in xpath else root
        for _ in range(cond['min_occurs'] - 1):
            parent_node.insert(list(parent_node).index(cond_parent) + 1, copy.deepcopy(cond_parent))
    else:
        cond_parent.text = cond['allowed_values'][0]


class V130RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.structures,cls.rules,cls.messages=catalogs()

    def test_source_trees_cover_all_rows_and_resolve_every_parent_without_duplicate_paths(self):
        self.assertEqual(len(self.structures),7)
        self.assertEqual(sum(len(s.fields) for s in self.structures.values()),710)
        for s in self.structures.values():
            with self.subTest(structure=s.structure_id):
                by_id={f.field_id:f for f in s.fields}
                self.assertEqual(len({f.path for f in s.fields}),len(s.fields))
                for f in s.fields:
                    if f.parent:
                        self.assertIn(f.parent,by_id)
                        self.assertTrue(f.path.startswith(by_id[f.parent].path+'/'))
                    if f.namespace_prefix:self.assertIn(f.namespace_prefix,s.imported_namespaces)

    def test_every_compiled_atom_has_positive_and_negative_value_proof(self):
        evaluator=StructuredRuleEvaluator(CLASSIFIER_VALUES)
        seen=0
        for rules in self.rules.values():
            for rule in rules.structured_rules:
                if rule.get('kind')!='field_constraint':continue
                with self.subTest(rule=rule['rule_id']):
                    values={p:None for p in rule['ancestors']}
                    if rule.get('condition'):
                        _activate_condition(rule['condition'],values)
                    operation=rule['operation']
                    if operation=='REQUIRED':
                        if _condition_has_min_occurs(rule.get('condition')):
                            min_occ=rule['condition'].get('min_occurs',1)
                            values[rule['target']]=[{} if rule['container'] else 'value' for _ in range(min_occ)]
                        else:
                            values[rule['target']]=None if rule['container'] else 'value'
                    elif operation=='CARDINALITY':values[rule['target']]=[{}] if rule['container'] else ['value']
                    elif operation=='FIXED':values[rule['target']]=rule['value']
                    elif operation=='ENUM':values[rule['target']]=rule['allowed_values'][0]
                    elif operation=='AT_LEAST_ONE':values[rule['targets'][0]]='one alternative'
                    elif operation=='CLASSIFIER':values[rule['target']]=next(iter(CLASSIFIER_VALUES[rule['classifier_ref']]))
                    elif operation=='UNIQUE':values[rule['target']]=['A','B']
                    elif operation=='POSITIONAL_VALUES':values[rule['target']]=[rule['first_value'],rule['other_value']]
                    self.assertEqual(evaluator.evaluate(rule,values).status,RuleStatus.PASS)
                    bad=copy.deepcopy(values)
                    if operation=='FORBIDDEN':bad[rule['target']]=None if rule['container'] else 'forbidden'
                    elif operation in ('ENUM','FIXED','CLASSIFIER'):bad[rule['target']]='INVALID_VALUE'
                    elif operation=='AT_LEAST_ONE':
                        for path in rule['targets']:bad.pop(path,None)
                    elif operation=='CARDINALITY' and rule.get('min_occurs',0)==0:bad[rule['target']]=[{},{}] if rule['container'] else ['value','value']
                    elif operation=='UNIQUE':bad[rule['target']]=['A','A']
                    elif operation=='POSITIONAL_VALUES':bad[rule['target']]=[rule['other_value'],rule['first_value']]
                    else:bad.pop(rule['target'])
                    self.assertEqual(evaluator.evaluate(rule,bad).status,RuleStatus.FAIL)
                    if rule.get('condition'):
                        inactive=copy.deepcopy(bad)
                        _deactivate_condition(rule['condition'],inactive,values)
                        if _condition_has_min_occurs(rule['condition']) and rule['target'] in values and isinstance(values[rule['target']],list):
                            inactive[rule['target']]=['value']
                        self.assertEqual(evaluator.evaluate(rule,inactive).status,RuleStatus.NOT_APPLICABLE)
                    self.assertTrue(rule['source_refs'])
                    seen+=1
        self.assertGreater(seen,0)

    def test_all_messages_serialize_synthetic_body_through_existing_provider_in_test_mode(self):
        for code,message in self.messages.items():
            with self.subTest(msg=code):
                structure=self.structures[message.structure_id]
                values=sample_values(structure,message,self.rules.get(code))
                service=provider(self.rules)
                validation=service.validate_body(message,structure,values,mode=GenerationMode.TEST)
                self.assertTrue(validation.is_valid,[(i.code,i.field_path) for i in validation.issues if i.severity.value=='ERROR'])
                body=service.build_body(message,structure,values,mode=GenerationMode.TEST).serialize_xml_element()
                xml=ET.tostring(body,encoding='unicode');parsed=ET.fromstring(xml)
                self.assertEqual(parsed.tag,f'{{{structure.namespace}}}{structure.root_element}')
                self.assertTrue(any(i.code=='UNRESOLVED_NAMESPACE_VERSION' for i in validation.issues))
                self.assertFalse(validation.is_complete)
                extracted=service.extract_values(structure,parsed)
                again=service.validate_body(message,structure,extracted,mode=GenerationMode.TEST)
                self.assertTrue(again.is_valid,[(i.code,i.field_path) for i in again.issues if i.severity.value=='ERROR'])

    def test_actual_xml_mutation_rejects_every_compiled_constraint(self):
        for code,rules in self.rules.items():
            message=self.messages[code];structure=self.structures[message.structure_id]
            service=provider(self.rules);fields={f.path:f for f in structure.fields}
            values=sample_values(structure,message,rules)
            base=ET.tostring(service.build_body(message,structure,values,mode=GenerationMode.TEST).serialize_xml_element())
            for rule in rules.structured_rules:
                if rule.get('kind')!='field_constraint':continue
                with self.subTest(rule=rule['rule_id']):
                    root=ET.fromstring(base);parent=root;parts=rule['target'].split('/')
                    if rule.get('condition'):
                        _apply_xml_condition(rule['condition'],root,fields,structure)
                    for i,part in enumerate(parts):
                        path='/'.join(parts[:i+1]);f=fields[path]
                        if f.kind=='ATTRIBUTE':
                            if rule['operation']=='AT_LEAST_ONE':
                                for p in rule.get('targets',[rule['target']]):
                                    pf=fields[p]
                                    if pf.kind=='ATTRIBUTE' and pf.xml_name in parent.attrib:
                                        del parent.attrib[pf.xml_name]
                                break
                            if rule['operation']=='REQUIRED':
                                parent.attrib.pop(f.xml_name,None)
                                break
                            parent.set(f.xml_name,'INVALID_VALUE')
                            break
                        tag=f'{{{structure.imported_namespaces[f.namespace_prefix]}}}{f.xml_name}'
                        node=next((n for n in parent if n.tag==tag),None)
                        if i==len(parts)-1 and (rule['operation'] in ('REQUIRED','AT_LEAST_ONE') or rule['operation']=='CARDINALITY' and rule.get('min_occurs',0)>0):
                            for child in list(parent):
                                if child.tag==tag:parent.remove(child)
                                elif rule['operation']=='AT_LEAST_ONE':
                                    alternatives={f"{{{structure.imported_namespaces[fields[p].namespace_prefix]}}}{fields[p].xml_name}" for p in rule['targets'] if fields[p].namespace_prefix}
                                    if child.tag in alternatives:parent.remove(child)
                            break
                        if node is None:
                            node=ET.Element(tag)
                            siblings={g.xml_name:g.order for g in structure.fields if g.parent==f.parent}
                            position=next((j for j,n in enumerate(parent) if siblings.get(str(n.tag).split('}')[-1],10**9)>f.order),len(parent))
                            parent.insert(position,node)
                        if i==len(parts)-1:
                            if rule['operation']=='CARDINALITY' and rule.get('min_occurs',0)==0:
                                parent.insert(list(parent).index(node)+1,copy.deepcopy(node))
                            elif rule['operation']=='UNIQUE':
                                node.text='DUPLICATE'
                                duplicate=copy.deepcopy(parent)
                                grandparent=next(p for p in root.iter() if parent in list(p))
                                grandparent.insert(list(grandparent).index(parent)+1,duplicate)
                            else:node.text='INVALID_VALUE'
                        parent=node
                    extracted=service.extract_values(structure,root)
                    result=service.validate_body(message,structure,extracted,mode=GenerationMode.TEST)
                    evaluation=next(e for e in result.rule_evaluations if e.rule_id==rule['rule_id'])
                    self.assertEqual(evaluation.status,RuleStatus.FAIL)

    def test_exact_namespaces_and_sequence_are_checked_for_every_message(self):
        for code,message in self.messages.items():
            with self.subTest(msg=code):
                structure=self.structures[message.structure_id];service=provider(self.rules)
                root=ET.fromstring(ET.tostring(service.build_body(message,structure,sample_values(structure,message,self.rules.get(code)),mode=GenerationMode.TEST).serialize_xml_element()))
                bad=copy.deepcopy(root);list(list(bad)[0])[0].tag='{urn:wrong}InfEnvelopeCode'
                with self.assertRaises(BodyValidationError) as error:service.extract_values(structure,bad)
                self.assertEqual(error.exception.code,'UNKNOWN_XML_QNAME')
                bad=copy.deepcopy(root);header=list(bad)[0];header[:]=list(reversed(list(header)))
                with self.assertRaises(BodyValidationError) as error:service.extract_values(structure,bad)
                self.assertEqual(error.exception.code,'XML_SEQUENCE_ORDER')

    def test_every_message_rejects_missing_header_identifier(self):
        for code,message in self.messages.items():
            with self.subTest(msg=code):
                structure=self.structures[message.structure_id]
                values=sample_values(structure,message,self.rules.get(code));values.pop('EDocHeader/EDocId',None)
                result=provider(self.rules).validate_body(message,structure,values,mode=GenerationMode.TEST)
                self.assertTrue(any(i.code=='MIN_OCCURS' and i.field_path=='EDocHeader/EDocId' for i in result.issues))

    def test_every_message_rejects_invalid_uuid_datetime_and_header_cardinality(self):
        for code,message in self.messages.items():
            with self.subTest(msg=code):
                structure=self.structures[message.structure_id]
                original=sample_values(structure,message,self.rules.get(code))
                for path,value,expected in (('EDocHeader/EDocId','invalid','PATTERN'),
                                             ('EDocHeader/EDocDateTime','not-a-date','DATATYPE_INVALID'),
                                             ('EDocHeader/InfEnvelopeCode',[code,code],'MAX_OCCURS')):
                    values=dict(original);values[path]=value
                    result=provider(self.rules).validate_body(message,structure,values,mode=GenerationMode.TEST)
                    self.assertTrue(any(i.code==expected and i.field_path==path for i in result.issues))

    def test_arbitrary_xml_alternative_roundtrips_without_invented_wrapper(self):
        message=self.messages['P.MM.01.MSG.031'];structure=self.structures[message.structure_id]
        values=sample_values(structure,message,self.rules[message.message_code])
        for path in list(values):
            if '/DocCopyBinaryText' in path:values.pop(path)
        any_field=next(f for f in structure.fields if f.kind=='ARBITRARY_XML')
        payload_el=ET.fromstring('<e:Payload xmlns:e="urn:external:test" answer="42"><e:Child/></e:Payload>')
        values[any_field.path]=payload_el
        values[any_field.path.rsplit('/',1)[0]]=None
        doc_uuid_path=any_field.path.rsplit('/',2)[0]+'/DocUUId'
        if doc_uuid_path in values:
            values[doc_uuid_path]=compute_doc_uuid_from_xml(ET.tostring(payload_el,encoding='unicode'))
        service=provider(self.rules)
        root=service.build_body(message,structure,values,mode=GenerationMode.TEST).serialize_xml_element()
        self.assertIsNotNone(root.find('.//{urn:external:test}Payload'))
        flat=service.extract_values(structure,ET.fromstring(ET.tostring(root)))
        self.assertTrue(service.validate_body(message,structure,flat,mode=GenerationMode.TEST).is_valid)

    def test_doc_uuid_nine_messages_modes_and_roundtrip(self):
        expected_codes = (
            'P.MM.01.MSG.012',
            'P.MM.01.MSG.020',
            'P.MM.01.MSG.021',
            'P.MM.01.MSG.023',
            'P.MM.01.MSG.024',
            'P.MM.01.MSG.028',
            'P.MM.01.MSG.029',
            'P.MM.01.MSG.031',
            'P.MM.01.MSG.032',
        )
        service = provider(self.rules)
        for code in expected_codes:
            message = self.messages[code]
            structure = self.structures[message.structure_id]
            doc_rules = [r for r in self.rules[code].structured_rules if r.get('kind') == 'doc_uuid_v5']
            base_values = sample_values(structure, message, self.rules[code])
            if code == 'P.MM.01.MSG.020':
                # MSG.020 specifies REQUIRED RegistrationDossierDocDetails/DocUUId without doc_uuid_v5.
                self.assertEqual(doc_rules, [])
                req_rules = [r for r in self.rules[code].structured_rules if r.get('target') == 'RegistrationDossierDocDetails/DocUUId' and r.get('operation') == 'REQUIRED']
                self.assertTrue(req_rules)
                with self.subTest(msg=code):
                    res = service.validate_body(message, structure, base_values, mode=GenerationMode.TEST)
                    self.assertTrue(res.is_valid)
                    missing = dict(base_values); missing.pop('RegistrationDossierDocDetails/DocUUId', None)
                    bad_res = service.validate_body(message, structure, missing, mode=GenerationMode.TEST)
                    self.assertFalse(bad_res.is_valid)
                continue
            self.assertTrue(doc_rules, f'Expected doc_uuid_v5 rule in {code}')
            with self.subTest(msg=code):
                # 1. Valid technical DocUUId in TEST mode
                test_res = service.validate_body(message, structure, base_values, mode=GenerationMode.TEST)
                for dr in doc_rules:
                    ev = next(e for e in test_res.rule_evaluations if e.rule_id == dr['rule_id'])
                    self.assertEqual(ev.status, RuleStatus.PASS)
                    self.assertEqual(ev.normative_uncertainty, DOC_UUID_NORMATIVE_BLOCKER)
                # 2. Incorrect DocUUId in TEST mode
                bad_uuid = dict(base_values)
                for dr in doc_rules:
                    bad_uuid[dr['target']] = '00000000-0000-4000-8000-000000000000'
                bad_res = service.validate_body(message, structure, bad_uuid, mode=GenerationMode.TEST)
                for dr in doc_rules:
                    ev = next(e for e in bad_res.rule_evaluations if e.rule_id == dr['rule_id'])
                    self.assertEqual(ev.status, RuleStatus.FAIL)
                # 3. Normative uncertainty blocks STRICT mode
                strict_res = service.validate_body(message, structure, base_values, mode=GenerationMode.STRICT)
                for dr in doc_rules:
                    ev = next(e for e in strict_res.rule_evaluations if e.rule_id == dr['rule_id'])
                    self.assertEqual(ev.status, RuleStatus.NOT_EVALUATED_EXTERNAL_REFERENCE)
                    self.assertEqual(ev.normative_uncertainty, DOC_UUID_NORMATIVE_BLOCKER)
                # 4. Missing input document payload in TEST mode
                no_doc = dict(base_values)
                for dr in doc_rules:
                    if dr.get('binary_source'):
                        no_doc.pop(dr['binary_source'], None)
                    for xs in dr.get('xml_sources') or ():
                        xs_base = xs[:-2] if xs.endswith('/*') else xs
                        for k in list(no_doc):
                            if k == xs_base or k.startswith(xs_base + '/'):
                                no_doc.pop(k, None)
                no_doc_res = service.validate_body(message, structure, no_doc, mode=GenerationMode.TEST)
                for dr in doc_rules:
                    ev = next(e for e in no_doc_res.rule_evaluations if e.rule_id == dr['rule_id'])
                    self.assertEqual(ev.status, RuleStatus.NOT_EVALUATED_EXTERNAL_CONTEXT)
                # 5. XML roundtrip in TEST mode
                xml_el = service.build_body(message, structure, base_values, mode=GenerationMode.TEST).serialize_xml_element()
                extracted = service.extract_values(structure, ET.fromstring(ET.tostring(xml_el)))
                rt_res = service.validate_body(message, structure, extracted, mode=GenerationMode.TEST)
                for dr in doc_rules:
                    ev = next(e for e in rt_res.rule_evaluations if e.rule_id == dr['rule_id'])
                    self.assertEqual(ev.status, RuleStatus.PASS)

    def test_actual_process_version_stays_blocked(self):
        with self.assertRaises(ProcessPackageValidationError) as error:EaeuXmlEngine.load_process(PACKAGE)
        self.assertEqual(error.exception.code,'PROCESS_VERSION_NOT_READY')
        status=json.loads((PACKAGE/'migration_status.json').read_text())
        self.assertIs(status['promotion_allowed'],False)


if __name__=='__main__':unittest.main()
