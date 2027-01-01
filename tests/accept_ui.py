"""Browser acceptance. Operate visible controls and check the resulting downloads."""
from pathlib import Path
from playwright.sync_api import expect
from io import BytesIO
from zipfile import ZipFile
from openpyxl import load_workbook
from pptx import Presentation
from docx import Document
from icalendar import Calendar
from test_flow import TASK
import json,time
from html import escape

def attach(p,files,draft=False):
    p.locator('#attach').click()
    p.locator('#files').set_input_files(['acceptance/'+v for v in files])
    expect(p.locator('[data-draft]')).to_have_count(len(files))
    if draft:p.locator('[data-draft]').last.check()
    p.locator('[data-op=ready]').click()

def status(p,value):
    expect(p.locator('#body .pill').first).to_have_text(value,timeout=20000)

def fetch(p,folder):
    files={}
    for btn in p.locator('[data-op=download]').all():
        with p.expect_download() as info:btn.click()
        d=info.value
        name=d.suggested_filename
        d.save_as(folder/name)
        files[name.split('-v')[0]]=(folder/name).read_bytes()
    return files

def read(files,version):
    wb=load_workbook(BytesIO(files['budget']),data_only=True).active
    assert [wb[f'D{i}'].value for i in range(2,6)]==([1320,1390,1210,3920] if version==3 else [1420,1390,1210,4020])
    assert [wb['B5'].value,wb['C5'].value]==[9800,5880 if version==3 else 5780]
    assert wb._charts and 'B5' in load_workbook(BytesIO(files['budget'])).active['E5'].value
    deck=Presentation(BytesIO(files['briefing']))
    assert len(deck.slides)==5 and all(s.has_notes_slide for s in deck.slides)
    doc=Document(BytesIO(files['speech']))
    words=sum(len(p.text.split()) for p in doc.paragraphs)
    target=625 if version==1 else 500
    assert target*.9<=words<=target*1.1,words
    assert '通过' in files['review'].decode() and 'L' in files['evidence'].decode()
    assert 'Orion' in files['plan'].decode()
    print('Team',version,'PASS',wb['D5'].value,wb['E5'].value,len(deck.slides),words,flush=True)

def team(p,assign,folder,E):
    attach(p,['budget.csv','brief.md'])
    assign(p,None,TASK)
    status(p,'已完成')
    p.screenshot(path=E/'team.png')
    files=fetch(p,folder)
    read(files,1)
    samples=E/'deliverables'
    samples.mkdir(exist_ok=True)
    for kind,ext in [('briefing','pptx'),('budget','xlsx'),('speech','docx'),('review','md'),('evidence','md'),('plan','md')]:
        (samples/(kind+'.'+ext)).write_bytes(files[kind])
    for version,change in enumerate(['改成 4 分钟，只改讲稿，其他文件和数字不变','把一月支出改为 RM1880'],2):
        p.locator('#revision').fill(change)
        p.locator('[data-op=revise]').click()
        expect(p.locator('#body')).to_contain_text('工作记录 · v'+str(version),timeout=20000)
        status(p,'已完成')
        revised=fetch(p,folder)
        read(revised,version)
        if version==2:
            (samples/'speech-4min.docx').write_bytes(revised['speech'])
            (samples/'review-4min.md').write_bytes(revised['review'])
            assert files['briefing']==revised['briefing'] and files['budget']==revised['budget']
            assert files['speech']!=revised['speech']
    p.locator('#close').click()
    p.locator('[data-tab=jobs]').click()
    p.locator('.job').first.click()
    expect(p.locator('#body')).to_contain_text('工作记录 · v3')
    p.locator('#close').click()

