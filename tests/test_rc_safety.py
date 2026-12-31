"""Failure injection only. Does not contribute to live-model counts."""
import io,json,zipfile,threading
from pathlib import Path
from unittest.mock import patch
from test_runtime import wait
from test_roles import source,Case
from artifacts import workbook,check_book
from sources import ledger
from inference import ModelError

class Safety(Case):
    def act(self,j,a,**opts):
        return self.q.action(dict(id=j['id'],project=j['project'],rev=j['rev'],action=a,**opts))
    def test_chart(self):
        single='month,income_rm,expenses_rm\n2028-03,25,10'
        for text in [single,single+'\n2028-04,12,1']:
            data=ledger([dict(name='x.csv',text=text)])
            blob=workbook(data)
            bad=io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(blob)) as old,zipfile.ZipFile(bad,'w') as z:
                for name in old.namelist():
                    value=old.read(name)
                    if name.endswith('chart1.xml'):value=value.replace(b'Budget!$D$',b'Budget!$B$')
                    z.writestr(name,value)
            with self.assertRaises(ValueError):check_book(bad.getvalue(),data)
    def test_space(self):
        j=self.task(4,'收入 555 支出 112')
        orig=Path.open
        def fail(p,*args,**kwargs):
            if p.suffix=='.md' and args and args[0]=='xb':raise OSError('No space left')
            return orig(p,*args,**kwargs)
        with patch.object(Path,'open',fail):
            with self.assertRaises(OSError):self.q.store(j,j['steps'][0],[('a.txt',b'a'),('b.md',b'b')])
        self.assertFalse(j['files'] or list((self.q.root/j['id']).glob('*')))
    def test_offline(self):
        def fail(d):raise ModelError('test offline')
        self.q.generate=fail
        j=self.task(4,'求平均值：-32、60',model='auto')
        self.assertEqual(j['status'],'partial')
        self.assertTrue('14.00' in j['steps'][-1]['out'] and j['steps'][0]['error'])
        self.q.generate=lambda d:json.dumps(dict(result='15',evidence=['(-32+60)/2=14'],gaps=[]))
        j=wait(self.q,self.act(j,'resume'))
        self.assertEqual(j['status'],'done')
        self.assertTrue(j['acceptance']['conflict'])
        self.assertEqual(j['history'][0]['error'],'test offline')
        self.assertIn('14.00',j['steps'][-1]['out'])
    def test_draft_and_data(self):
        self.q.generate=lambda d:json.dumps(dict(result='142',evidence=[],gaps=[]))
        for value in ('142','RM4200','50%','已完成'):
            self.q.generate=lambda d:json.dumps(dict(result=value,evidence=[],gaps=[]))
            j=self.task(-1,'收入 RM3200，支出 RM1780，算结余并复核',model='auto')
            self.assertIn('RM1420.00',j['steps'][-1]['out'])
            self.assertEqual(j['history'][2]['out'],value)
            self.assertTrue(j['steps'][2].get('conflict'),value)
    def test_valid_intermediates(self):
        self.q.generate=lambda d:json.dumps(dict(result='结余 16-10=6，储蓄率 6/16 × 100% = 0.375 × 100% = 37.50%',evidence=[],gaps=[]))
        j=self.task(-1,'收入16 支出10，算结余并复核',model='auto')
        self.assertFalse(j['acceptance']['conflict'])
        self.assertTrue(j['acceptance']['reviewed'])
    def test_dates(self):
        self.q.clock='2028-02-28T18:00'
        for t,stamp in [('今晚 23:45 开始，持续 40 分钟','2028-02-29 00:25'),('tomorrow at 12 pm for 60 minutes','2028-02-29 13:00'),('tomorrow at 12 am for 10 minutes','2028-02-29 00:10')]:
            j=self.task(3,t+'，只预览')
            self.assertIn(stamp,j['steps'][-1]['out'])
        for i in range(2):
            j=self.task(3,'明早十点面试，持续 20 分钟')
            if i==0:self.act(j,'confirm')
            else:self.assertEqual(len(j['event']['conflicts']),1)
        self.assertEqual(len(self.q.events('A')),1)
    def test_ledger(self):
        import openpyxl
        for item in ('=15+2','',None,'bad'):
            w=openpyxl.Workbook()
            w.active.append(['month','income_rm','expenses_rm'])
            w.active.append(['2027-01',item,8])
            buf=io.BytesIO()
            w.save(buf)
            j=self.task(4,'预算',source('t.xlsx',buf.getvalue()))
            self.assertFalse(j['files'])
        for row in ('2027-01,10,9','Total,10,9','2027-04,,9','2027-04,5,=1+2'):
            j=self.task(4,'预算',source('t.csv',('month,income_rm,expenses_rm\n2027-01,18,4\n'+row).encode()))
            self.assertFalse(j['files'])
        d=source('t.csv',b'month,income_rm,expenses_rm\n2027-01,8,2\n2028-01,9,3')
        j=self.task(4,'预算',d)
        with self.assertRaises(ValueError):self.act(j,'revise',text='把一月支出改为 RM1')
    def test_time_conflict(self):
        self.q.generate=lambda d:json.dumps(dict(start_local='2027-01-01 15:00',end_local='2027-01-01 15:30'))
        j=self.task(3,'明早九点彩排半小时，只预览。提供开始和结束。',model='auto')
        self.assertTrue(j['acceptance']['conflict'])
        self.assertFalse(j.get('event'))
        self.assertIn('09:30',j['steps'][-1]['out'])
    def test_placeholder_titles(self):
        self.q.generate=lambda d:json.dumps(dict(titles=['第1页标题','第2页标题','第3页标题']))
        j=self.task(5,'只列出3页 PPT 的标题，不要生成文件',model='auto')
        self.assertEqual(j['status'],'failed')
        self.assertFalse(j['files'])
    def test_unsupported_rate(self):
        j=self.task(6,'审查',source('budget.csv'),source('draft.txt','January savings rate 44.38 个百分点。'.encode(),True))
        self.assertTrue(any('百分点' in i['reason'] for i in j['issues']))
    def test_revision_missing(self):
        j=self.task(4,'求4个数的平均值：1、2、3')
        j=wait(self.q,self.act(j,'revise',text='补充第四个数是 10'))
        self.assertIn('4.00',j['steps'][-1]['out'])
    def test_unresolved_period(self):
        for t in ('明天六点，未确定上午或下午，先预览','明天八点，未定上下午，只预览'):
            self.assertEqual(self.task(3,t)['status'],'waiting')
        j=self.task(0,'仓库：出库须等复核，复核在计数之后')
        self.assertEqual(j['steps'][-1]['out'],'计数 → 复核 → 出库')
    def test_citation_value(self):
        self.q.generate=lambda d:json.dumps(dict(answer='45',source_number=1))
        j=self.task(2,'[1] 数据 45.5。[2] 数据 45。标出第二组的 IEEE 引用',model='auto')
        self.assertEqual(j['status'],'partial')
        self.assertTrue(j['acceptance']['conflict'])
    def test_long_numeric_title(self):
        from pptx import Presentation
        from artifacts import slides
        title='Key results of the annual funding review — RM42,560.00'
        blob=slides(dict(text='制作3页演示',sources=[]),generated=[(x,'Results','Read notes','text') for x in [title,'Terms','Discussion']])
        self.assertEqual(Presentation(io.BytesIO(blob)).slides[0].shapes[2].text,title)
    def test_bad_staff(self):
        from test_rc_flow import UTAR
        sent=[]
        def model(d):
            sent.append(d)
            return json.dumps(dict(result='Nova 添加额外任务',evidence=[],gaps=[]))
        self.q.generate=model
        j=self.task(-1,UTAR,source('budget.csv'),source('brief.md'),model='auto')
        self.assertTrue(j['steps'][1]['rejectedPlan'])
        self.assertTrue(j['acceptance']['conflict'])
        self.assertNotIn('Nova',sent[0]['system'])
        self.assertNotIn('Nova 添加额外任务',sent[-1]['prompt'])
        self.assertNotIn(1,[s['who'] for s in j['steps']])
    def test_no_email(self):
        j=self.task(-1,'只要分工表，列出 Excel、PPT 和讲稿的负责人，先别执行',source('budget.csv'))
        self.assertEqual([f['kind'] for f in j['files']],['plan'])