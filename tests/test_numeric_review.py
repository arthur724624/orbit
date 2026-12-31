from test_roles import Case
from test_runtime import wait
from workers import calculate
import json

class Reviews(Case):
    def test_interest(self):
        for text,mark in [('本金 RM1,600，年单利 3.25%，期限 3 年，算利息','RM156.00'),
                          ('按单利计算，本金 765，年利率 5%，存两年，算总利息','76.50'),
                          ('本金 980 元，年单利 7.5%，半年利息','36.75')]:
            j=self.task(-1,text)
            self.assertEqual(j['status'],'done',j.get('error'))
            self.assertIn(mark,j['steps'][-1]['out'])
            self.assertIn('单利',j['steps'][-1]['calculation']['operation'])
            self.assertNotIn('RM',j['steps'][-1]['out'] if 'RM' not in text else '')
        for t in ('本金 5000，单利，年利率 9%','本金 500，年单利 10%，一年或两年','本金 50，年单利 4%，按月复利算两年','本金 200，月单利 5%，两年'):
            self.assertEqual(self.task(4,t)['status'],'waiting')
    def test_refuse_mixed_formula(self):
        self.q.generate=lambda d:json.dumps(dict(result='34',evidence=['95 − 56 = 39'],gaps=[]))
        j=self.task(4,'求极差 95、56，只写最终数字',model='auto')
        self.assertTrue(j['steps'][0]['conflict'])
        self.assertIn('39.00',j['steps'][-1]['out'])
    def test_formula_versus_answer(self):
        self.q.generate=lambda d:json.dumps(dict(equation='98 - 74 = 24',answer='32'))
        j=self.task(4,'98、74 的极差，只写最终数字',model='auto')
        self.assertTrue(j['steps'][0]['conflict'])
        self.assertIn('24.00',j['steps'][-1]['out'])
        self.assertEqual(j['status'],'done')
    def test_source_position(self):
        self.q.generate=lambda d:json.dumps(dict(incorrect_draft_value='Q17',correct_value_from_original='Q4'))
        j=self.task(6,'复核：原文 Q47，草稿写 Q17。仅给错误值和修正值',model='auto')
        self.assertEqual(j['status'],'partial')
    def test_restricted_symbols(self):
        def invoke(d):return json.dumps(dict(expression="abs(delta)"))
        self.q.generate=invoke
        j=self.task(1,'写出 Python 表达式，返回 delta 的绝对值',model='auto')
        self.assertEqual(j['status'],'done')
        self.assertEqual(j['steps'][0]['out'],'abs(delta)')