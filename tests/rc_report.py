"""Summarize frozen first attempts. Scores never replace the raw records."""
import json,re,statistics as stats,sys
from collections import Counter
from pathlib import Path
from ai_cases import cases,score
from strict import legacy_strict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from workers import NAMES
from local_ai import SMALL,BIG
from structured import unpack
OUT=ROOT/'docs/evidence/rc4'
LIVE=ROOT/'docs/evidence/live'
def read(path):
    rows=[json.loads(v) for v in path.read_text(encoding='utf8').splitlines()]
    assert sorted(r['index'] for r in rows)==list(range(1,81))
    return sorted(rows,key=lambda x:x['index'])
def historical(r):
    outputs=[s['out'].split('\n依据：')[0].split('\n缺口：')[0] for s in r['steps'] if s['source']=='本机 AI' and 'out' in s]
    raw=[]
    for reply in r['raw']:
        try:
            obj=json.loads(reply)
            if 'result' in obj:raw.append(obj['result'])
            else:
                fmt=next(k for field,k in [('expression','expression'),('sequence','order'),('answer','citation'),('start_local','time'),('incorrect_draft_value','correction'),('equation','formula'),('verification','review')] if field in obj and not(field=='answer' and 'equation' in obj))
                raw.append(unpack(dict(prompt=r['prompt'],format=fmt),reply)['result'])
        except (KeyError,ValueError,TypeError,StopIteration):raw.append('')
    check=r['check']
    return dict(original=r['passed'],raw_fields=bool(len(raw) and score(check,raw)),supplement=bool(legacy_strict(check,outputs)))
def summarize():
    rows={}
    legacy=list(cases())
    fresh=json.loads((ROOT/'tests/holdout.json').read_text(encoding='utf8'))
    assert len(legacy)==len(fresh)==80
    for label,m in [('rc4-small-01',SMALL),('rc4-big-01',BIG),('blind01-2b',SMALL),('blind01-4b',BIG),('blind01-auto',None)]:
        old=label.startswith('rc4-')
        path=(LIVE if old else OUT)/(label+'.jsonl')
        data=read(path)
        allmetrics=[]
        for i,r in enumerate(data):
            assert r['prompt']==(legacy if old else fresh)[i][1]
            ai=[s for s in r['steps'] if s['source']=='本机 AI']
            if old:assert r['real'] and len(ai)==len(r['raw'])==(1 if r['role']!='Team' else 4)
            for s in ai:
                if s.get('out') or old:
                    assert s['metrics']['model'] in ([m] if m else [BIG,SMALL]) and s['metrics']['tokens']>0
                if s.get('metrics'):allmetrics.append(s['metrics'])
            r['grade']=historical(r) if old else dict(original=r['result']=='pass')
            r['assist']=any(s.get('source')=='工具' and s.get('out') for s in r['steps'])
        def group(items):
            return dict(n=len(items),passed=sum(v['grade']['original'] for v in items),
                        failed=[r['index'] for r in items if not r['grade']['original']],
                        causes=dict(Counter(r.get('result',r['status']) for r in items)))
        x=rows[label]=group(data)
        x['roles']={role:group([r for r in data if r['role']==role]) for role in NAMES+['Team']}
        assert all(v['n']==10 for v in x['roles'].values())
        x.update(untested=0,calls=len(allmetrics),models=dict(Counter(m['model'] for m in allmetrics)),
                 tool_jobs=sum(r['assist'] for r in data),status=dict(Counter(r['status'] for r in data)),
                 median_s=stats.median(r['duration'] for r in data),
                 maximum_resident=max(len(m.get('loaded',[])) for m in allmetrics))
        if old:
            x['grades']={str(r['index']):r['grade'] for r in data}
            x['counts']={k:sum(r['grade'][k] for r in data) for k in data[0]['grade']}
            x['changes']=[r['index'] for r in data if len(set(r['grade'].values()))!=1]
        print(label,x['passed'],[v['passed'] for v in x['roles'].values()],x['models'],x.get('counts'),x.get('changes'))
    return rows
if __name__=='__main__':
    results=summarize()
    raw=json.dumps(results,ensure_ascii=False,indent=2)
    name=OUT/'scorecard.json'
    if name.exists():assert json.loads(name.read_text(encoding='utf8'))==results
    else:name.write_text(raw,encoding='utf8')