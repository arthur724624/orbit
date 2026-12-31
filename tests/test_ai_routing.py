from test_roles import Case,source
import json
from local_ai import BIG,SMALL

class Routing(Case):
    def setUp(self):
        super().setUp()
        self.q.generate=lambda d:json.dumps(dict(result='unit-test-only',evidence=[],gaps=[]))

    def test_calendar_preview(self):
        j=self.task(3,'明早九点提醒我收衣服',model='auto')
        self.assertEqual(j['status'],'waiting')
        self.assertEqual(self.q.events('A'),[])
        self.assertEqual([s['source'] for s in j['steps']],['本机 AI','工具'])
        self.assertIn('09:00',j['steps'][-1]['out'])
    def test_auto_money(self):
        j=self.task(4,'收入 RM5200 支出 RM2399',model='auto')
        self.assertEqual([s['source'] for s in j['steps']],['本机 AI','工具'])
        self.assertIn('2801.00',j['steps'][-1]['out'])
    def test_auto_xlsx(self):
        j=self.task(4,'分析并生成 Excel',source('budget.csv'),model='auto')
        self.assertEqual(j['files'][0]['kind'],'budget')
        self.assertIn('41.02%',j['steps'][-1]['out'])
    def test_classroom_team(self):
        from test_flow import TASK
        j=self.task(-1,TASK,source('budget.csv'),source('brief.md'),model='auto')
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertGreaterEqual(len(set(s['who'] for s in j['steps'] if s['source']=='本机 AI')),2)