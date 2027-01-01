"""Read-only regrade of complete or interrupted RC6 batches. Does not run a model."""
import re,sys,json,hashlib,statistics
from collections import Counter
from pathlib import Path
from heldout import grade,ROOT,NAMES,BIG,SMALL

OUT=ROOT/'docs/evidence/rc6'
def group(rows):
    return dict(tested=len(rows),passed=sum(r['result']=='pass' for r in rows),
                failures={str(r['index']):r['result'] for r in rows if r['result']!='pass'})
def report(tag):
    if not re.fullmatch('[a-zA-Z0-9-]+',tag):raise ValueError('batch')
    dataset=ROOT/'tests/fresh.json'
    tasks=json.loads(dataset.read_text(encoding='utf8'))
    assert len(tasks)==80==len(set(x[1] for x in tasks))
    result={}
    fingerprints=[]
    for mode in ('2b','4b','auto'):
        path=OUT/(tag+'-'+mode+'.jsonl')
        if not path.exists():
            result[mode]={'untested':80}
            print(mode,'NOT RUN')
            continue
        info=json.loads(path.with_suffix('.manifest.json').read_text(encoding='utf8'))
        fingerprints.append(info['fingerprint'])
        assert info['protocol']=='internal-v2-seed73-480s-'+mode
        for n in ('fresh.json','strict.py','heldout.py'):
            assert info['fingerprint'][str(Path('tests')/n)]==hashlib.sha256((ROOT/'tests'/n).read_bytes()).hexdigest()
        rows=[json.loads(line) for line in path.read_text(encoding='utf8').splitlines()]
        ids=[r['index'] for r in rows]
        assert len(ids)==len(set(ids)) and set(ids)<=set(range(1,81))
        calls=[]
        for r in rows:
            who,prompt,kind,ref=tasks[r['index']-1]
            assert r['prompt']==prompt and r['kind']==kind and r['role']==(NAMES[who] if who>=0 else 'Team')
            assert r['protocol']==mode
            if r['result']!='timeout':
                job=dict(r,history=r['steps'],model=info['model'])
                assert grade(job,mode=='auto',kind,ref,who)==r['result']
            ai=[x for x in r['steps'] if x.get('source')=='本机 AI']
            if mode!='auto':assert len(ai)==len(r['steps'])
            if mode!='auto' and r['result']=='pass':assert len(ai)==(4 if who==-1 else 1)
            for s in ai:
                m=s.get('metrics',{})
                if s.get('out'):
                    assert m.get('tokens',0)>0 and m['model'] in ([BIG,SMALL] if mode=='auto' else [info['model']])
                if m.get('tokens',0)>0:calls.append(m)
            assert len(r['raw'])>=sum(bool(s.get('out')) for s in ai)
        byrole={role:group([r for r in rows if r['role']==role]) for role in NAMES+['Team']}
        kinds={kind:group([r for r in rows if r['kind']==kind]) for kind in sorted({x[2] for x in tasks})}
        metrics={}
        for model in (SMALL,BIG):
            real=[m for m in calls if m['model']==model]
            if not real:continue
            warm=[m for m in real if m['load_ms']<1000]
            metrics[model]=dict(calls=len(real),tokens=sum(m['tokens'] for m in real),first=real[0]['first_ms'],
                warm=len(warm),median_first=statistics.median(m['first_ms'] for m in warm) if len(warm)>=5 else None,
                speed=statistics.median(m['tokens_s'] for m in warm) if len(warm)>=5 else None,
                maxResident=max(len(m.get('loaded',[])) for m in real),
                peakModelMiB=max((x['vram']/1048576 for m in real for x in m.get('loaded',[])),default=None))
        diagnostics=Counter()
        for r in rows:
            fail=r['result']
            if fail=='pass':continue
            if fail=='timeout':key='timeout'
            elif fail=='timeout-or-limit':key='output-limit' if '输出上限' in r.get('error','') else 'timeout-or-limit'
            elif fail in ('invalid-json','empty'):key='format'
            elif fail=='unexpected-file-or-event':key='side-effect'
            elif fail in ('tool-error','wrong-route','missing-clarification','unexpected-wait'):key='tool-or-routing'
            elif fail=='model-error':key='model-or-validation'
            elif fail=='team-incomplete':key='handoff'
            elif fail=='content' and r['kind']=='titles' and len(r['steps'][-1].get('out','').split('|'))!=3:key='format'
            else:key='content'
            diagnostics[key]+=1
        assert sum(diagnostics.values())==sum(r['result']!='pass' for r in rows)
        conflicts=[r['index'] for r in rows if (r.get('acceptance') or {}).get('conflict')]
        withtools=[r['index'] for r in rows if any(s['source']=='工具' for s in r['steps'])]
        verified=[r['index'] for r in rows if (r.get('acceptance') or {}).get('reviewed')]
        report=dict(group(rows),untested=80-len(rows),roles=byrole,kinds=kinds,
                    diagnostics=dict(diagnostics),status=dict(Counter(r['result'] for r in rows)),metrics=metrics,conflicts=conflicts,
                    tools=withtools,reviewed=verified,withoutGeneration=[r['index'] for r in rows if not r['raw']],
                    sideEffects=[r['index'] for r in rows if r['files'] or r['event']])
        print(mode,report['passed'],report['tested'],report['status'],{k:v['passed'] for k,v in byrole.items()})
        print('token records',len(calls),'conflicts',len(conflicts),'verified',len(verified),'effects',report['sideEffects'])
        result[mode]=report
    assert all(f==fingerprints[0] for f in fingerprints)
    return result
