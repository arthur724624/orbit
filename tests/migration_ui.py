"""Exercise legacy storage, archives, user preferences and static mode."""
import json
from pathlib import Path
from playwright.sync_api import expect

def run(page):
    seed={'id':'legacy7','time':1,'text':'Old demo','status':'running','model':'','target':4,
          'steps':[{'who':4,'stage':'demo','out':'demo output'}]}
    key='orbit.standalone.v1.jobs'
    page.evaluate('(x)=>localStorage.setItem(x.key,JSON.stringify(x.data))',dict(key=key,data=[seed,seed]))
    page.reload()
    page.locator('#config').click()
    for _ in range(2):page.locator('[data-op=import]').click()
    page.locator('[data-tab=jobs]').click()
    expect(page.locator('.job')).to_have_count(1)
    page.locator('.job').click()
    expect(page.locator('#body')).to_contain_text('演示')
    expect(page.locator('[data-act=resume]')).to_have_count(0)
    page.locator('#config').click()
    with page.expect_download() as dl:page.locator('[data-op=export]').click()
    assert json.loads(dl.value.path().read_text(encoding='utf8'))==[seed,seed]
    page.locator('[data-op=undo]').click()
    assert json.loads(page.evaluate('k=>localStorage.getItem(k)',key))==[seed,seed]
    page.locator('#preference').fill('paragraphs')
    page.locator('[data-op=remember]').click()
    expect(page.locator('#preference')).to_have_value('paragraphs')
    page.locator('#project').fill('Project B')
    page.locator('[data-op=switch]').click()
    expect(page.locator('#panel')).to_be_hidden()
    page.locator('#config').click()
    expect(page.locator('#project')).to_have_value('Project B')
    expect(page.locator('#preference')).to_have_value('')
    page.locator('[data-tab=jobs]').click()
    expect(page.locator('.job')).to_have_count(0)
    page.goto(Path('web/index.html').resolve().as_uri())
    expect(page.locator('#modeText')).to_have_text('演示模式')
    page.locator('[data-tab=jobs]').click()
    page.locator('[data-act=sample]').click()
    expect(page.locator('#now')).to_contain_text('演示')
    print('legacy import, deduplication, export, rollback, preference isolation, static demo PASS')
