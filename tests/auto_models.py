"""Use the real production pipeline to test sequential automatic model selection and residency."""
import json, time, tempfile, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from local_ai import SERVICE, SMALL, BIG, resources
from runtime import Queue
from inference import infer

if __name__=='__main__':
    dest=ROOT/'docs/evidence/rc6'/str(time.time_ns()//1000000)
    dest.mkdir(parents=True,exist_ok=True)
    print('Evidence',dest,flush=True)
    with SERVICE,tempfile.TemporaryDirectory(dir=ROOT) as tmp, Queue(tmp,infer) as q:
        jobs=[]
        for i,(role,req) in enumerate([
            (4,'收入 RM920，支出 RM510，求结余，答复不超过两行。'),
            (1,'编写 Python 表达式，使用内置函数取得列表 nums 中最大的元素。只给表达式。'),
            (4,'求 7、15、38 的平均数。仅答数值。')]):
            jobs.append(q.submit(dict(project='isolation',key=str(i),target=role,text=req,model='auto')))
        models=[]
        for i,j in enumerate(jobs):
            while j['status'] in ('queued','running','review'):
                time.sleep(.1)
                j=q.get('isolation',j['id'])
            (dest/f'auto-{i}.json').write_text(json.dumps(dict(job=j,hardware=resources()),ensure_ascii=False,indent=2),encoding='utf8')
            assert j['status']=='done',j['error']
            step=j['steps'][0]
            m=step['metrics']
            models.append(m['model'])
            print(i,step['queuedMs'],m,step['out'][:120],flush=True)
            assert [x['model'] for x in m['loaded']]==[m['model']]
            assert ('410.00','max(nums)','20.00')[i] in j['steps'][-1]['out']
        print('Auto-routing',models,flush=True)
        # Cancel a real in-flight request. A subsequent job drains the same queue.
        req=dict(project='isolation',target=1,model=BIG)
        before=time.monotonic()
        cancelled=q.submit(dict(req,key='interrupted',text='用简短文字说明 Python 变量与常量的差异，不写代码。'))
        while cancelled['status']=='queued' and time.monotonic()-before<15:
            time.sleep(.01)
            cancelled=q.get('isolation',cancelled['id'])
        assert cancelled['status']=='running'
        time.sleep(.10)
        cancelled=q.action(dict(project='isolation',action='cancel',rev=cancelled['rev'],id=cancelled['id']))
        nextjob=q.submit(dict(req,key='after',text='只写 Python 表达式，求列表 a 中最小值。'))
        while nextjob['status'] in ('queued','running','review') and time.monotonic()-before<400:
            time.sleep(.1)
            nextjob=q.get('isolation',nextjob['id'])
        cancelled=q.get('isolation',cancelled['id'])
        (dest/'cancellation.json').write_text(json.dumps([cancelled,nextjob],ensure_ascii=False,indent=2),encoding='utf8')
        assert cancelled['status']=='cancelled' and not cancelled['files'] and not cancelled['history']
        assert nextjob['status']=='done' and nextjob['steps'][0]['metrics']['model']==BIG
        print('Cancellation, subsequent work',nextjob['steps'][0]['out'],flush=True)
        # Stop only the private process owned by this context. Exercise recovery without a fake provider.
        from office import reconnect
        SERVICE.close()
        def wait(j):
            while j['status'] in ('queued','running','review'):
                time.sleep(.1)
                j=q.get('isolation',j['id'])
            return j
        req=dict(project='isolation',key='offline',target=4,text='收入 600 支出 250',model=SMALL)
        failed=wait(q.submit(req))
        assert failed['status']=='partial' and not failed['steps'][0].get('out')
        assert failed['steps'][0]['error'] and failed['steps'][-1]['source']=='工具' and '350.00' in failed['steps'][-1]['out']
        tools=wait(q.submit(dict(req,key='tools',model='')))
        assert tools['status']=='done' and '350.00' in tools['steps'][0]['out']
        assert reconnect()['connected']
        retried=wait(q.action(dict(project='isolation',id=failed['id'],rev=failed['rev'],action='resume')))
        (dest/'recovery.json').write_text(json.dumps([failed,tools,retried],ensure_ascii=False,indent=2),encoding='utf8')
        assert retried['status']=='done' and retried['steps'][0]['metrics']['tokens']>0 and '350.00' in retried['steps'][-1]['out']
        print('Outage, tools, private reconnect and retry PASS',flush=True)
        assert models==[SMALL,BIG,BIG],('Verify available memory and fallback reasons',models)