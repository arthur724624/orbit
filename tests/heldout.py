"""Internal holdout. Run real generation in isolation, then the real product separately."""
import argparse,tempfile,time,json,sys,re
from pathlib import Path
from collections import Counter
from protocol import ROOT,batch
from strict import verdict,affirmative
sys.path.insert(0,str(ROOT))
from runtime import Queue
from workers import NAMES,step
from local_ai import SERVICE,SMALL,BIG,resources
import inference,contracts
OUT=ROOT/'docs/evidence/rc4'
DATA=json.loads((ROOT/'tests/holdout.json').read_text(encoding='utf8'))
assert len(DATA)==len({q for _,q,_,_ in DATA})==80 and all(sum(w==i for w,*_ in DATA)==10 for i in range(-1,7))

class ModelOnly(Queue):
    def plan_job(self,j):
        roster=[0,4,6,0] if j['target']==-1 else [j['target']]
        return contracts.annotate(j,[step(w,'模型撰写',range(i)) for i,w in enumerate(roster)])

def grade(j,product,kind,ref,who):
    steps=j['history']
    calls=[s for s in steps if s['source']=='本机 AI']
    if j['files'] or j.get('event'):return 'unexpected-file-or-event'
    if j['status'] in ('failed','cancelled','partial'):
        message=j.get('error','')
        if '结构无效' in message:return 'invalid-json'
        if '没有输出' in message:return 'empty'
        if '超' in message:return 'timeout-or-limit'
        return 'model-error' if steps and steps[-1]['source']=='本机 AI' else 'tool-error'
    tool=steps and steps[-1]['source']=='工具'
    if (not calls and not (product and tool)) or any(not s.get('metrics',{}).get('tokens') or
          s['metrics']['model'] not in ((SMALL,BIG) if product else (j['model'],)) for s in calls):return 'missing-model'
    texts=[s.get('out','').split('\n依据：')[0].split('\n缺口：')[0] for s in steps]
    if not texts or not texts[-1]:return 'empty'
    if product:
        if kind=='clarify':
            if j['status']!='waiting':return 'missing-clarification'
        elif j['status']!='done':return 'unexpected-wait'
        if kind=='team' and not ({0,4,6}<={s['who'] for s in steps} and {'独立复算','核算汇总'}<={s['stage'] for s in steps}):return 'wrong-route'
        if kind in ('time','number') and not tool:return 'wrong-route'
    elif kind=='team':
        if len(calls)!=4 or not all(re.search(r'Nexus|计算',texts[0]) and re.search(r'Echo|复核',texts[0]) and
             ref[0] in x.replace(' ','') and ref[1] in x.replace(' ','') for x in texts[1:3]) or not affirmative(texts[2]):return 'team-incomplete'
    return 'pass' if verdict(kind,ref,texts[-1],tool) else 'content'

def run(mode,tag,*,fresh=False):
    datafile='fresh.json' if fresh else 'holdout.json'
    tasks=json.loads((ROOT/'tests'/datafile).read_text(encoding='utf8')) if fresh else DATA
    assert len(tasks)==len({x[1] for x in tasks})==80 and all(sum(w==i for w,*_ in tasks)==10 for i in range(-1,7))
    model={'2b':SMALL,'4b':BIG,'auto':'auto'}[mode]
    product=mode=='auto'
    dest=ROOT/'docs/evidence/rc6' if fresh else OUT
    dest.mkdir(exist_ok=True,parents=True)
    path=dest/(tag+'-'+mode+'.jsonl')
    rows=batch(path,model,('internal-v2-seed73-480s-'+mode if fresh else 'holdout-v1-'+mode),[datafile,'heldout.py','strict.py'])
    done={r['index'] for r in rows}
    originals=[]
    def infer(data):
        answer=inference.infer(data)
        originals.append(answer)
        return answer
    with SERVICE,tempfile.TemporaryDirectory(dir=ROOT) as tmp,(Queue if product else ModelOnly)(tmp,infer,clock='2028-02-28 08:00') as q:
        assert {SMALL,BIG}<=set(inference.status()['models'])
        for i,(who,text,kind,ref) in enumerate(tasks,1):
            if i in done:continue
            start=time.monotonic()
            originals.clear()
            j=q.submit(dict(project='private',target=who,key=str(i),text=text,model=model))
            while j['status'] in ('queued','running','review') and time.monotonic()-start<480:
                time.sleep(.08)
                j=q.get('private',j['id'])
            if j['status'] in ('queued','running','review'):
                j=q.action(dict(project='private',action='cancel',rev=j['rev'],id=j['id']))
                outcome='timeout'
            else:outcome=grade(j,product,kind,ref,who)
            row=dict(index=i,prompt=text,acceptance=j.get('acceptance'),event=bool(j.get('event')),role=NAMES[who] if who>=0 else 'Team',kind=kind,protocol=mode,
                     status=j['status'],result=outcome,error=j.get('error',''),duration=round(time.monotonic()-start,3),
                     raw=list(originals),steps=j['history'],files=j['files'],hardware=resources() if i%5==1 else None)
            print(mode,i,row['role'],j['status'],outcome,row['duration'],flush=True)
            with path.open('a',encoding='utf8') as f:print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
            rows.append(row)
    assert sorted(r['index'] for r in rows)==list(range(1,81))
    print('Results',Counter(r['result'] for r in rows),flush=True)
    if not all(r['result']=='pass' for r in rows):sys.exit(2)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['2b','4b','auto'])
    p.add_argument('tag')
    p.add_argument('--fresh',action='store_true')
    args=p.parse_args()
    if not re.fullmatch('[a-zA-Z0-9-]+',args.tag):p.error('tag')
    run(args.mode,args.tag,fresh=args.fresh)