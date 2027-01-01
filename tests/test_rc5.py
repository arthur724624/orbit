"""Adversarial Queue and independent arithmetic regressions. No model in this suite."""
import unittest,copy,uuid
from unittest.mock import patch
from test_roles import Case
from test_runtime import wait
from runtime import Queue
import quantities as num, contracts

class Inputs(unittest.TestCase):
    def test_ambiguity(self):
        with self.assertRaises(num.Clarify):num.parse('平均值：500,105,190')
        for t,vals in [('3个数的平均值：500,105,190',['500','105','190']),
                       ('平均值：-1,200.50、2,322.00',['-1200.50','2322.00']),
                       ('2027年 3个数的平均值：120,240,360',['120','240','360'])]:
            items=num.parse(t)['samples']
            self.assertEqual([m['value'] for m in items],vals)
            for m in items:self.assertEqual(t[slice(*m['span'])],m['raw'])
    def test_budget(self):
        for text,result in [
            ('收入 RM3200，支出 RM1780，不含 RM200 交通费，扣除后结余','1220.00'),
            ('支出 RM800，收入 RM3000，已含 RM30 餐费，另付书费 RM30 未计入，另付车费 RM30 未计入','2140.00'),
            ('收入 RM200，支出 RM300，另付 RM50 买书，已收到退款 RM20 未计入','-130.00'),
            ('收入 RM0，支出 RM30，另有 RM80 未扣，这次不要扣交通费','-30.00'),
            ('Income RM950, expenses RM450, extra rent RM80 not included','420.00'),
            ('Pendapatan RM950, perbelanjaan RM450, sewa RM80 belum termasuk','420.00'),
            ('支出 RM500，收入 RM800，预算上限 RM600，储蓄目标 RM100','300.00')]:
            with self.subTest(text=text):self.assertIn('结余 RM'+result,num.calculate(text))
    def test_unsafe(self):
        for x in ('房租 RM30','交通费 RM30 是否已计入不确定','已含书费 RM50 未计入','额外 USD40 未计入','另加 5%','另付 RM20 下月计入','另付 RM20，退款 RM10 是否到账不确定'):
            with self.subTest(x=x),self.assertRaises(num.Clarify):
                num.parse('本月收入 RM100，支出 RM50，'+x)

class QueueChecks(Case):
    def more(self,j,text):
        d=dict(id=j['id'],rev=j['rev'],project=j['project'],action='revise',text=text)
        done=wait(self.q,self.q.action(d))
        self.assertEqual(done['rev'],self.q.action(d)['rev'])
        self.assertEqual(done['version'],j['version']+1)
        self.assertTrue(done['acceptance']['reviewed'],done.get('error'))
        self.assertEqual(done['original'],j['text'])
        self.assertEqual(done['clarifications'][-1]['answer'],text)
        self.assertFalse(done['files'] or done.get('event'))
        return done['history'][-1]['out']
    def test_continue(self):
        mean='计算平均值：100,200,300，请复核'
        fee='收入 RM3200，支出 RM1780，交通费 RM200 是否已计入支出不确定，结余多少，请复核'
        for t,a,b in [(mean,'是三个数','200.00'),(mean,'是一个数，逗号是千位符','100200300.00'),
               ('计算这4个数的平均值：10、20、30，请复核','补充 40','25.00'),
               (fee,'已包含','1420.00'),(fee,'未包含，请扣掉','1220.00'),
               ('收入 RM3200，支出 RM1780，另有 USD50 车费未计入，扣除后请复核','那笔金额其实是 RM50，未计入，请扣掉','1370.00')]:
            for target in (-1,4):
                with self.subTest(a=a,target=target):
                    job=self.task(target,t)
                    self.assertEqual(job['status'],'waiting')
                    self.assertFalse(job['acceptance']['reviewed'])
                    self.assertIn(b,self.more(job,a))
    def test_restart(self):
        payload=dict(key=uuid.uuid4().hex,text='平均值：124,100,310，复核',target=4)
        a,b=[wait(self.q,self.q.submit(dict(payload,project=p))) for p in ['A','B']]
        self.q.close()
        self.q=Queue(self.dir.name,None)
        self.addCleanup(self.q.close)
        self.assertEqual(self.q.submit(dict(payload,project='A'))['id'],a['id'])
        self.assertIn('178.00',self.more(a,'三个数'))
        self.assertEqual(self.q.get('B',b['id'])['status'],'waiting')
        self.assertEqual(self.q.action(dict(project='B',id=b['id'],rev=b['rev'],action='cancel'))['status'],'cancelled')
    def test_coherent_omission(self):
        real=num.parse
        def omit(t):
            return real(t.split('，另付')[0])
        with patch.object(num,'parse',omit):
            j=self.task(-1,'收入 RM900，支出 RM300，另付 RM30 书费未计入，请复核')
        self.assertFalse(j['acceptance']['reviewed'])
        self.assertTrue(j['acceptance']['conflict'])
        self.assertNotEqual(j['status'],'done')
    def test_faults(self):
        j=self.task(4,'收入 RM900，支出 RM300，另付书费 RM30 未计入，另付运费 RM30 未计入，请复核')
        self.assertTrue(j['acceptance']['reviewed'])
        for key in ['remove','swap','source','unit','relation','answer','sign','suffix','rate']:
            k=copy.deepcopy(j)
            step=k['steps'][1]
            d=step['calculation']
            items=d['samples']
            if key=='remove':items.pop()
            if key=='swap':items.reverse()
            if key=='source':items[-1]=copy.deepcopy(items[-2])
            if key=='unit':d['unit']='USD'
            if key=='relation':items[-1]['relation']='included'
            if key=='answer':step['out']=step['out'].replace('540.00','1540.00')
            if key=='sign':step['out']=step['out'].replace('540.00','-540.00')
            if key=='suffix':step['out']+='\n结余 RM40.00'
            if key=='rate':step['out']=step['out'].replace('60.00%','100.00%')
            with self.subTest(key=key),self.assertRaises(ValueError):contracts.independent(k)
        for mode in ('skip','version','display','snapshot'):
            k=copy.deepcopy(j)
            if mode=='skip':k['steps'][-2].pop('end')
            if mode=='version':k['version']+=1
            if mode=='display':k['steps'][-1]['out']+=' 结余 RM0'
            if mode=='snapshot':k['text']+='另付运费 RM30 未计入'
            contracts.assess(k)
            self.assertFalse(k['acceptance']['reviewed'],mode)
    def test_duplicate(self):
        j=self.task(4,'这4个数 100、100、200、400 的平均值，请复核')
        self.assertTrue(j['acceptance']['reviewed'])
        j['steps'][1]['calculation']['samples'].pop(1)
        with self.assertRaises(ValueError):contracts.independent(j)
