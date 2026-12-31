import json,io,zipfile
from pptx import Presentation
from test_roles import Case
import unittest

class Assist(Case):
    """File boundaries using simulated replies, separate from live inference."""
    def test_model_deck(self):
        lines=['雨水 | 雨水收集 | 讲原理','容器 | 过滤 | 讲容积','节水 | 方法 | 讲例子']
        self.q.generate=lambda d:json.dumps(dict(result='\n'.join(lines),evidence=[],gaps=[]))
        j=self.task(5,'生成 3 页 PPT 介绍雨水',model='test')
        self.assertEqual(j['status'],'done',j.get('error'))
        self.assertEqual(len(j['files']),1)
        raw=self.q.download('A',j['id'],j['files'][0]['id'])[1]
        self.assertEqual(len(Presentation(io.BytesIO(raw)).slides),3)
        j=self.task(5,'生成 5 页 PPT 介绍雨水',model='test')
        self.assertEqual(j['status'],'failed')
        self.assertFalse(j['files'])

    def test_python_zip(self):
        self.q.generate=lambda d:json.dumps(dict(result='def total(a,b):\n    return a+b\nassert total(3,2)==5',evidence=[],gaps=[]))
        j=self.task(1,'生成 Python 源码 ZIP，函数实现加法',model='test')
        self.assertEqual(j['status'],'done',j.get('error'))
        raw=self.q.download('A',j['id'],j['files'][0]['id'])[1]
        with zipfile.ZipFile(io.BytesIO(raw)) as z:self.assertIn('def total',z.read('main.py').decode())

    def test_bad_generation(self):
        self.q.generate=lambda d:json.dumps(dict(result='no valid code',evidence=[],gaps=[]))
        j=self.task(1,'生成 Python 源码 ZIP',model='test')
        self.assertEqual(j['status'],'failed')
        self.assertFalse(j['files'])