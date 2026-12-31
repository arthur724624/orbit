"""Benchmarks a real tool and camera movement. No artificial delays in the worker."""
import json,subprocess,time,sqlite3
from playwright.sync_api import expect
from accept_ui import attach,status
from test_flow import TASK

def profile(p,assign,tmp,E):
    base=p.url
    results=[]
    for query in ('','?canvas'):
        p.goto(base+query)
        p.wait_for_timeout(700)
        surface=p.locator('#view')
        renderer=surface.get_attribute('data-renderer')
        adapter=surface.evaluate("""c=>{const gl=c.getContext('webgl2')||c.getContext('webgl');const ext=gl?.getExtension('WEBGL_debug_renderer_info');return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : 'unknown'}""") if renderer=='WebGL' else 'CPU'
        print(renderer,adapter,flush=True)
        if query:assert renderer=='Canvas'
        p.screenshot(path=E/f'{renderer}.png')
        begin=p.evaluate("()=>[performance.now(),Number(document.querySelector('#view').dataset.frames||0)]")
        p.wait_for_timeout(2000)
        final=p.evaluate("()=>[performance.now(),Number(document.querySelector('#view').dataset.frames||0)]")
        print('idle fps',renderer,round(1000*(final[1]-begin[1])/(final[0]-begin[0]),2),flush=True)
        attach(p,['budget.csv','brief.md'])
        p.locator('#prompt').fill(TASK)
        def sample():
            return p.evaluate("""()=>[performance.now(),Number(document.querySelector('#view').dataset.frames||0),performance.memory?.usedJSHeapSize]""")
        start=sample()
        p.locator('#send').click()
        p.locator('#close').click()
        p.locator('.tag').filter(has_text='Nexus').click()
        p.wait_for_timeout(1200)
        p.locator('#close').click()
        p.wait_for_timeout(1200)
        end=sample()
        try:
            gpu=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.used,memory.total,utilization.gpu','--format=csv,noheader'],timeout=5).decode().strip()
        except Exception:gpu='unknown'
        p.locator('[data-tab=jobs]').click()
        p.locator('.job').first.click()
        status(p,'已完成')
        db=sqlite3.connect(f'file:{tmp}/office.sqlite3?mode=ro',uri=True)
        j=json.loads(db.execute('select body from jobs order by rowid desc limit 1').fetchone()[0])
        db.close()
        row=dict(surface=renderer,adapter=adapter,sample_ms=int(end[0]-start[0]),fps=round(1000*(end[1]-start[1])/(end[0]-start[0]),1),
                 js_heap_mib=round(end[2]/1048576,1) if end[2] else None,gpu_snapshot=gpu,
                 queue_ms=j['steps'][0]['queuedMs'],task_ms=j['steps'][-1]['end']-j['time'],model_ms=None)
        results.append(row)
        print(row,flush=True)
    (E/'performance.json').write_text(json.dumps(results,indent=2),encoding='utf8')

def reconnect(p,assign,tmp,E):
    ctx=p.context
    other=ctx.new_page()
    other.goto(p.url)
    p.locator('#config').click()
    p.locator('[data-pref=hold]').check()
    p.locator('#close').click()
    assign(p,'Nexus','收入 RM200 支出 RM10')
    status(p,'等待继续')
    other.locator('[data-tab=jobs]').click()
    expect(other.locator('.job')).to_have_count(1)
    other.locator('.job').click()
    status(other,'等待继续')
    p.close()
    other.locator('[data-op=resume]').click()
    status(other,'已完成')
    expect(other.locator('#body')).to_contain_text('190.00')
    ctx.set_offline(True)
    expect(other.locator('#toast')).to_contain_text('断开')
    ctx.set_offline(False)
    other.reload()
    other.locator('[data-tab=jobs]').click()
    expect(other.locator('.job')).to_have_count(1)
    other.locator('.job').click()
    status(other,'已完成')
    print('two tabs, resume, disconnect & reconnect PASS')
