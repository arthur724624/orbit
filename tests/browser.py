"""Exercise the public UI with a fresh profile and a private data directory."""
import sys, os, subprocess, time, tempfile, socket, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
E = ROOT/'docs'/'evidence'/'rc6'/str(time.time_ns()//1000000)
E.mkdir(parents=True, exist_ok=True)
MODE = sys.argv[1] if len(sys.argv)>1 else 'nexus'
TASK = '收入 RM3200，支出 RM1780，算出结余与储蓄率，并列出过程'

def assign(page, role, task):
    if role:
        page.locator('.tag').filter(has_text=role).click()
        page.get_by_role('button',name='分派给 '+role).click()
    else:
        page.locator('#pick').click()
        page.locator('[data-who="-1"]').click()
    page.locator('#prompt').fill(task)
    page.locator('#send').click()

def nexus(p):
    if MODE=='baseline':
        p.locator('#config').click()
        p.locator('[data-act=demo]').click()
        p.locator('#close').click()
    assign(p,'Nexus',TASK)
    if MODE=='baseline':
        expect(p.locator('#now')).to_contain_text('已完成')
        p.locator('#now').click()
        expect(p.locator('#body')).to_contain_text('数据检查表')
        expect(p.locator('#body')).not_to_contain_text('1420.00')
        print(p.locator('#body').inner_text())
        p.screenshot(path=E/'demo.png')
        return
    for i,(amount,rate) in enumerate([('1420.00','44.38%'),('1320.00','41.25%')]):
        if i:
            p.locator('#close').click()
            assign(p,'Nexus',TASK.replace('1780','1880'))
        expect(p.locator('#body')).to_contain_text(amount)
        expect(p.locator('#body')).to_contain_text(rate)
        expect(p.locator('#body')).to_contain_text('工具')
        p.screenshot(path=E/f'nexus-{i}.png')
        p.reload()
        p.locator('[data-tab=jobs]').click()
        p.locator('.job').first.click()
        expect(p.locator('#body')).to_contain_text(amount)
        print('Nexus',amount, rate, 'refresh PASS')

def main(tmp):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=str(sock.getsockname()[1])
    url='http://127.0.0.1:'+port+'/'
    args=[sys._base_executable,'-B',str(ROOT/'office.py'),'--port',port,'--no-browser']
    if MODE not in ('ai','liveflow','live-tail','rcfiles','utar','grounded','office6','perf6','evidence6','reconcile6'):args.append('--no-ai')
    print('Evidence:',E,flush=True)
    args+=['--data-dir',str(tmp),'--test-clock','2026-12-31T20:00']
    server=subprocess.Popen(args,cwd=ROOT,env={**os.environ,'PYTHONPATH':os.pathsep.join(sys.path)})
    try:
        for _ in range(350):
            try:
                with urllib.request.urlopen(url,timeout=1): break
            except OSError:
                if server.poll() is not None: raise
                time.sleep(.1)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel=os.getenv('ORBIT_BROWSER','chrome'),headless=True,chromium_sandbox=True,timeout=18000)
            context=browser.new_context(viewport={'width':1366,'height':768})
            page=context.new_page()
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.set_default_timeout(8000)
            page.goto(url)
            try:
                if MODE in ('rcfiles','utar','numbers','grounded','office6','clarify5','policy6','perf6','evidence6','reconcile6'):
                    import rc_ui
                    getattr(rc_ui,MODE)(page,assign,tmp,E)
                elif MODE=='ai':
                    from ai_browser import ai
                    ai(page,assign,tmp,E)
                elif MODE in ('liveflow','live-tail'):
                    from ai_browser import liveflow
                    liveflow(page,assign,tmp,E,tail=MODE=='live-tail')
                elif MODE=='legacy':
                    import migration_ui
                    migration_ui.run(page)
                elif MODE in ('profile','reconnect'):
                    import profile_ui
                    getattr(profile_ui,MODE)(page,assign,tmp,E)
                elif MODE=='layout':
                    from accept_ui import layout
                    layout(page,E)
                elif MODE in ('full','roles'):
                    from accept_ui import team,individuals
                    if MODE=='full':team(page,assign,tmp,E)
                    individuals(page,assign,tmp,E)
                else:nexus(page)
                assert not errors,errors
            except Exception:
                print(errors)
                try:page.screenshot(path=E/f'failure-{MODE}-{int(time.time())}.png',timeout=2000)
                except Exception:pass
                raise
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(10)

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=ROOT) as d:
        main(Path(d))
