"""Synthetic fault injection for contracts. No model accuracy or benchmark claims."""
from test_roles import Case,source
from test_runtime import wait
from io import BytesIO
from zipfile import ZipFile
from pptx import Presentation
from docx import Document
import json
PPT='生成一份关于人工智能的5页PPT'
EN='生成一份关于雨水收集的3页英文演示文稿，给中学生看'
PY='生成 Python 源码 ZIP，实现 square_area，并附一个断言'
BOTH='生成5页PPT，再附一份 Python 源码 ZIP，用函数计算正方形面积'
UTAR='Orion，帮我准备 UTAR 的英文课堂汇报。按我给的资料做一份有公式和图表的 Excel、五页英文 PPT、五分钟英文 Word 讲稿，再让 Echo 单独复核金额和资料来源。不要发送任何文件，也不要建日历。'
class Contracts(Case):
    def setUp(self):
        super().setUp()
        def fault(d):
            if d.get('format')=='python':
                return json.dumps(dict(source='def square_area(x):\n    return x*x',assertion='assert square_area(2)==4'))
            if d.get('format')=='slides':
                return json.dumps(dict(slides=[dict(title=f'Rainwater collection {i}',body=f'Reuse water in garden {i}.',notes=f'Check water levels {i}') for i in range(d['pages'])]))
            return json.dumps(dict(result='已完成 RM4200 50%',evidence=[],gaps=[]))
        self.q.generate=fault
    def revise(self,j,text):
        return wait(self.q,self.q.action(dict(project='A',id=j['id'],rev=j['rev'],action='revise',text=text)))
    def raw(self,j,k):
        f=next(f for f in j['files'] if f['kind']==k and not f.get('old'))
        return self.q.download('A',j['id'],f['id'])[1]
    def test_F01_to_F07(self):
        for text,role,kind in [(PPT,5,'slides'),(EN,5,'slides'),(PY,1,'python'),('用 weekly.csv 生成按周次筛选的课表应用',1,'weekly'),('只列出5页PPT的标题，不要生成文件',5,''),('用文字解释 Python ZIP 文件的作用，不要写代码',1,'')]:
            for target in (-1,role):
                with self.subTest(text=text,target=target):
                    files=[source('weekly.csv')] if kind=='weekly' else []
                    j=self.task(target,text,*files,model='auto')
                    self.assertEqual(j['status'],'done',j.get('error'))
                    self.assertEqual([f['kind'] for f in j['files']],[kind] if kind else [])
                    self.assertEqual(j['target'],target)
                    if kind=='slides':self.assertEqual(len(Presentation(BytesIO(self.raw(j,kind))).slides),3 if text==EN else 5)
                    if kind=='python':self.assertIn('main.py',ZipFile(BytesIO(self.raw(j,kind))).namelist())
        j=self.task(-1,BOTH,model='auto')
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertEqual({f['kind'] for f in j['files']},{'slides','python'})
        self.assertTrue(j['acceptance']['complete'])
    def test_F08_to_F10(self):
        j=self.task(-1,'生成三页英文演示文稿',model='auto')
        self.assertEqual(j['status'],'waiting')
        j=self.revise(j,'主题为雨水收集')
        self.assertEqual(len(Presentation(BytesIO(self.raw(j,'slides'))).slides),3)
        old=self.raw(j,'slides')
        j=self.revise(j,'只改第三页，标题改为 Save rainwater')
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertNotEqual(old,self.raw(j,'slides'))
        self.assertEqual(len(j['files']),2)
        j=self.task(-1,'生成 Excel',source('budget.csv'),source('budget.csv',b'month,income_rm,expenses_rm\n2027-01,333,22'),model='auto')
        self.assertEqual(j['status'],'waiting')
        j=self.revise(j,'换成第二份')
        self.assertIn('311.00',j['steps'][-1]['out'])
    def test_partial(self):
        original=self.q.generate
        self.q.generate=lambda d:'bad' if d.get('format')=='python' else original(d)
        j=self.task(-1,BOTH,model='auto')
        self.assertEqual(j['status'],'partial')
        self.assertFalse(j['acceptance']['complete'])
        self.assertEqual(j['acceptance']['missing'],['python'])
        first=self.raw(j,'slides')
        self.q.generate=original
        j=wait(self.q,self.q.action(dict(project='A',id=j['id'],rev=j['rev'],action='resume')))
        self.assertEqual(j['status'],'done')
        self.assertEqual(first,self.raw(j,'slides'))
    def test_team_money(self):
        for t in ['收入3200，支出1780，算结余并复核','收入 RM3200，支出 RM1780，帮我算储蓄率并叫 Echo 检查']:
            for who in (-1,4):
                for model in ('','auto'):
                    with self.subTest(t=t,who=who,model=model):
                        j=self.task(who,t,model=model)
                        self.assertEqual(j['status'],'done')
                        self.assertIn('1420.00',j['steps'][-1]['out'])
                        self.assertIn('44.38%',j['steps'][-1]['out'])
                        self.assertNotIn('4200',j['steps'][-1]['out'])
                        self.assertTrue(any(s['who']==6 and s['source']=='工具' for s in j['steps']))
                        if model:self.assertTrue(j['acceptance']['conflict'])
                        if 'RM' not in t:self.assertNotIn('RM',j['steps'][-1]['out'])
    def test_negative(self):
        for t in ['收入和支出是什么区别','帮我解释增长率，不要计算','只规划，不要生成','先别创建日程']:
            j=self.task(-1,t,model='auto')
            self.assertFalse(j['files'])
            self.assertFalse(any(x['stage'] in ('十进制计算','日程预览') for x in j['steps']))
        j=self.task(-1,'不要日程，给我 Excel 和 PPT',source('budget.csv'))
        self.assertTrue({'budget','briefing'}<={f['kind'] for f in j['files']})
        self.assertNotIn('event',j)
    def test_utar(self):
        j=self.task(-1,UTAR,source('budget.csv'),source('brief.md'))
        self.assertEqual(j['status'],'done',j.get('error'))
        raw=self.raw(j,'budget')
        ppt=self.raw(j,'briefing')
        j=self.revise(j,'讲稿改成四分钟，其他都别动')
        self.assertEqual(raw,self.raw(j,'budget'))
        self.assertEqual(ppt,self.raw(j,'briefing'))
        self.assertTrue(450<=sum(len(p.text.split()) for p in Document(BytesIO(self.raw(j,'speech'))).paragraphs)<=550)
        j=self.revise(j,'把一月份支出改为 RM1880，重新核算，讲稿仍是四分钟')
        self.assertIn('3920.00',self.raw(j,'review').decode())
        self.assertNotIn('4020.00',self.raw(j,'review').decode())