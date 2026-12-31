"""Live AI dispatch + 3D acceptance. Each question is sent via a visible control."""
import json,time,subprocess
from pathlib import Path
from playwright.sync_api import expect
from accept_ui import status,fetch,attach,read
from test_flow import TASK
from local_ai import resources
from pptx import Presentation
from io import BytesIO
from zipfile import ZipFile

def latest(p):
    return p.request.post(p.url+'api/state',headers={'X-Orbit':'1'},data={'project':'默认'}).json()['jobs'][0]

def liveflow(p,assign,tmp,E,tail=False):
    p.locator('#config').click()
    expect(p.locator('#ai-health')).to_contain_text('已连接',timeout=35000)
    p.locator('#models').select_option('auto')
    p.locator('#close').click()
    if tail:return individual(p,assign,E,tail=True)
    attach(p,['budget.csv','brief.md'])
    assign(p,None,TASK)
    p.wait_for_function("()=>['已完成','失败','部分完成'].includes(document.querySelector('#body .pill')?.textContent)",timeout=420000)
    job=latest(p)
    (E/'office-team.json').write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding='utf8')
    p.screenshot(path=E/'team.png')
    assert job['status']=='done',job.get('error')
    steps=[s for s in job['steps'] if s['source']=='本机 AI']
    assert {0,6}<={s['who'] for s in steps}
    assert all(s['metrics']['tokens'] and len(s['metrics']['loaded'])==1 for s in steps)
    print('Real steps',[(s['who'],s['provider'],s['metrics']['tokens']) for s in steps],flush=True)
    files=fetch(p,tmp)
    read(files,1)
    for name,body in files.items():
        (E/next(f['name'] for f in job['files'] if f['kind']==name)).write_bytes(body)
    individual(p,assign,E)

def individual(p,assign,E,tail=False):
    for role,text,files,expected,mark in [
            ('Atlas','查找 savings rate 依据',['brief.md'],'已完成','[1] L'),
            ('Luna','明早九点提醒我彩排，持续半小时，先给我看',[],'等待确认','2027-01-01 09:00'),
            ('Echo','审查草稿',['brief.md','budget.csv','review-draft.md'],'部分完成','因果'),
            ('Orion','安排制作 Excel 和 PPT 的团队分工，点名负责成员',[],'已完成','Vision')]:
        if tail and role in ('Atlas','Luna'):continue
        if p.locator('#close').is_visible():p.locator('#close').click()
        if files:attach(p,files,role=='Echo')
        assign(p,role,text)
        expect(p.locator('#body .pill').first).to_have_text(expected,timeout=160000)
        j=latest(p)
        (E/(role+'.json')).write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf8')
        assert any(s.get('metrics',{}).get('tokens') for s in j['steps'])
        assert any(mark in s.get('out','') for s in j['steps']),[s.get('out','')[:100] for s in j['steps']]
        if role=='Echo':
            draft=next(s['out'] for s in j['steps'] if s['source']=='本机 AI').replace(',','')
            assert '4200' in draft and '4020' in draft and any(k in draft for k in ('错误','待改','不符','应为','不正确','不一致')),draft[:350]
        if role=='Orion':assert 'Vision' in j['steps'][0]['out'] and 'Nexus' in j['steps'][0]['out']
        if role=='Luna':assert all(x in j['steps'][0]['out'] for x in ('2027-01-01 09:00','2027-01-01 09:30')),j['steps'][0]['out']
        print(role,expected,mark,flush=True)
        p.screenshot(path=E/(role+'.png'))

