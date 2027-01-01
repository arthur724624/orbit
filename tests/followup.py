"""Re-evaluate failures only. Preserve original inputs, denominators, grade and workflow."""
import sys,time,json,argparse,tempfile,hashlib,re
from pathlib import Path
from heldout import DATA,OUT,Queue,ROOT,ModelOnly,grade,batch,SERVICE,inference,SMALL,BIG
from live_suite import Historical
from ai_cases import cases,score
from contextlib import ExitStack

def read(p):
    data=[json.loads(x) for x in p.read_text(encoding='utf8').splitlines()]
    assert len(data)==len(set(r['index'] for r in data))
    return data

def retry(mode,series,prior,tag,roles=None,fresh=False):
    history=series=='legacy'
    prompts=list(cases()) if history else DATA
    directory=OUT
    if fresh:
        assert not history
        directory=ROOT/'docs/evidence/rc6'
        prompts=json.loads((ROOT/'tests/fresh.json').read_text(encoding='utf8'))
    source=(ROOT/'docs/evidence/live' if history and prior.startswith('rc4-') else directory)/(prior+'.jsonl')
    rows=read(source)
    ids=set()
    for r in rows:
        i=r['index']
        assert 0<i<=80 and r.get('prompt',r.get('job',{}).get('text'))==prompts[i-1][1]
        if fresh:assert r.get('protocol',r.get('mode'))==mode
        if roles is not None and prompts[i-1][0] not in roles:continue
        if history and 'passed' in r:
            assert r['model']==(SMALL if mode=='2b' else BIG)
            if not r['passed']:ids.add(i)
        elif r.get('result')!='pass':ids.add(i)
    if not ids:
        print('No outstanding failures for these roles',series,mode)
        return True
    if series=='auto':assert mode=='auto'
    if series=='raw':assert mode!='auto'
    model={'auto':'auto','2b':SMALL,'4b':BIG}[mode]
    path=directory/(tag+'-'+series+'-'+mode+'.jsonl')
    label='failure-only-'+series+'-'+str(sorted(ids))+'-'+hashlib.sha256(source.read_bytes()).hexdigest()
    done=batch(path,model,label,['followup.py','ai_cases.py','protocol.py','heldout.py','live_suite.py','strict.py','fresh.json' if fresh else 'holdout.json'])
    tested={r['index'] for r in done}
    assert tested<=ids
    outputs=[]
    def invoke(data):
        raw=inference.infer(data)
        outputs.append(raw)
        return raw
    runner={'auto':Queue,'legacy':Historical,'raw':ModelOnly}[series]
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp,runner(tmp,invoke,clock=None if history else '2028-02-28 08:00') as q:
        for i in sorted(ids-tested):
            who,text,*rest=prompts[i-1]
            outputs.clear()
            start=time.monotonic()
            j=q.submit(dict(key=str(i),target=who,project='followup',text=text,model=model))
            while j['status'] in ('queued','running','review') and time.monotonic()-start<420:
                time.sleep(.08)
                j=q.get('followup',j['id'])
            ai=[s for s in j['history'] if s['source']=='本机 AI']
            real=bool(ai) and all(s.get('metrics',{}).get('tokens',0)>0 and s['metrics']['model'] in ([BIG,SMALL] if mode=='auto' else [model]) for s in ai)
            if j['status'] in ('queued','running','review'):
                q.action(dict(id=j['id'],rev=j['rev'],project=j['project'],action='cancel'))
                result='timeout'
            elif history:
                texts=[s.get('out','').split('\n依据：')[0].split('\n缺口：')[0] for s in ai]
                ok=real and j['status']=='done' and len(texts)==(4 if who==-1 else 1) and score(rest[0],texts)
                result='pass' if ok else 'content-or-validation'
            else:result=grade(j,mode=='auto',*rest,who)
            row=dict(index=i,prior=prior,prompt=text,series=series,mode=mode,real=real,job=j,raw=list(outputs),
                     duration=round(time.monotonic()-start,3),result=result)
            with path.open('a',encoding='utf8') as f:print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
            done.append(row)
            print(mode,series,i,j['status'],result,row['duration'],flush=True)
    assert sorted(r['index'] for r in done)==sorted(ids)
    passed=[r['index'] for r in done if r['result']=='pass']
    print('Only prior failures:',len(passed),'of',len(ids),'new successes',passed,'remaining',sorted(ids-set(passed)),flush=True)
    return len(ids)==len(passed)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['auto','2b','4b'])
    parser.add_argument('series',choices=['auto','legacy','raw'])
    parser.add_argument('prior')
    parser.add_argument('tag')
    parser.add_argument('--roles',type=int,nargs='+',choices=range(-1,7))
    parser.add_argument('--fresh',action='store_true')
    args=parser.parse_args()
    if not all(re.fullmatch('[a-zA-Z0-9-]+',x) for x in [args.prior,args.tag]):parser.error('batch')
    with SERVICE:
        if not retry(**vars(args)):sys.exit(2)