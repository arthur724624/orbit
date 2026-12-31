"""Supplementary classifications only. No rewriting original scores, no executing code."""
import ast
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'docs/evidence/rc4'
def normalized_guard(text):
    # Restrict equivalence to a numeric denominator and a literal None fallback.
    try:node=ast.parse(text.strip(),mode='eval').body
    except (SyntaxError,ValueError,RecursionError):return
    if not isinstance(node,ast.IfExp):return
    test,yes,no=node.test,node.body,node.orelse
    if isinstance(test,ast.Compare):
        if len(test.ops)!=1 or not isinstance(test.ops[0],(ast.Eq,ast.NotEq)):return
        check=test.comparators[0]
        if not isinstance(check,ast.Constant) or type(check.value) not in (int,float) or check.value!=0:return
        if isinstance(test.ops[0],ast.Eq):yes,no=no,yes
        test=test.left
    if not isinstance(test,ast.Name) or not isinstance(no,ast.Constant) or no.value is not None:return
    if not isinstance(yes,ast.BinOp) or not isinstance(yes.op,ast.Div):return
    if not isinstance(yes.left,ast.Name) or not isinstance(yes.right,ast.Name) or yes.right.id!=test.id:return
    return (yes.left.id,yes.right.id)

def equivalent(left,right):
    a=normalized_guard(left)
    return a is not None and a==normalized_guard(right)

def converted_period(step,ref):
    data=step.get('calculation',{})
    first=step.get('out','').split('\n')[0]
    scale={'年计':('月','年','×'),'月均':('年','月','÷')}.get(data.get('operation'))
    if not scale or len(data.get('samples',[]))!=1:return False
    unit=re.escape(data.get('unit',''))
    a,b,op=scale
    num=r'([+-]?\d+(?:\.\d+)?)'
    match=re.fullmatch(unit+num+'/'+a+' '+op+' 12 = '+unit+num+'/'+b,first)
    if not match:return False
    raw=Decimal(data['samples'][0]['value'])
    target=raw*12 if op=='×' else raw/12
    return Decimal(match[1])==raw and Decimal(match[2])==target==Decimal(str(ref))

def rows(path):
    return [json.loads(l) for l in path.read_text(encoding='utf8').splitlines()]

def report(tag):
    answers=json.loads((ROOT/'tests/holdout.json').read_text(encoding='utf8'))
    batches={}
    for short,label in [('2b','small'),('4b','big')]:
        src=rows(ROOT/'docs/evidence/live'/('rc4-'+label+'-01.jsonl'))
        records=[r for r in src if r.get('tool_passed') is not None]
        recovered=[r['index'] for r in records if not r['tool_passed'] and converted_period(r['steps'][-1],r['check'][1])]
        print('Time and numeric tools',short,'original',sum(r['tool_passed'] for r in records),'of',len(records),'unit-aware additions',recovered)
        batches['legacy-'+short]={r['index'] for r in src if not r['passed']}
        batches['raw-'+short]={r['index'] for r in rows(E/('blind01-'+short+'.jsonl')) if r['result']!='pass'}
    batches['auto-auto']={r['index'] for r in rows(E/'retry-01.jsonl') if r['result']!='pass'}
    for group,ids in batches.items():
        name=tag+'-'+group
        items=rows(E/(name+'.jsonl'))
        assert sorted(r['index'] for r in items)==sorted(ids)
        assert (E/(name+'.manifest.json')).exists()
        modes=Counter()
        equivalent_ids=[]
        for r in items:
            for step in r['job']['history']:
                if step['source']=='本机 AI':
                    m=step.get('metrics',{})
                    assert m.get('model') and m.get('tokens',0)>0 and (group.endswith('auto') or ':'+r['mode']+'-' in m['model'])
                    modes[m['model']]+=1
            if r['result']=='pass' or group.startswith('legacy'):continue
            who,prompt,kind,ref=answers[r['index']-1]
            if kind=='ast' and equivalent(r['job']['steps'][-1].get('out',''),ref):equivalent_ids.append(r['index'])
        print(name,len(items),'IDs',sum(modes.values()),'generations',dict(Counter(r['result'] for r in items)),'equivalent only',equivalent_ids)
def audit_followup(tag,prior):
    """Check that only changed roles' outstanding failures ran, with their original prompts."""
    import hashlib
    from ai_cases import cases
    held=json.loads((ROOT/'tests/holdout.json').read_text(encoding='utf8'))
    legacy=list(cases())
    for group in ['legacy-2b','legacy-4b','raw-2b','raw-4b','auto-auto']:
        src=E/(prior+'-'+group+'.jsonl')
        path=E/(tag+'-'+group+'.jsonl')
        prompts=legacy if group.startswith('legacy') else held
        expected=sorted(r['index'] for r in rows(src) if r['result']!='pass'
                        and (group=='auto-auto' or prompts[r['index']-1][0] in (1,3,4,6)))
        items=rows(path)
        assert sorted(r['index'] for r in items)==expected
        manifest=json.loads(path.with_suffix('.manifest.json').read_text(encoding='utf8'))
        assert manifest['protocol'].endswith('-'+str(expected)+'-'+hashlib.sha256(src.read_bytes()).hexdigest())
        modes=Counter()
        equivalents=[]
        for r in items:
            i=r['index']
            assert r['prior']==src.stem and r['series']+'-'+r['mode']==group
            assert r['prompt']==prompts[i-1][1]==r['job']['text']
            metrics=[s.get('metrics',{}) for s in r['job']['history'] if s['source']=='本机 AI']
            assert metrics and r['real'] and len(r['raw'])>=len(metrics)
            for m in metrics:
                assert m.get('tokens',0)>0 and m['model']
                if group!='auto-auto':assert m['model']==manifest['model']
                modes[m['model']]+=1
            if prompts is held and r['result']!='pass' and held[i-1][2]=='ast':
                if equivalent(r['job']['steps'][-1].get('out',''),held[i-1][3]):equivalents.append(i)
        print(path.stem,len(items),'verified',dict(modes),dict(Counter(r['result'] for r in items)),'equivalent only',equivalents)

if __name__=='__main__':
    if not re.fullmatch('[a-zA-Z0-9-]+',sys.argv[1]):raise ValueError('tag')
    if len(sys.argv)==3:
        if not re.fullmatch('[a-zA-Z0-9-]+',sys.argv[2]):raise ValueError('prior')
        audit_followup(sys.argv[1],sys.argv[2])
    else:report(sys.argv[1])