def nova(browser,raw):
    # Only generated project code inside an offline browser sandbox, no filesystem access, no network.
    with ZipFile(BytesIO(raw)) as z:
        html=z.read('index.html').decode().replace('<link rel="stylesheet" href="style.css">','')
        script=z.read('filter.js').decode()
        assert '</script' not in script.lower()
        html=html.replace('<script src="filter.js"></script>','<script>'+script+'</script>')
    ctx=browser.new_context(offline=True,service_workers='block')
    ctx.route('**/*',lambda r:r.abort())
    page=ctx.new_page()
    page.set_default_timeout(3000)
    policy="""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">"""
    from urllib.parse import quote
    page.goto('data:text/html;charset=utf-8,'+quote(policy+html),wait_until='domcontentloaded')
    frame=page
    for week,count in [(1,2),(2,1),(3,1),(4,0),(1,2)]:
        frame.locator('input').fill(str(week))
        expect(frame.locator('li')).to_have_count(count)
        if not count:expect(frame.locator('ul')).to_have_text('No classes')
    ctx.close()
    print('sandboxed course switching PASS',flush=True)

def individuals(p,assign,folder,E):
    cases=[
        ('Orion','拆分 Excel 与 PPT 汇报',[],'Vision'),
        ('Nova','创建筛选周次的课表',['weekly.csv'],'重复'),
        ('Atlas','查找 savings rate 依据',['brief.md'],'[1] L'),
        ('Luna','明早九点提醒我彩排，持续半小时，先给我看',[],'2027-01-01 09:00'),
        ('Nexus','收入 RM3200，支出 RM1780，算出结余与储蓄率',[],'44.38%'),
        ('Vision','生成 5 页英文 PPT',['budget.csv'],'5 页'),
        ('Echo','审查草稿',['brief.md','budget.csv','review-draft.md'],'因果')]
    for role,text,files,mark in cases:
        print('checking',role,flush=True)
        if files:attach(p,files,role=='Echo')
        assign(p,role,text)
        status(p,{'Luna':'等待确认','Echo':'部分完成'}.get(role,'已完成'))
        expect(p.locator('#body')).to_contain_text(mark)
        if role=='Echo':
            for word in ['4020','年度','L5']:expect(p.locator('#body')).to_contain_text(word)
        if role=='Luna':
            expect(p.locator('[data-op=download]')).to_have_count(0)
            p.locator('[data-op=confirm]').click()
            status(p,'已完成')
            raw=fetch(p,folder)['event']
            (E/'local-event.ics').write_bytes(raw)
            ev=Calendar.from_ical(raw).walk('VEVENT')[0]
            assert str(ev.decoded('DTEND'))=='2027-01-01 09:30:00+08:00'
        if role=='Nova':
            raw=fetch(p,folder)['weekly']
            nova(p.context.browser,raw)
            (E/'weekly.zip').write_bytes(raw)
        p.screenshot(path=E/(role+'.png'))
        p.locator('#close').click()
        assign(p,role,'缺资料')
        status(p,'失败')
        expect(p.locator('.danger').first).not_to_be_empty()
        p.locator('#close').click()
        print(role,'tool and missing data PASS',flush=True)

def layout(p,E):
    p.wait_for_timeout(700)
    info=[]
    for w,h in [(1366,768),(1920,1080),(393,852),(375,667),(390,844)]:
        p.set_viewport_size(dict(width=w,height=h))
        p.wait_for_timeout(1000)
        tags=p.locator('.tag')
        expect(tags).to_have_count(7)
        p.screenshot(path=E/f'view-{w}.png')
        for btn in [*tags.all(),p.locator('#prompt'),p.locator('#send'),p.locator('#attach')]:
            assert btn.is_visible()
            assert btn.evaluate("""e=>{const b=e.getBoundingClientRect();return b.x>=0&&b.y>=0&&b.right<=innerWidth&&b.bottom<=innerHeight&&e.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))}"""),(w,btn.inner_text())
        for i,btn in enumerate(tags.all()):
            btn.click()
            expect(p.locator('[data-assign]')).to_be_visible()
            if i==4:
                p.wait_for_timeout(900)
                p.screenshot(path=E/f'focus-{w}.png')
            p.locator('#close').click()
            p.wait_for_timeout(400)
        print('layout',w,h,'PASS',flush=True)
        info.append([w,h,7])
    p.locator('#prompt').fill('Orbit draft test')
    p.reload()
    expect(p.locator('#prompt')).to_have_value('Orbit draft test')
    return info
