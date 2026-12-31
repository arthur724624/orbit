"""Recheck the first automatic batch's failures. The original 80 remain frozen."""
from heldout import DATA,OUT,Queue,ROOT,grade,batch,SERVICE,inference
import argparse,tempfile,json,time,sys,re

def run(name):
    first=[json.loads(l) for l in (OUT/'blind01-auto.jsonl').read_text(encoding='utf8').splitlines()]
    assert sorted(row['index'] for row in first)==list(range(1,81))
    ids={row['index'] for row in first if row['result']!='pass'}
    path=OUT/(name+'.jsonl')
    prior=batch(path,'auto','targeted-regression',['recheck.py','holdout.json','heldout.py','strict.py'])
    tested={row['index'] for row in prior}
    raw=[]
    def invoke(data):
        answer=inference.infer(data)
        raw.append(answer)
        return answer
    with SERVICE,tempfile.TemporaryDirectory(dir=ROOT) as tmp,Queue(tmp,invoke,clock='2028-02-28 08:00') as q:
        for i in sorted(ids-tested):
            who,text,kind,ref=DATA[i-1]
            raw.clear()
            start=time.monotonic()
            j=q.submit(dict(key=str(i),target=who,project='regression',text=text,model='auto'))
            while j['status'] in ('queued','running','review') and time.monotonic()-start<420:
                time.sleep(.1)
                j=q.get('regression',j['id'])
            result=grade(j,True,kind,ref,who)
            row=dict(index=i,result=result,job=j,raw=list(raw))
            print(i,j['status'],result,flush=True)
            with path.open('a',encoding='utf8') as f:print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
            prior.append(row)
    assert {row['index'] for row in prior}==ids
    passed=[r['index'] for r in prior if r['result']=='pass']
    print('Targeted recovery',passed,'remaining',sorted(ids-set(passed)))
    if len(ids)!=len(passed):sys.exit(2)

if __name__=='__main__':
    name=sys.argv[1]
    if not re.fullmatch('retry-[A-Za-z0-9-]+',name):raise ValueError('Use retry- with a unique batch name')
    run(name)