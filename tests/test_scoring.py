import unittest
from strict import verdict,exact_number,affirmative,same_expr,legacy_strict
from ai_cases import score
class Scoring(unittest.TestCase):
    def test_boundaries(self):
        for v in ('40.5','-40','40%','40.0，最终 41','140','不是40','40,000'):
            self.assertFalse(exact_number(v,'40'))
        self.assertFalse(exact_number('75','75%'))
        self.assertTrue(exact_number('75.00%','75%'))
        self.assertTrue(exact_number('−12.00 个百分点','-12个百分点'))
        self.assertFalse(verdict('cite','56 L [2]','56 L [2] 属于另一座城市'))
        self.assertTrue(verdict('cite','56 L [2]','56 L[2]'))
        self.assertTrue(same_expr('a/b if b != 0 else None','a/b if b else None'))
        self.assertFalse(same_expr('a/b if a != 0 else None','a/b if b else None'))
    def test_direction(self):
        self.assertTrue(affirmative('两次结果一致'))
        for s in ('不是一致','不正确','未通过','不相符','错了，正确的是'):
            self.assertFalse(affirmative(s))
        for out in ('40.5','-40','40 后来改成 41'):
            answers=['Nexus 计算，Echo 复核','20+20=40','40 一致',out]
            self.assertTrue(score(('team',40),answers))
            self.assertFalse(legacy_strict(('team',40),answers))
        self.assertFalse(verdict('audit',['40','50'],'50 -> 40'))