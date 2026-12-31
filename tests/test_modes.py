import unittest
from test_roles import Case,source
from test_flow import TASK
from test_runtime import wait
from unittest.mock import patch

class Modes(Case):
    def test_mixed(self):
        prompts=[]
        def simulate(data):
            prompts.append(data)
            return '{"result":"schema test","evidence":["test"],"gaps":[]}'
        self.q.generate=simulate
        j=self.task(-1,TASK,source('budget.csv'),source('brief.md'),model='schema-test')
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertIn('budget',[f['kind'] for f in j['files']])
        self.assertEqual({s['source'] for s in j['steps']},{'工具','本机 AI'})
        self.assertTrue(any('4020' in item['prompt'] for item in prompts))

    def test_direct_model_missing(self):
        def blank(d):return 'disallowed prose'
        self.q.generate=blank
        j=self.task(4,'收入 RM300，支出 RM20',model='missing')
        self.assertEqual(j['status'],'failed')
        self.assertNotIn('out',j['steps'][0])

    def test_reassign(self):
        j=self.task(-1,TASK,source('budget.csv'),source('brief.md'),hold=True)
        def action(name,**d):
            return self.q.action(dict(project='A',action=name,id=j['id'],rev=j['rev'],**d))
        self.assertEqual(j['status'],'paused')
        j=action('assign',index=4,who=5)
        j=wait(self.q,action('resume'))
        self.assertEqual(j['status'],'done')
        self.assertIn('Vision',j['steps'][0]['out'])
        self.assertTrue(any(f['kind']=='speech' and f['who']==5 for f in j['files']))

    def test_sources_roundtrip(self):
        for role,req in [(0,'生成 4 分钟讲稿'),(4,'预算'),(5,'5页汇报')]:
            j=self.task(role,req,source('budget.csv'))
            f=j['files'][0]
            name,raw=self.q.download('A',j['id'],f['id'])
            detail=self.q.api('preview',dict(project='A',uploads=[source(name,raw)]))['files'][0]
            self.assertTrue(detail['text'])
            self.assertIn('L1',detail['scope'])

    def test_pdf(self):
        from pypdf import PdfWriter
        from io import BytesIO
        for encrypted in (False,True):
            w=PdfWriter()
            w.add_blank_page(width=200,height=200)
            if encrypted:w.encrypt('dummy')
            buf=BytesIO();w.write(buf)
            with self.assertRaisesRegex(ValueError,'加密' if encrypted else '扫描'):
                self.q.api('preview',dict(project='A',uploads=[source('doc.pdf',buf.getvalue())]))
