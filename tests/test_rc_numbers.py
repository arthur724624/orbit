import unittest,random,statistics
from decimal import Decimal as D,ROUND_HALF_UP
from workers import calculate
from test_roles import Case,source

NUMS=[
('计算这3个数的平均值：10、20、30','20.00',3),
('2026年三次测验成绩为70、80、90，计算平均值','80.00',3),
('第2题，求4个数 5、9、11、15 的中位数','10.00',4),
('2025年到2026年的季度数据为 -7、18、62、-1，求极差','69.00',4),
('求以下数列的平均值：2024、2025、2026','2025.00',3),
('求平均值：3、6、9','6.00',3),
('收入 RM3,200，支出 RM1,780，算结余和储蓄率','1420.00|44.38%',2),
('收入 RM3200，支出 RM1880','1320.00|41.25%',2),
('收入 RM0，支出 RM80','-80.00|未定义',2),
('收入 RM3200，支出 USD100','币种',0),
('从12%升至15%，相差多少个百分点','3.00 个百分点',2),
('从12%升至15%，增长率是多少','25.00%',2),
('计算4个数的平均值：10、20、30','缺 1',0),
('A组 10、20，B组 30、40，求 B 组平均值','35.00',2),
('A组 10、20，B组 30、40，算平均值','组',0),
('计算平均值：1,200、2,400、3,600','2400.00',3),
('2026 Q1，求以下百分比平均值：20%、40%、60%','40.00%',3),
('第5页写着 RM10,000/year，换算为每月，保留两位','RM833.33/月|÷ 12',1),
('求平均值：-2.5、0、2.5','0.00',3),
('原价100，现价0，求增长率','-100.00%',2)]
class Precision(Case):
    def test_numbers(self):
        for i,(text,result,n) in enumerate(NUMS,1):
            with self.subTest(case=i):
                j=self.task(-1,text)
                self.assertEqual(j['status'],'done' if n else 'waiting',j.get('error'))
                step=j['steps'][-1]
                for mark in result.split('|'):self.assertIn(mark,step['out'])
                if n:
                    self.assertEqual(len(step['calculation']['samples']),n)
                    self.assertEqual(step['out'],calculate(text))
                    for sample in step['calculation']['samples']:
                        a,b=sample['span']
                        self.assertEqual(text[a:b],sample['raw'])
    def test_seed(self):
        rng=random.Random(382091)
        for i in range(90):
            vals=[D(rng.randint(-999999,999999))/100 for _ in range(rng.randint(2,10))]
            answer=statistics.mean(vals).quantize(D('.01'),rounding=ROUND_HALF_UP)
            for prefix,suffix in [('第7章 2028年，',''),('','，来自第19页')]:
                rng.shuffle(vals)
                sep=rng.choice(['、','，','；',' '])
                text=prefix+'求这'+str(len(vals))+'个数的平均值：'+sep.join(format(v,',.2f') for v in vals)+suffix
                self.assertIn('= '+str(answer),calculate(text),text)
                self.assertIn('共 '+str(len(vals))+' 项',calculate(text))
    def test_missing(self):
        for text in ('求平均值：1、、3','求平均值：1，缺失，3','求平均值：10、20%','求平均值：RM10、USD20'):
            with self.assertRaises(ValueError,msg=text):calculate(text)