import unittest, tempfile, random, time
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from runtime import Queue
from workers import calculate

def wait(q,j):
    for _ in range(500):
        record=q.get(j['project'],j['id'])
        if record['status'] not in ('running','queued','review'): return record
        time.sleep(.02)
    raise AssertionError(record)

class Runtime(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.q=Queue(Path(self.tmp.name),lambda data:'')
        self.addCleanup(self.q.close)

    def test_money(self):
        for a,b in [(3200,1780),(3200,1880),(0,60)]+[(random.randint(1,99999),random.randint(-2000,4000)) for _ in range(10)]:
            value=calculate(f'收入 RM{a:,}，支出 RM{b:,}')
            self.assertIn(f'RM{a-b:.2f}',value)
            self.assertIn(str((D(a-b)*100/a).quantize(D('.01'),rounding=ROUND_HALF_UP))+'%' if a else '未定义',value)
        for bad in ['收入 RM100 支出 USD1','收入 20','']:
            with self.assertRaises(ValueError): calculate(bad)

    def test_persist(self):
        args=dict(project='A',key='test',target=4,text='收入 RM123 支出 RM2')
        job=wait(self.q,self.q.submit(args))
        self.assertEqual(job['status'],'done',job)
        self.assertIn('121.00',job['steps'][0]['out'])
        self.assertEqual(job['id'],self.q.submit(args)['id'])
        self.q.close()
        with Queue(Path(self.tmp.name),None) as q:
            self.assertEqual(q.get('A',job['id']),job)
            with self.assertRaises(ValueError):q.get('B',job['id'])

    def test_empty_model(self):
        j=wait(self.q,self.q.submit(dict(project='A',key='a',model='offline',text='hello',target=0)))
        self.assertEqual(j['status'],'failed')
