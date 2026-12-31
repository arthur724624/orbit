from test_roles import Case,source
from test_runtime import wait
from unittest.mock import patch
import threading,time
TASK='用给定预算准备一份英文课堂汇报。生成一份带公式和图表的 Excel、一份 5 页英文 PPT、一份约 5 分钟的英文 Word 讲稿和一份复核记录。逐月列出结余和储蓄率，季度汇总用总收入作分母，标清来源。不要发送或创建日历事件。'

class Flow(Case):
    def team(self):return self.task(-1,TASK,source('budget.csv'),source('brief.md'))
    def action(self,j,a,**d):
        return self.q.action(dict(project='A',id=j['id'],rev=j['rev'],action=a,**d))
    def test_revise(self):
        j=self.team()
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertEqual([s['who'] for s in j['steps']],[0,2,4,5,0,6,0])
        self.assertEqual(self.q.events('A'),[])
        self.assertIn('41.02%',j['steps'][-2]['out'])
        old={f['kind']:f['sha'] for f in j['files']}
        j=wait(self.q,self.action(j,'revise',text='改成 4 分钟，只改讲稿，其他文件和数字不变'))
        self.assertEqual(j['status'],'done',j.get('error'))
        cur={f['kind']:f['sha'] for f in j['files']}
        for k in ('briefing','budget'):self.assertEqual(old[k],cur[k])
        for k in ('speech','review'):self.assertNotEqual(old[k],cur[k])
        self.assertEqual(len([f for f in j['files'] if f['kind']=='speech']),2)
        j=wait(self.q,self.action(j,'revise',text='把一月支出改为 RM1880'))
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertIn('1320.00',j['steps'][-2]['out'])
        self.assertIn('3920.00',j['steps'][-2]['out'])
    def test_late(self):
        start,release=threading.Event(),threading.Event()
        def late(d):
            start.set();release.wait(3)
            return '{"result":"late","evidence":[],"gaps":[]}'
        self.q.generate=late
        j=self.q.submit(dict(project='A',key='late',text='hello',model='test',target=2))
        self.assertTrue(start.wait(2))
        j=self.q.get('A',j['id'])
        self.action(j,'cancel')
        release.set()
        time.sleep(.1)
        j=self.q.get('A',j['id'])
        self.assertEqual(j['status'],'cancelled')
        self.assertNotIn('out',j['steps'][0])
    def test_two_rounds(self):
        with patch('artifacts.check_book',side_effect=[None,ValueError('fault')]*3):
            j=self.team()
        self.assertEqual(j['status'],'partial')
        self.assertEqual(j['repairs'],2)
    def test_write_failure(self):
        with patch.object(self.q,'store',side_effect=PermissionError()):
            self.assertEqual(self.task(4,'excel',source('budget.csv'))['status'],'failed')
    def test_revoke(self):
        j=self.task(2,'来源',source('brief.md'))
        f=j['files'][0]
        j=self.action(j,'revoke')
        self.assertFalse(j['sources'])
        self.assertFalse(j['history'])
        with self.assertRaises(ValueError):self.q.download('A',j['id'],f['id'])
