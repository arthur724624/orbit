"""Run new role and collaboration tasks via the production queue. Never imports fake providers."""
import sys, time, tempfile, argparse, json, threading, statistics as stats
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ai_cases import cases, score
from local_ai import SMALL,BIG,SERVICE,resources
from runtime import Queue
from workers import NAMES
import inference,flow,contracts,workers
from protocol import batch

class Historical(Queue):
    def plan_job(self,j):
        if j['target']<0:
            return contracts.annotate(j,[workers.step(w,'模型撰写',range(i)) for i,w in enumerate([0,4,6,0])])
        return contracts.annotate(j,flow.legacy_schedule(j))

OUT=ROOT/'docs/evidence/live'
def run(args):
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/(args.run+'.jsonl')
    old=batch(path,args.model,'historical-four-real-generations',['live_suite.py','ai_cases.py'])
    completed={row['index'] for row in old}
    selection=set(map(int,args.only.split(','))) if args.only else set()
    model=SMALL if args.model=='2b' else BIG
    if any(row['model']!=model for row in old):raise ValueError('Use another run name for this model')
    originals=[]
    def invoke(data):
        raw=inference.infer(data)
        originals.append(raw)
        return raw
    with SERVICE, tempfile.TemporaryDirectory(dir=ROOT/'.check') as tmp, Historical(tmp,invoke) as q:
        info=inference.status()
        print(info,flush=True)
        if model not in info['models']:raise RuntimeError('Missing approved model')
        stop=threading.Event()
        def monitor():
            with (OUT/(args.run+'-samples.jsonl')).open('a',encoding='utf8') as fw:
                while not stop.is_set():
                    hw=resources()
                    print(json.dumps(dict(t=round(time.time(),3),**hw)),file=fw,flush=True)
                    stop.wait(1.2)
        t=threading.Thread(target=monitor,daemon=True)
        t.start()
        try:
            for i,(who,prompt,check) in enumerate(cases(),1):
                if i in completed or (selection and i not in selection):continue
                originals.clear()
                start=time.monotonic()
                j=q.submit(dict(key=str(i),project='live',target=who,model=model,text=prompt))
                while j['status'] in ('queued','review','running'):
                    if time.monotonic()-start>480:
                        j=q.action(dict(action='cancel',id=j['id'],rev=j['rev'],project='live'))
                        break
                    time.sleep(.05)
                    j=q.get('live',j['id'])
                steps=j['history']
                generated=[s for s in steps if s['source']=='本机 AI']
                outputs=[s.get('out','').split('\n依据：')[0].split('\n缺口：')[0] for s in generated]
                real=bool(generated) and all(s.get('metrics',{}).get('model')==model and s['metrics']['tokens']>0 for s in generated)
                if who<0:real=real and len(generated)==4
                good=real and j['status']=='done' and score(check,outputs)
                # Measure the verification tool independently, never credit it to the model.
                checked=None
                if steps and steps[-1]['source']=='工具':
                    out=steps[-1].get('out','')
                    if check[0]=='time':checked=bool(score(check,[out]))
                    elif check[0]=='number':
                        import re
                        found=re.search(r'=\s*(-?\d+(?:\.\d+)?)%?(?:\s*个百分点)?$',out.split('\n')[0]) if out else None
                        checked=bool(found and float(found[1])==check[1])
                row=dict(index=i,model=model,raw=list(originals),role=NAMES[who] if who>=0 else 'Team',prompt=prompt,
                         check=check,error=j.get('error',''),tool_passed=checked,real=real,passed=bool(good),status=j['status'],steps=steps,
                         duration=round(time.monotonic()-start,2))
                with path.open('a',encoding='utf8') as file:print(json.dumps(row,ensure_ascii=False),file=file,flush=True)
                old.append(row)
                print(i,row['role'],row['status'],row['passed'],row['duration'],j.get('error','')[:100],flush=True)
                if not real and len(old)>1 and not old[-2]['real']:raise RuntimeError('Check local inference')
        finally:
            stop.set()
            t.join(6)
    print('passed',sum(r['passed'] for r in old),'of',len(old))
    if not all(r['passed'] for r in old):sys.exit(2)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',choices=['2b','4b'])
    ap.add_argument('run',type=str)
    ap.add_argument('--only')
    args=ap.parse_args()
    if not args.run.replace('-','').isalnum():ap.error('Invalid run name')
    (ROOT/'.check').mkdir(exist_ok=True)
    run(args)
