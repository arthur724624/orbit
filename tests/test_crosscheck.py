from test_roles import Case,source
import json

class Crosscheck(Case):
    def setUp(self):
        super().setUp()
        # Failure injection. Confirm the separate tool step catches the wrong model value.
        self.q.generate=lambda d:json.dumps(dict(result='-999',evidence=[],gaps=[]))

    def test_calculation_dispatch(self):
        for model in ('','auto'):
            j=self.task(-1,'收入 RM3000，支出 RM990，计算储蓄率',model=model)
            self.assertEqual(j['steps'][-1]['source'],'工具')
            self.assertIn('67.00%',j['steps'][-1]['out'])

    def test_roster(self):
        requests=[]
        def fake(d):
            requests.append(d)
            return json.dumps(dict(result='test-only',evidence=[],gaps=[]))
        self.q.generate=fake
        j=self.task(0,'给 Excel 和幻灯片分工',model='auto')
        self.assertTrue(all(who in requests[0]['system'] for who in ('Echo','Nexus','Vision','Nova')))
        self.assertTrue(any(f['kind']=='plan' for f in j['files']))

    def test_draft_recompute(self):
        sent=[]
        def inspect(d):
            sent.append(d)
            return json.dumps(dict(findings=[dict(location='L1',claim='total',status='待改',evidence='test',suggestion='review')]))
        self.q.generate=inspect
        j=self.task(6,'审查',source('budget.csv',b'month,income_rm,expenses_rm\n2027-01,506,211\n2027-02,315,65'),source('comment.md',b'Total RM640',True),model='auto')
        self.assertIn('545.00',sent[0]['prompt'])
        self.assertEqual([s['source'] for s in j['steps']],['工具','本机 AI','工具'])
        self.assertIn('545.00',j['steps'][-1]['out'])
        self.assertEqual(j['status'],'partial')

    def test_review_draft_marked(self):
        sent=[]
        def fake(d):
            sent.append(d)
            return json.dumps(dict(result='[JSON output required per system instructions]',evidence=[],gaps=[]))
        self.q.generate=fake
        j=self.task(6,'请审查',source('base.txt',b'Blue'),source('note.txt',b'Red',True),model='auto')
        self.assertIn('待审草稿',sent[0]['prompt'])
        self.assertIn('原始资料',sent[0]['prompt'])
        self.assertEqual(j['status'],'failed')

    def test_advice_not_attested(self):
        from test_flow import TASK
        j=self.task(-1,TASK,source('budget.csv'),source('brief.md'),model='auto')
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertNotIn('-999',j['steps'][-1]['out'])
        self.assertIn('未核实',j['steps'][-1]['out'])
        self.assertTrue(any('-999' in s['out'] for s in j['history']))

    def test_luna_anchor(self):
        sent=[]
        def fake(d):
            sent.append(d)
            return json.dumps(dict(result='test-only',evidence=[],gaps=[]))
        self.q.generate=fake
        self.task(3,'明天七点半提醒我出发',model='auto')
        self.assertIn('2026-12-31',sent[0]['system'])
        self.assertIn('Asia/Kuala_Lumpur',sent[0]['system'])
        self.assertIn('2027-01-01',sent[0]['system'])
        self.assertIn('2027-01-02',sent[0]['system'])

    def test_statistic(self):
        for prompt,mark in [('求 -9、3、6、15 的中位数','4.50'),('求 9、1、-4 的算术平均数','2.00'),
              ('统计算术极差 -7、18、62、-1','69.00'),('达成率由 91% 降到 60%，相差多少个百分点','-31.00'),
              ('员工从 50 增至 80，增长率','60.00%'),('增长率从 0 到 12','未定义')]:
            j=self.task(4,prompt,model='auto')
            self.assertEqual(j['status'],'done',j.get('error'))
            self.assertEqual(j['steps'][0]['out'],'-999')
            self.assertEqual(j['steps'][-1]['source'],'工具')
            self.assertIn(mark,j['steps'][-1]['out'])
            self.assertIn(mark,self.task(4,prompt)['steps'][0]['out'])

    def test_calendar_clock(self):
        j=self.task(3,'今天为 2028-02-28 18:00。预览明天下午四点一刻合唱，持续两小时。给出开始和结束，禁止写入。',model='auto')
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertIn('2028-02-29 16:15',j['steps'][-1]['out'])
        self.assertIn('2028-02-29 18:15',j['steps'][-1]['out'])
        self.assertEqual(self.q.events('A'),[])
        self.assertNotIn('event',j)

    def test_single_week_team(self):
        j=self.task(-1,'做个课表应用按周次筛选',source('weekly.csv'),model='auto')
        self.assertEqual(j['status'],'done')
        self.assertTrue(any(f['kind']=='weekly' for f in j['files']))

    def test_duplicate_model(self):
        j=self.task(0,'阅读两份资料制定方案',source('brief.md'),source('brief.md'),model='auto')
        self.assertEqual(j['status'],'waiting')
        self.assertNotIn('-999',j['steps'][0]['out'])