def ai(p,assign,tmp,E):
    out=E/'live'
    out.mkdir(exist_ok=True)
    p.locator('#config').click()
    expect(p.locator('#ai-health')).to_contain_text('已连接',timeout=30000)
    expect(p.locator('#ai-health')).to_contain_text('RTX 3050')
    expect(p.locator('#models option')).to_have_count(4)
    p.screenshot(path=out/'settings.png')
    p.locator('#models').select_option('auto')
    p.locator('#close').click()
    assign(p,'Nexus','收入 RM872，支出 RM254，说明结余。')
    p.locator('#close').click()
    def sample():
        return p.evaluate("""()=>[performance.now(),Number(document.querySelector('#view').dataset.frames||0),performance.memory?.usedJSHeapSize]""")
    first=sample()
    p.locator('.tag').filter(has_text='Nexus').click()
    p.wait_for_timeout(950)
    p.locator('#close').click()
    p.wait_for_timeout(950)
    p.locator('.tag').filter(has_text='Nova').click()
    p.wait_for_timeout(1100)
    p.locator('#close').click()
    second=sample()
    p.locator('[data-tab=jobs]').click()
    p.locator('.job').first.click()
    expect(p.locator('#body .pill').first).to_have_text('已完成',timeout=310000)
    expect(p.locator('#body')).to_contain_text('618')
    expect(p.locator('#body')).to_contain_text('qwen3.5:2b')
    p.locator('details[data-n="0"]').first.locator('summary').click()
    p.screenshot(path=out/'task.png')
    snap=p.request.post(p.url+'api/state',headers={'X-Orbit':'1'},data={'project':'默认'}).json()
    step=snap['jobs'][0]['steps'][0]
    assert step['source']=='本机 AI'
    perf=dict(fps=round(1000*(second[1]-first[1])/(second[0]-first[0]),1),duration_ms=round(second[0]-first[0]),
              renderer=p.locator('#view').get_attribute('data-renderer'),js_heap=second[2],metrics=step['metrics'],queuedMs=step['queuedMs'])
    print(perf,flush=True)
    (out/'camera.json').write_text(json.dumps(perf,ensure_ascii=False,indent=2),encoding='utf8')
    p.locator('#close').click()
    p.locator('#config').click()
    p.locator('#models').select_option(label='qwen3.5:2b-q4_K_M')
    p.locator('#close').click()
    p.evaluate("""()=>{window.samples=[];window.watch=setInterval(()=>window.samples.push([Date.now(),Number(document.querySelector('#view').dataset.frames)]),50)}""")
    assign(p,'Vision','为青少年生成 3 页 PPT，主题是雨水收集，讲用途、容器和节水。')
    p.locator('#close').click()
    samples=[]
    for role in ('Vision','Nova','Atlas','Echo','Orion','Luna','Nexus'):
        p.locator('.tag').filter(has_text=role).click()
        p.wait_for_timeout(460)
        samples.append(dict(time=round(time.time()*1000),**resources()))
        p.locator('#close').click()
        if latest(p)['status'] in ('done','failed'):break
    p.locator('[data-tab=jobs]').click()
    p.locator('.job').first.click()
    p.wait_for_function("()=>['已完成','失败'].includes(document.querySelector('#body .pill')?.textContent)",timeout=120000)
    assert p.locator('#body .pill').first.inner_text()=='已完成',p.locator('#body').inner_text()[:550]
    s=latest(p)['steps'][0]
    end=s['end']
    m=s['metrics']
    start=end-m['elapsed_ms']+m['first_ms']+50
    series=p.evaluate("()=>{clearInterval(window.watch);return window.samples}")
    window=[(t,f) for t,f in series if start<=t<end-100]
    assert len(window)>2
    elapsed=window[-1][0]-window[0][0]
    report=dict(fps=round((window[-1][1]-window[0][1])*1000/elapsed,1),duration_ms=elapsed,
                samples=samples,renderer=perf['renderer'],metrics=m,queuedMs=s['queuedMs'],frames=window)
    print('Warm FPS',report['fps'],elapsed,flush=True)
    (out/'warm.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    deck=fetch(p,tmp)['slides']
    slides=Presentation(BytesIO(deck)).slides
    assert len(slides)==3 and all(s.has_notes_slide for s in slides)
    assert '雨水' in ''.join(sh.text for s in slides for sh in s.shapes if sh.has_text_frame)
    (out/'slides.pptx').write_bytes(deck)
    p.locator('#close').click()
    assign(p,'Nova','生成 Python 源码 ZIP，创建接收正方形边长并计算面积的函数，含一个 assert 测试。')
    p.wait_for_function("()=>['已完成','失败'].includes(document.querySelector('#body .pill')?.textContent)",timeout=120000)
    assert p.locator('#body .pill').first.inner_text()=='已完成',p.locator('#body').inner_text()[:550]
    raw=fetch(p,tmp)['python']
    with ZipFile(BytesIO(raw)) as z:
        code=z.read('main.py').decode()
        assert 'def ' in code and 'assert ' in code
        print('Static review only:',code[:500],flush=True)
    (out/'python.zip').write_bytes(raw)
    print('AI UI, PPTX and Python ZIP PASS',flush=True)
