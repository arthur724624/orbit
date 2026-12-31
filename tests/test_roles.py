import unittest,tempfile,base64,uuid
from pathlib import Path
from runtime import Queue
from test_runtime import wait

def source(name,raw=None,draft=False):
    if raw is None: raw=(Path('acceptance')/name).read_bytes()
    return dict(name=name,data=base64.b64encode(raw).decode(),draft=draft)

class Case(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.q=Queue(self.dir.name,None,'2026-12-31T20:00')
        self.addCleanup(self.q.close)
    def task(self,who,text,*files,**extra):
        return wait(self.q,self.q.submit(dict(project='A',target=who,key=uuid.uuid4().hex,text=text,uploads=list(files),**extra)))

class Roles(Case):
    def test_budget(self):
        j=self.task(4,'统计',source('budget.csv'))
        for val in ['1420.00','1390.00','1210.00','44.38%','39.71%','39.03%','9800.00','5780.00','4020.00','41.02%']:
            self.assertIn(val,j['steps'][0]['out'])
        for raw in [b'',b'month,income_rm\n2026-01,0',b'month,income_rm,expenses_usd\na,1,2']:
            with self.assertRaises(ValueError):
                self.q.api('preview',dict(project='A',uploads=[source('b.csv',raw)])) if not raw else self.assert_data_error(raw)
    def assert_data_error(self,raw):
        from sources import ledger
        ledger([dict(name='b.csv',text=raw.decode())])
    def test_roles(self):
        for i,text,file,expected in [(0,'拆分汇报和 Excel 工作','brief.md','Vision'),(1,'按周筛选课表','weekly.csv','重复'),(2,'查找 savings rate','brief.md','[1]'),(5,'英文汇报 5 页','budget.csv','5')]:
            j=self.task(i,text,source(file))
            self.assertEqual(j['status'],'done',j)
            self.assertIn(expected,j['steps'][0]['out'])
        j=self.task(6,'审查',source('budget.csv'),source('brief.md'),source('review-draft.md',draft=True))
        self.assertNotEqual(j['status'],'done')
        for key in ('4020','年度','因果','L3','L4','L5'):
            self.assertIn(key,j['steps'][0]['out'])
    def test_calendar(self):
        for task in ['明早九点提醒我彩排，持续半小时，先给我看','tomorrow 9am rehearsal','esok 9 pagi latihan']:
            j=self.task(3,task)
            self.assertEqual(j['status'],'waiting',j)
            self.assertIn('2027-01-01 09:00',j['steps'][0]['out'])
        self.assertEqual(self.q.api('state',{'project':'A'})['events'],[])
        d=dict(project='A',id=j['id'],rev=j['rev'],action='confirm')
        self.q.action(d)
        self.q.action(d)
        self.assertEqual(len(self.q.api('state',{'project':'A'})['events']),1)
        self.assertIn('冲突',self.task(3,'明早九点提醒我彩排')['steps'][0]['out'])
    def test_scope(self):
        q=self.q
        d=dict(project='A',who=2,value='English')
        q.api('memory',d)
        self.assertTrue(q.preferences(d,2))
        self.assertFalse(q.preferences(d,1))
        self.assertFalse(q.preferences(dict(project='B'),2))
        q.api('memory',dict(d,value=''))
        self.assertFalse(q.preferences(d,2))
        with self.assertRaises(ValueError):q.api('preview',dict(project='A',uploads=[source('bad.docx',b'wrong')]))
        j=self.task(0,'分析',source('brief.md'),source('brief.md'))
        self.assertEqual(j['status'],'waiting')
