from test_roles import Case,source
from test_runtime import wait
from unittest.mock import patch
import json,threading,time
from pathlib import Path
from runtime import Queue
from io import BytesIO

class Boundaries(Case):
    def test_live_integrity(self):
        j=self.task(2,'定位',source('brief.md'))
        (self.q.root/j['id']/j['files'][0]['name']).unlink()
        self.assertEqual(self.q.api('state',{'project':'A'})['jobs'][0]['status'],'partial')

    def test_match(self):
        j=self.task(2,'Is there evidence of a lunar eclipse?',source('brief.md'))
        self.assertIn('证据不足',j['steps'][0]['out'])

    def test_calendar_change(self):
        def confirm(t):
            j=self.task(3,t)
            return self.q.action(dict(action='confirm',project='A',id=j['id'],rev=j['rev']))
        event=confirm('明早九点提醒我彩排')['event']
        confirm('修改 '+event['uid']+' 到明天10:00')
        self.assertIn('T10:00',self.q.events('A')[0]['start'])
        confirm('取消 '+event['uid'])
        self.assertEqual(self.q.events('A'),[])

    def test_restart_lost(self):
        started=threading.Event()
        release=threading.Event()
        def slow(d):
            started.set();release.wait(5)
            return '{"result":"late","evidence":[],"gaps":[]}'
        self.q.generate=slow
        j=self.q.submit(dict(project='A',key='task',text='test',model='offline',target=2))
        self.assertTrue(started.wait(2))
        self.q.close()
        release.set()
        self.q.thread.join(2)
        self.q.db.close()
        with Queue(self.dir.name,None) as q2:
            self.assertEqual(q2.get('A',j['id'])['status'],'paused')

    def test_long_context(self):
        got=[]
        def simulate(d):
            got.append(d['prompt'])
            return '{"result":"unit test only","evidence":[],"gaps":[]}'
        self.q.generate=simulate
        j=self.task(1,'测试上下文',source('text.txt',b'x'*18000+b'last'),model='test')
        self.assertTrue(j['steps'][0]['unread'])
        self.assertIn('last',got[0])
        self.assertLess(len(got[0]),18000)

    def test_edge(self):
        j=self.task(6,'检查',source('brief.md'),source('draft.txt',b'unsupported [99]',True))
        self.assertIn('引文',j['steps'][0]['out'])
        j=self.task(5,'5页英文PPT',source('mix.txt',('\n'.join(['超长标题 mixed long words '*30]*5)).encode()))
        self.assertEqual(j['status'],'done')
        from pptx import Presentation
        ppt=Presentation(BytesIO(self.q.download('A',j['id'],j['files'][0]['id'])[1]))
        self.assertIn('…',ppt.slides[0].shapes[2].text)
        self.assertTrue('mixed' in ppt.slides[0].notes_slide.notes_text_frame.text)

    def test_atomic_missing(self):
        j=self.task(0,'规划汇报',source('budget.csv'),source('brief.md'))
        self.assertEqual(j['status'],'done')
        with self.assertRaises(ValueError):self.q.get('B',j['id'])
        j=self.task(4,'分析',source('budget.csv',b'month,income_rm,expenses_rm\n2026-01,0,100\n2026-02,"3,000",-20'))
        self.assertIn('未定义',j['steps'][0]['out'])
        self.assertIn('3020.00',j['steps'][0]['out'])

    def test_offline(self):
        import lookup
        with patch('lookup.HTTPSConnection.request',side_effect=OSError('offline')):
            with self.assertRaises(ValueError):lookup.article('Budget')

    def test_one_worker(self):
        with self.assertRaisesRegex(ValueError,'已被占用'):
            with Queue(self.dir.name,None):pass
