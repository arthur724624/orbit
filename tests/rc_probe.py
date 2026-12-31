"""Isolated regression probe of the actual dispatch, UI and download path."""
import json, tempfile, sys, time
from pathlib import Path
from contextlib import nullcontext
import browser
from runtime import Queue,public
import workers, inference
from local_ai import SERVICE,SMALL
from accept_ui import fetch
from test_runtime import wait
ROOT=browser.ROOT
CASES=['计算这3个数的平均值：10、20、30','2026年三次测验成绩为70、80、90，计算平均值',
       '生成一份关于人工智能的5页PPT','生成 Python 源码 ZIP，实现 square_area，并附一个断言',
       '收入3200，支出1780，算结余并复核','收入 RM3200，支出 RM1780，帮我算储蓄率并叫 Echo 检查']

def ui(p,assign,tmp,E):
    print('Chrome',p.context.browser.version,flush=True)
    for i,text in enumerate(CASES[:2]):
        assign(p,'Nexus',text)
        p.wait_for_function("()=>['已完成','失败','等待确认'].includes(document.querySelector('#body .pill')?.textContent)")
        msg=p.locator('#body').inner_text()
        (E/f'ui-{i}.txt').write_text(msg,encoding='utf8')
        print(msg[:150],flush=True)
        p.screenshot(path=E/f'ui-{i}.png')
        p.locator('#close').click()

if __name__=='__main__':
    out=ROOT/'docs/evidence/rc4'/('probe'+str(time.time_ns()))
    out.mkdir(parents=True)
    print(out.name,flush=True)
    for i,t in enumerate(CASES[:2]):
        print('function',workers.calculate(t),flush=True)
    browser.E=out
    browser.MODE='nexus'
    browser.nexus=lambda p:ui(p,browser.assign,None,out)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:browser.main(Path(tmp))
    with (SERVICE if '--ai' in sys.argv else nullcontext()),tempfile.TemporaryDirectory(dir=ROOT) as tmp,Queue(tmp,inference.infer) as q:
        for i,t in enumerate(CASES):
            for model in (['',SMALL] if '--ai' in sys.argv and i>=2 else ['']):
                st=time.monotonic()
                j=q.submit(dict(project=out.name,key=str(i)+model,target=4 if i<2 else -1,text=t,model=model))
                while j['status'] in ('queued','running','review'):
                    if time.monotonic()-st>300:raise TimeoutError(t)
                    time.sleep(.1)
                    j=q.get(out.name,j['id'])
                prefix=str(i)+('ai' if model else 'tools')
                (out/(prefix+'.json')).write_text(json.dumps(public(j),ensure_ascii=False,indent=2),encoding='utf8')
                for f in j['files']:
                    name,raw=q.download(out.name,j['id'],f['id'])
                    (out/name).write_bytes(raw)
                print(prefix,j['status'],[s['stage'] for s in j['steps']],[f['kind'] for f in j['files']],j.get('error',''),j['steps'][-1].get('out','')[:90],flush=True)