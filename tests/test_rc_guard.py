from test_roles import Case,source
from test_runtime import wait
from test_rc_flow import UTAR
from pathlib import Path
from unittest.mock import patch
import threading,io,json,hashlib
class Guard(Case):
    def action(self,j,a,**extra):
        return self.q.action(dict(project='A',id=j['id'],rev=j['rev'],action=a,**extra))
    def test_clock(self):
        for text in ('明早九点彩排半小时，只预览','Tomorrow at 9 am for 30 minutes, preview only','Esok pukul 9 pagi selama setengah jam，先不要写入'):
            j=self.task(-1,text)
            self.assertEqual(j['status'],'done')
            self.assertIn('2027-01-01 09:30',j['steps'][-1]['out'])
            self.assertFalse(j.get('event'))
        for text in ('明天8点开会','今天上午九点出发','2027-02-29 18:00 演出'):
            j=self.task(3,text)
            self.assertEqual(j['status'],'waiting')
            self.assertFalse(j.get('event'))
        self.assertFalse(self.q.events('A'))
    def test_preview_change(self):
        j=self.task(3,'明早九点排练，持续 45 分钟')
        revised=wait(self.q,self.action(j,'revise',text='改到十点，其他照旧'))
        self.assertIn('10:45',revised['event']['end'])
        self.assertIn('排练',revised['event']['title'])
        self.action(j,'confirm')
        self.assertEqual(self.q.events('A'),[])
        self.action(revised,'confirm')
        self.action(revised,'confirm')
        self.assertEqual(len(self.q.events('A')),1)
    def test_no_orphan(self):
        j=self.task(4,'收入 99 支出 22')
        with self.assertRaises(ValueError):self.q.store(j,j['steps'][0],[('one.md',b'1'),('two.md',b'')])
        self.assertFalse(j['files'])
        self.assertFalse(list((self.q.root/j['id']).glob('*')))
    def test_bad_history(self):
        j=self.task(4,'生成 Excel',source('budget.csv'))
        old=j['files'][0]
        j=wait(self.q,self.action(j,'revise',text='把一月支出改为 RM1666'))
        (self.q.root/j['id']/old['name']).write_bytes(b'damaged')
        with self.assertRaises(ValueError):self.q.download('A',j['id'],old['id'])
        self.assertEqual(self.q.get('A',j['id'])['status'],'done')
    def test_revoked_late(self):
        entered,gate=threading.Event(),threading.Event()
        def run(d):
            entered.set()
            gate.wait(3)
            return json.dumps(dict(result='delayed',evidence=[],gaps=[]))
        self.q.generate=run
        j=self.q.submit(dict(project='A',key='rx',text='查找 savings rate',uploads=[source('brief.md')],model='auto',target=2))
        self.assertTrue(entered.wait(2))
        self.action(self.q.get('A',j['id']),'revoke')
        gate.set()
        self.task(4,'收入 10 支出 3')
        record=self.q.get('A',j['id'])
        self.assertFalse(record['files'] or record['steps'] or record['history'] or record.get('contract'))
    def test_correct_review(self):
        j=self.task(6,'检查',source('budget.csv'),source('brief.md'),source('verified.txt',b'Quarter total balance RM4020.00.\nJanuary monthly income RM3200.00.',True))
        self.assertFalse(j['issues'])
        self.assertIn('通过',j['steps'][-1]['out'])
    def test_wrong_unit(self):
        j=self.task(6,'检查',source('budget.csv'),source('brief.md'),source('draft.md',b'Quarter total balance USD4020. January income [2] was RM3200.',True))
        self.assertTrue(any('币种' in i['reason'] for i in j['issues']))
        self.assertTrue(any('引文' in i['reason'] for i in j['issues']))
    def test_depend(self):
        for t in ('采访完成才能撰稿，排印必须等校对，校对必须等撰稿','排印要等校对，撰稿在采访之后，校对依赖撰稿'):
            j=self.task(0,t)
            self.assertEqual(j['steps'][-1]['out'],'采访 → 撰稿 → 校对 → 排印')
        self.assertEqual(self.task(0,'复审依赖签字，签字依赖复审')['status'],'waiting')
    def test_column(self):
        j=self.task(4,'求 score 列第 2 到 4 行的平均数',source('score.csv',b'year,score\n2025,4\n2026,12\n2027,20\n2028,200'))
        self.assertEqual(j['status'],'done')
        self.assertIn('12.00',j['steps'][-1]['out'])
        self.assertFalse(j['files'])
    def test_atlas(self):
        j=self.task(2,'按来源查证流量',source('a.txt',('摘要 '*400+'流量 120 GB').encode()),source('b.txt','流量 150 GB'.encode()))
        out=j['steps'][0]['out']
        self.assertTrue('120 GB' in out and '150 GB' in out and '冲突' in out)
    def test_unsupported(self):
        j=self.task(-1,'制作12分钟的宇宙讲稿')
        self.assertFalse(j['files'])