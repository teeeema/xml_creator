"""Closed source grammar for additional local predicates, not runtime NLP.

Quoted labels are replaced with their literal QName token before grammar checks:
conjunctions in an official field name are never interpreted as rule operators.
Ambiguous bindings and unrecognized clauses stay deferred.
"""
import re
import json
from pathlib import Path

AVAILABLE_CLASSIFIERS={p.stem for p in (Path(__file__).resolve().parents[1]/"classifiers").glob("*.json")}
from compile_structures import clean

REFERENCE=re.compile(r'(?:реквизит(?:а|ов|ы)?\s*)?«[^»]+»\s*\(([a-z]+):\s*([A-Za-z0-9_]+)\)')


def bind_local(row, structure):
    names=[]
    def token(m):
        names.append((m[1],m[2]));return 'Q'+str(len(names)-1)
    text=REFERENCE.sub(token,clean(row['requirement']))
    text=re.sub(r'\s+',' ',text).strip().rstrip('.')
    fields=structure['fields'];by_id={f['field_id']:f for f in fields}
    def matches(index, parent=None):
        q=names[int(index)]
        return [f for f in fields if (f['namespace_prefix'],f['xml_name'])==q and (parent is None or f['path'].startswith(parent['path']+'/'))]
    def one(index,parent=None):
        found=matches(index,parent)
        if parent is not None:
            direct=[f for f in found if f['parent']==parent['field_id']]
            if direct: found=direct
        return found[0] if len(found)==1 else None
    def ancestors(f):
        result=[];p=by_id.get(f['parent'])
        while p:result.insert(0,p['path']);p=by_id.get(p['parent'])
        return result
    def atom(f,operation,**extra):
        return dict(kind='field_constraint',operation=operation,target=f['path'],ancestors=ancestors(f),
                    container=any(g['parent']==f['field_id'] and g['kind']!='ATTRIBUTE' for g in fields),**extra)
    def make(index,op,parent=None,**extra):
        f=one(index,parent);return [atom(f,op,**extra)] if f else []
    def literal(s):return re.split(r'\s+[–-]\s+',s)[0]
    def enum_values(s):return re.findall(r'(?:^|;)\s*«?(\d+)\s*[–-]',s)
    # Complete unary sentences, with an explicit parent qualifier where supplied.
    m=re.fullmatch(r'(должен быть заполнен|не заполняется|не должен быть заполнен) Q(\d+)(?: в составе (?:сложного )?Q(\d+))?',text)
    if m:
        parent=one(m[3]) if m[3] else None
        if m[3] and parent is None:return [],'AMBIGUOUS_PARENT_BINDING'
        result=make(m[2],'REQUIRED' if m[1]=='должен быть заполнен' else 'FORBIDDEN',parent)
        if result:return result,None
    m=re.fullmatch(r'(?:в составе (?:сложного )?Q(\d+)|в каждом экземпляре Q(\d+)) Q(\d+) должен быть заполнен',text)
    if m:
        parent=one(m[1] or m[2]);result=make(m[3],'REQUIRED',parent) if parent else []
        if result:return result,None
    m=re.fullmatch(r'(?:в электронном сообщении должен передаваться 1 экземпляр|должен быть заполнен (?:только )?(?:1|один) экземпляр|должен присутствовать ровно один экземпляр) Q(\d+)',text)
    if m:
        result=make(m[1],'CARDINALITY',min_occurs=1,max_occurs=1)
        if result:return result,None
    # Universal child requirement: source explicitly says "any complex fields".
    m=re.fullmatch(r'если Q(\d+) в составе любых сложных реквизитов заполнен, то в его составе Q(\d+) должен быть заполнен',text)
    if m:
        output=[]
        for parent in matches(m[1]):
            target=one(m[2],parent)
            if target is None:return [],'UNRESOLVED_UNIVERSAL_CHILD'
            output.append(atom(target,'REQUIRED'))
        if output:return output,None
    # Local child presence and binary alternatives under the same source parent.
    m=re.fullmatch(r'если Q(\d+)\s*заполнен, то в его составе должен быть заполнен Q(\d+)(?: (?:или|и \(или\)) Q(\d+))?',text)
    if m:
        parents=matches(m[1])
        output=[]
        for parent in parents:
            first=one(m[2],parent)
            second=one(m[3],parent) if m[3] else None
            if (not first or not second) and m[3]:
                # Fallback to shallowest sibling pair inside parent when intermediate container exists.
                c1=sorted(matches(m[2],parent),key=lambda f:f['depth'])
                c2=sorted(matches(m[3],parent),key=lambda f:f['depth'])
                if c1 and c2 and c1[0]['parent']==c2[0]['parent']:
                    first,second=c1[0],c2[0]
            if first and not m[3]:output.append(atom(first,'REQUIRED'))
            elif first and second and first['parent']==second['parent']:
                output.append(atom(first,'AT_LEAST_ONE',targets=[first['path'],second['path']]))
            else:output=[];break
        if output:return output,None
    # Parent-qualified presence: the verb may precede the child reference.
    m=re.fullmatch(r'в составе (?:сложного |заполненного )?Q(\d+) должен быть заполнен Q(\d+)(?: (?:или|и \(или\)) Q(\d+))?',text)
    if m:
        parent=one(m[1]);first=one(m[2],parent) if parent else None
        second=one(m[3],parent) if parent and m[3] else None
        if first and not m[3]:return [atom(first,'REQUIRED')],None
        if first and second and first['parent']==second['parent']:
            return [atom(first,'AT_LEAST_ONE',targets=[first['path'],second['path']])],None
    m=re.fullmatch(r'должен быть заполнен Q(\d+) (?:либо|и \(или\)) Q(\d+)',text)
    if m:
        first,second=one(m[1]),one(m[2])
        if first and second and first['parent']==second['parent']:
            return [atom(first,'AT_LEAST_ONE',targets=[first['path'],second['path']])],None
    m=re.fullmatch(r'не заполняются Q(\d+) и Q(\d+)',text)
    if m:
        first,second=one(m[1]),one(m[2])
        if first and second:
            return [atom(first,'FORBIDDEN'),atom(second,'FORBIDDEN')],None
    m=re.fullmatch(r'в составе (?:сложного )?Q(\d+) должны быть заполнены (Q\d+(?:,\s*Q\d+)+)',text)
    if m:
        parent=one(m[1])
        if parent:
            targets=[one(i,parent) for i in re.findall(r'Q(\d+)',m[2])]
            if targets and all(targets):
                return [atom(t,'REQUIRED') for t in targets],None
    m=re.fullmatch(r'в составе (?:сложного )?Q(\d+) должен быть заполнен только Q(\d+)',text)
    if m:
        parent=one(m[1]);target=one(m[2],parent) if parent else None
        if parent and target:
            others=[f for f in fields if f['parent']==parent['field_id'] and f['field_id']!=target['field_id']]
            return [atom(target,'REQUIRED'),*[atom(other,'FORBIDDEN') for other in others]],None
    m=re.fullmatch(r'если Q(\d+) в составе любых сложных реквизитов заполнен, то в его составе (.+)',text)
    if m:
        unary=re.fullmatch(r'Q(\d+) заполняется обязательно',m[2])
        binary=re.fullmatch(r'должен быть заполнен Q(\d+) или Q(\d+)',m[2])
        output=[]
        for parent in matches(m[1]):
            if unary:
                first=one(unary[1],parent)
                if first is None:return [],'UNRESOLVED_UNIVERSAL_CHILD'
                output.append(atom(first,'REQUIRED'))
            elif binary:
                first,second=one(binary[1],parent),one(binary[2],parent)
                if first is None or second is None or first['parent']!=second['parent']:return [],'UNRESOLVED_UNIVERSAL_CHILD'
                output.append(atom(first,'AT_LEAST_ONE',targets=[first['path'],second['path']]))
        if output:return output,None
    m=re.fullmatch(r'Q(\d+) не заполняется',text)
    if m:
        result=make(m[1],'FORBIDDEN')
        if result:return result,None
    m=re.fullmatch(r'должно быть заполнено не более одного экземпляра Q(\d+)',text)
    if m:
        result=make(m[1],'CARDINALITY',min_occurs=0,max_occurs=1)
        if result:return result,None
    m=re.fullmatch(r'(?:должен быть заполнен Q(\d+)|Q(\d+) должен быть заполнен), а атрибут «[^»]+» \(атрибут (\w+)\) в его составе должен содержать значение «([^»]+)»',text)
    if m:
        parent=one(m[1] or m[2])
        attrs=[f for f in fields if parent and f['parent']==parent['field_id'] and f['kind']=='ATTRIBUTE' and f['xml_name']==m[3]]
        if parent and len(attrs)==1:return [atom(parent,'REQUIRED'),atom(attrs[0],'FIXED',value=m[4])],None
    m=re.fullmatch(r'Q(\d+) должен быть заполнен и должен содержать информацию о текущем этапе',text)
    if m:
        result=make(m[1],'REQUIRED')
        if result:return result,'CURRENT_STAGE_SEMANTICS_NOT_IMPLEMENTED'
    m=re.fullmatch(r'Q(\d+) может принимать следующие значения:(.+)',text)
    if m:
        values=enum_values(m[2]);result=make(m[1],'ENUM',allowed_values=values) if values else []
        if result:return result,None
    # Enumerations explicitly printed in a requirement, never invented datasets.
    m=re.fullmatch(r'если Q(\d+) заполнен\s*, то (?:он должен соответствовать|его значение должно соответствовать|соответствует) одному из (?:следующих )?значений:(.+)',text)
    if m:
        values=enum_values(m[2]);targets=matches(m[1]) if values else []
        if targets:return [atom(t,'ENUM',allowed_values=values) for t in targets],None
    m=re.fullmatch(r'если атрибут «[^»]+» \(атрибут (\w+)\) заполнен, то он должен соответствовать одному из следующих значений:(.+)',text)
    if m:
        values=enum_values(m[2])
        attrs=[f for f in fields if f['kind']=='ATTRIBUTE' and f['xml_name']==m[1]]
        if values and len(attrs)==1:return [atom(attrs[0],'ENUM',allowed_values=values)],None
    m=re.fullmatch(r'Q(\d+) должен быть заполнен и должен соответствовать (?:1 из|одному из следующих|одному из) значений:(.+)',text)
    if m:
        values=enum_values(m[2]);f=one(m[1])
        if values and f:return [atom(f,'REQUIRED'),atom(f,'ENUM',allowed_values=values)],None
    m=re.fullmatch(r'Q(\d+) должен соответствовать одному из следующих значений:(.+)',text)
    if m:
        values=enum_values(m[2]);result=make(m[1],'ENUM',allowed_values=values) if values else []
        if result:return result,None
    # Conditional local predicates. Never broadcast a deeper condition upwards.
    m=re.fullmatch(r'если (?:значение )?Q(\d+) соответствует значению «([^»]+)», то (.+)',text)
    if m:
        condition=one(m[1]);tail=m[3].rstrip('»')
        single=re.fullmatch(r'(?:должен быть заполнен )?Q(\d+)(?: (не заполняется|должен быть заполнен|заполняется обязательно))?',tail)
        at_least_one_inst=re.fullmatch(r'должен быть заполнен хотя бы 1 экземпляр Q(\d+)',tail)
        alternative=re.fullmatch(r'должен быть заполнен Q(\d+) и \(или\) Q(\d+)',tail)
        forbidden=re.fullmatch(r'не должны быть заполнены реквизиты:(Q\d+(?:;Q\d+)*)',tail)
        targets=[];operation=None
        if single and (tail.startswith('должен быть заполнен ') or single[2]):
            target=one(single[1]);targets=[target] if target else [];operation='FORBIDDEN' if single[2]=='не заполняется' else 'REQUIRED'
        elif at_least_one_inst:
            target=one(at_least_one_inst[1]);targets=[target] if target else [];operation='CARDINALITY'
        elif alternative:
            targets=[one(alternative[1]),one(alternative[2])];operation='AT_LEAST_ONE'
        elif forbidden:
            targets=[one(i) for i in re.findall(r'Q(\d+)',forbidden[1])];operation='FORBIDDEN'
        if condition and targets and all(targets):
            if all(condition['parent']==t['parent'] or (by_id.get(condition['parent']) and by_id[condition['parent']]['path'] in ancestors(t)) or (by_id.get(t['parent']) and by_id[t['parent']]['path'] in ancestors(condition)) for t in targets):
                clause={'target':condition['path'],'allowed_values':[literal(m[2])]}
                if operation=='AT_LEAST_ONE' and len({t['parent'] for t in targets})==1:
                    return [atom(targets[0],operation,targets=[t['path'] for t in targets],condition=clause)],None
                if operation=='CARDINALITY':
                    return [atom(t,'CARDINALITY',min_occurs=1,max_occurs=None,condition=clause) for t in targets],None
                if operation!='AT_LEAST_ONE':return [atom(t,operation,condition=clause) for t in targets],None
        # Paired local condition/target across multiple occurrences sharing a parent.
        if single and single[2] in ('должен быть заполнен','заполняется обязательно') and not condition:
            target=one(single[1])
            if target:
                cond=one(m[1],by_id.get(target['parent']))
                if cond and cond['parent']==target['parent']:
                    return [atom(target,'REQUIRED',condition={'target':cond['path'],'allowed_values':[literal(m[2])]})],None
            conds=matches(m[1]);output=[]
            for c in conds:
                p=by_id.get(c['parent']);t=one(single[1],p) if p else None
                if t and t['parent']==c['parent']:
                    output.append(atom(t,'REQUIRED',condition={'target':c['path'],'allowed_values':[literal(m[2])]}))
                else:output=[];break
            if output:return output,None
    # Parent-filled local constraints ("если заполнен Q0, то в его составе ...").
    m=re.fullmatch(r'если заполнен Q(\d+), то в его составе (.+)',text)
    if m:
        parent=one(m[1]);tail=m[2]
        if parent:
            t1=re.fullmatch(r'должен быть заполнен Q(\d+)',tail)
            if t1:
                child=one(t1[1],parent)
                if child:return [atom(child,'REQUIRED')],None
            t2=re.fullmatch(r'не заполняется Q(\d+)',tail)
            if t2:
                child=one(t2[1],parent)
                if child:return [atom(child,'FORBIDDEN')],None
            t3=re.fullmatch(r'не заполняются Q(\d+) и Q(\d+)',tail)
            if t3:
                c1,c2=one(t3[1],parent),one(t3[2],parent)
                if c1 and c2:return [atom(c1,'FORBIDDEN'),atom(c2,'FORBIDDEN')],None
            t4=re.fullmatch(r'Q(\d+) должен соответствовать значению «([^»]+)»',tail)
            if t4:
                child=one(t4[1],parent)
                if child:return [atom(child,'FIXED',value=literal(t4[2]))],None
            t5=re.fullmatch(r'должен быть заполнен Q(\d+), а атрибут «[^»]+» \(атрибут (\w+)\) в его составе должен содержать значение «([^»]+)»',tail)
            if t5:
                child=one(t5[1],parent)
                attrs=[f for f in fields if child and f['parent']==child['field_id'] and f['kind']=='ATTRIBUTE' and f['xml_name']==t5[2]]
                if child and len(attrs)==1:return [atom(child,'REQUIRED'),atom(attrs[0],'FIXED',value=t5[3])],None
    # Conditional attribute alternative on shared parents.
    m=re.fullmatch(r'если атрибут «[^»]+» \(атрибут (\w+)\) не заполнен, то атрибут «[^»]+» \(атрибут (\w+)\) заполняется обязательно',text)
    if m:
        first_attrs=[f for f in fields if f['kind']=='ATTRIBUTE' and f['xml_name']==m[1]]
        output=[]
        for fa in first_attrs:
            peers=[f for f in fields if f['parent']==fa['parent'] and f['kind']=='ATTRIBUTE' and f['xml_name']==m[2]]
            if len(peers)==1:output.append(atom(fa,'AT_LEAST_ONE',targets=[fa['path'],peers[0]['path']]))
            else:output=[];break
        if output:return output,None
    # Compound OR condition on two sibling fields -> required + forbidden siblings.
    m=re.fullmatch(r'если значение Q(\d+) или Q(\d+) соответствует значению «([^»]+)», то в составе (?:сложного )?Q(\d+) должен быть заполнен Q(\d+), а Q(\d+) и Q(\d+) не заполняются',text)
    if m:
        c1,c2,parent=one(m[1]),one(m[2]),one(m[4])
        req=one(m[5],parent) if parent else None
        f1=one(m[6],parent) if parent else None
        f2=one(m[7],parent) if parent else None
        if c1 and c2 and parent and req and f1 and f2 and {c1['parent'],c2['parent'],req['parent'],f1['parent'],f2['parent']}=={parent['field_id']}:
            val=literal(m[3])
            role_codes={
                'действующее вещество':'01',
                'вспомогательное вещество':'02',
                'реагент':'03',
            }
            c1_val=role_codes.get(val,val) if c1['xml_name']=='DrugSubstanceRoleCode' else val
            clause={'target':c2['path'],'allowed_values':[val],'any_of':[{'target':c2['path'],'allowed_values':[val]},{'target':c1['path'],'allowed_values':[c1_val]}]}
            return [atom(req,'REQUIRED',condition=clause),atom(f1,'FORBIDDEN',condition=clause),atom(f2,'FORBIDDEN',condition=clause)],None
    # Repeated-group cardinality condition: if at least N instances of Q1, Q2 inside Q1 is required.
    m=re.fullmatch(r'если заполнено не менее (\d+) экземпляров Q(\d+), то Q(\d+) в составе Q(\d+) должен быть заполнен',text)
    if m and names[int(m[2])]==names[int(m[4])]:
        parent=one(m[2]);target=one(m[3],parent) if parent else None
        if parent and target and target['parent']==parent['field_id']:
            return [atom(target,'REQUIRED',condition={'target':parent['path'],'min_occurs':int(m[1])})],None
    # Suffix-conditional required field (single value or enumerated values).
    m=re.fullmatch(r'Q(\d+) заполняется обязательно, если значение Q(\d+) соответствует (?:значению «([^»]+)»|одному из следующих значений:(.+))',text)
    if m:
        target,cond=one(m[1]),one(m[2])
        if target and cond and target['parent']==cond['parent']:
            vals=[literal(m[3])] if m[3] else enum_values(m[4])
            if vals:return [atom(target,'REQUIRED',condition={'target':cond['path'],'allowed_values':vals})],None
    # Conditional required + two forbidden siblings (RegistrationFileIndicator 0/1).
    m=re.fullmatch(r'если значение Q(\d+) соответствует значению «([^»]+)», то должен быть заполнен Q(\d+),\s*(?:а Q(\d+) и Q(\d+) не заполняются|не допускается заполнение Q(\d+) и Q(\d+))',text)
    if m:
        cond=one(m[1]);parent=by_id.get(cond['parent']) if cond else None
        req=one(m[3],parent) if parent else None
        f1=one(m[4] or m[6],parent) if parent else None
        f2=one(m[5] or m[7],parent) if parent else None
        if cond and req and f1 and f2 and {cond['parent'],req['parent'],f1['parent'],f2['parent']}=={parent['field_id']}:
            clause={'target':cond['path'],'allowed_values':[literal(m[2])]}
            return [atom(req,'REQUIRED',condition=clause),atom(f1,'FORBIDDEN',condition=clause),atom(f2,'FORBIDDEN',condition=clause)],None
    # InbulkIndicator & PackageFormDetails / PackageDetails conditional rules.
    m=re.fullmatch(r'если Q(\d+) соответствует значению «([^»]+)»,\s*(?:то )?(.+)',text)
    if m:
        cond=one(m[1]);tail=m[3]
        if cond:
            clause={'target':cond['path'],'allowed_values':[literal(m[2])]}
            p1=re.fullmatch(r'в составе (?:сложного )?Q(\d+) должен быть заполнен Q(\d+) или Q(\d+)',tail)
            if p1:
                sub=one(p1[1]);a=one(p1[2],sub) if sub else None;b=one(p1[3],sub) if sub else None
                if sub and a and b and a['parent']==b['parent'] and by_id.get(cond['parent']) and by_id[cond['parent']]['path'] in ancestors(a):
                    return [atom(a,'AT_LEAST_ONE',targets=[a['path'],b['path']],condition=clause)],None
            p2=re.fullmatch(r'Q(\d+) в составе (?:сложного )?(?:реквизита )?(?:в )?Q(\d+) не заполняется',tail)
            if p2:
                sub=one(p2[2])
                direct=[f for f in fields if sub and f['parent']==sub['field_id'] and (f['namespace_prefix'],f['xml_name'])==names[int(p2[1])]]
                if len(direct)==1 and (cond['parent']==sub['field_id'] or (by_id.get(cond['parent']) and by_id[cond['parent']]['path'] in ancestors(direct[0]))):
                    return [atom(direct[0],'FORBIDDEN',condition=clause)],None
            p3=re.fullmatch(r'в составе (?:сложного )?Q(\d+) в составе Q(\d+) Q(\d+) обязателен для заполнения, и Q(\d+), Q(\d+) не заполняются',tail)
            if p3:
                s1=one(p3[1]);s2=one(p3[2],s1) if s1 else None
                req=one(p3[3],s2) if s2 else None;f1=one(p3[4],s2) if s2 else None;f2=one(p3[5],s2) if s2 else None
                if req and f1 and f2 and by_id.get(cond['parent']) and by_id[cond['parent']]['path'] in ancestors(req):
                    return [atom(req,'REQUIRED',condition=clause),atom(f1,'FORBIDDEN',condition=clause),atom(f2,'FORBIDDEN',condition=clause)],None
            p4=re.fullmatch(r'в составе (?:сложного )?Q(\d+) в составе Q(\d+) Q(\d+), Q(\d+) обязательны для заполнения',tail)
            if p4:
                s1=one(p4[1]);s2=one(p4[2],s1) if s1 else None
                r1=one(p4[3],s2) if s2 else None;r2=one(p4[4],s2) if s2 else None
                if r1 and r2 and by_id.get(cond['parent']) and by_id[cond['parent']]['path'] in ancestors(r1):
                    return [atom(r1,'REQUIRED',condition=clause),atom(r2,'REQUIRED',condition=clause)],None
    # Explicit uniqueness inside a repeated source parent.
    m=re.fullmatch(r'значения Q(\d+) не могут повторяться среди экземпляров Q(\d+)',text)
    if m:
        parent=one(m[2]);target=one(m[1],parent) if parent else None
        if target:
            rule=atom(target,'UNIQUE');rule['ancestors']=ancestors(parent)
            return [rule],None
    # Every participating country has a source-defined role by its position.
    m=re.fullmatch(r'(?:должны присутствовать|должны быть заполнены) один или несколько экземпляров Q(\d+), из которых первый экземпляр должен содержать Q(\d+), соответствующий значению «([^»]+)», а в других экземплярах этот реквизит должен соответствовать значению «([^»]+)»',text)
    if m:
        parent=one(m[1]);target=one(m[2],parent) if parent else None
        if target:
            position=atom(target,'POSITIONAL_VALUES',first_value=literal(m[3]),other_value=literal(m[4]))
            position['ancestors']=ancestors(parent)
            return [atom(parent,'CARDINALITY',min_occurs=1,max_occurs=None),position],None
    # Extract the independent fixed classifier attribute, leaving lookup deferred.
    m=re.fullmatch(r'если Q(\d+)(?: в составе любых сложных реквизитов)? заполнен, то его значение должно соответствовать коду .+(?:классификатор|справочник).+а атрибут «[^»]+» \(атрибут (\w+)\) в его составе должен содержать значение «([^»]+)»',text)
    if m and len(names)==1:
        parents=matches(m[1]) if 'в составе любых сложных реквизитов' in text else ([one(m[1])] if one(m[1]) else [])
        output=[]
        for parent in parents:
            attrs=[f for f in fields if f['parent']==parent['field_id'] and f['kind']=='ATTRIBUTE' and f['xml_name']==m[2]]
            if len(attrs)!=1:return [],'UNRESOLVED_CLASSIFIER_ATTRIBUTE'
            output.append(atom(attrs[0],'FIXED',value=m[3]))
            if m[3] in AVAILABLE_CLASSIFIERS:
                output.append(atom(parent,'CLASSIFIER',classifier_ref=m[3]))
        if output:return output,None if m[3] in AVAILABLE_CLASSIFIERS else 'EXTERNAL_CLASSIFIER_LOOKUP'
    return [],'NEEDS_NORMATIVE_INTERPRETATION'
