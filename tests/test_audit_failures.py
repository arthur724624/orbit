import unittest
from audit_failures import equivalent,converted_period
class AdditionalChecks(unittest.TestCase):
    def test_guard(self):
        ref='x/y if y else None'
        self.assertTrue(equivalent('None if y==0 else x/y',ref))
        self.assertTrue(equivalent('x/y if y!=0 else None',ref))
        for bad in ('x/y if not y else None','None if y==1 else x/y','None if y==0 else x/z','x/y if y else 0','x/y if x else None','x/y','not valid'):
            self.assertFalse(equivalent(bad,ref))
    def test_unit(self):
        d=dict(calculation=dict(operation='年计',samples=[dict(value='7.5')],unit='RM'),out='RM7.50/月 × 12 = RM90.00/年')
        self.assertTrue(converted_period(d,90))
        for text in ('RM7.50/月 × 12 = RM90.00/月','RM7.50/月 × 12 = RM90.50/年','RM7.50/月 × 12 = USD90.00/年','RM7.50/月 × 12 = RM-90.00/年'):
            self.assertFalse(converted_period(dict(d,out=text),90))