def followups(tag,base,roles,only_auto=False):
    """Recheck failure-only results against the archived parent, without model calls."""
    if not all(re.fullmatch('[a-zA-Z0-9-]+',s) for s in (tag,base)):raise ValueError('batch')
    tasks=json.loads((ROOT/'tests/fresh.json').read_text(encoding='utf8'))
    table={}
    for mode in (('auto',) if only_auto else ('2b','4b','auto')):
        series='auto' if mode=='auto' else 'raw'
        source=OUT/(base+'-'+mode+'.jsonl')
        original=source.exists()
        if only_auto or not original:
            source=OUT/(base+'-'+series+'-'+mode+'.jsonl')
            original=False
        parent=[json.loads(x) for x in source.read_text(encoding='utf8').splitlines()]
        parent_ids={r['index'] for r in parent}
        assert parent and len(parent)==len(parent_ids) and parent_ids<=set(range(1,81))
        if original:assert len(parent)==80
        for row in parent:
            assert row['prompt']==tasks[row['index']-1][1] and row.get('protocol',row.get('mode'))==mode
        selected=roles[mode] if isinstance(roles,dict) else roles
        expected=[r['index'] for r in parent if r['result']!='pass' and tasks[r['index']-1][0] in selected]
        file=OUT/(tag+'-'+series+'-'+mode+'.jsonl')
        info=json.loads(file.with_suffix('.manifest.json').read_text(encoding='utf8'))
        assert info['protocol']=='failure-only-'+series+'-'+str(sorted(expected))+'-'+hashlib.sha256(source.read_bytes()).hexdigest()
        assert info['model']=={'2b':SMALL,'4b':BIG,'auto':'auto'}[mode]
        for name in ('strict.py','heldout.py','fresh.json','followup.py'):
            assert info['fingerprint'][str(Path('tests')/name)]==hashlib.sha256((ROOT/'tests'/name).read_bytes()).hexdigest()
        rows=[json.loads(x) for x in file.read_text(encoding='utf8').splitlines()]
        assert sorted(r['index'] for r in rows)==sorted(expected)
        counts=Counter()
        for row in rows:
            i=row['index']
            who,prompt,kind,ref=tasks[i-1]
            j=row['job']
            assert row['prior']==source.stem and row['series']==series and row['mode']==mode
            assert prompt==row['prompt']==j['text'] and j['target']==who and j['model']==info['model']
            if row['result']!='timeout':assert grade(j,series=='auto',kind,ref,who)==row['result']
            assert not j['files'] and not j.get('event')
            ai=[s for s in j['history'] if s['source']=='本机 AI']
            if series=='raw':assert len(ai)==len(j['history'])
            if row['result']=='pass' and series=='raw':assert row['real'] and len(ai)==(4 if who==-1 else 1)
            for step in ai:
                metrics=step.get('metrics',{})
                if step.get('out'):
                    assert metrics['tokens']>0 and metrics['model'] in ([SMALL,BIG] if series=='auto' else [info['model']])
                if metrics.get('tokens'):counts[metrics['model']]+=1
            assert len(row['raw'])>=sum(bool(s.get('out')) for s in ai)
        byrole={NAMES[who] if who>=0 else 'Team':group([r for r in rows if r['job']['target']==who]) for who in selected}
        table[mode]=dict(group(rows),roles=byrole,calls=dict(counts))
        print(mode,group(rows),dict(counts),{k:(v['passed'],v['tested']) for k,v in byrole.items()})
    return table

if __name__=='__main__':
    if len(sys.argv)>2 and sys.argv[1]=='--product':
        followups(sys.argv[2],sys.argv[3],[int(x) for x in sys.argv[4:]],only_auto=True)
        sys.exit(0)
    if len(sys.argv)>2 and sys.argv[1]=='--followup':
        # Per-mode role sets are comma separated, in 2B, 4B, auto order.
        which=sys.argv[4:]
        if any(',' in s for s in which):
            assert len(which)==3
            roles={m:[int(x) for x in val.split(',')] for m,val in zip(('2b','4b','auto'),which)}
        else:roles=[int(x) for x in which]
        followups(sys.argv[2],sys.argv[3],roles)
        sys.exit(0)
    data=report(sys.argv[1])
    if any(v['untested'] for v in data.values()):sys.exit(1)
    with (OUT/(sys.argv[1]+'-summary.json')).open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
