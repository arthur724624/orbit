import io,zipfile,unittest
from test_roles import Case,source
from openpyxl import load_workbook
from pptx import Presentation
from docx import Document
from icalendar import Calendar

class Files(Case):
    def read(self,j,suffix):
        f=next(f for f in j['files'] if f['name'].endswith(suffix))
        return io.BytesIO(self.q.download('A',j['id'],f['id'])[1])
    def test_read(self):
        budget=source('budget.csv')
        j=self.task(4,'Excel',budget)
        ws=load_workbook(self.read(j,'xlsx')).active
        self.assertEqual(ws['D2'].value,'=B2-C2')
        self.assertIn('B5',ws['E5'].value)
        self.assertTrue(ws._charts)
        deck=Presentation(self.read(self.task(5,'生成5页英文 PPT',budget),'pptx'))
        self.assertEqual(len(deck.slides),5)
        self.assertTrue(any(s.has_chart for slide in deck.slides for s in slide.shapes))
        self.assertTrue(all(s.has_notes_slide for s in deck.slides))
        doc=Document(self.read(self.task(0,'5 分钟英文讲稿',budget),'docx'))
        self.assertTrue(562<=sum(len(p.text.split()) for p in doc.paragraphs)<=688)
        with zipfile.ZipFile(self.read(self.task(1,'周次课表筛选',source('weekly.csv')),'zip')) as z:
            self.assertIn('filter.js',z.namelist())
            self.assertIn('No classes',z.read('filter.js').decode())
        j=self.task(3,'明早九点提醒我彩排，持续半小时，先给我看')
        self.assertFalse(j['files'])
        j=self.q.action(dict(action='confirm',project='A',id=j['id'],rev=j['rev']))
        e=Calendar.from_ical(self.read(j,'ics').read()).walk('VEVENT')[0]
        self.assertEqual(str(e.decoded('DTSTART')),'2027-01-01 09:00:00+08:00')
        self.assertEqual(str(e.decoded('DTEND')),'2027-01-01 09:30:00+08:00')
    def test_damage(self):
        j=self.task(2,'寻找依据',source('brief.md'))
        f=j['files'][0]
        with self.assertRaises(ValueError):self.q.download('B',j['id'],f['id'])
        (self.q.root/j['id']/f['name']).write_bytes(b'bad')
        with self.assertRaises(ValueError):self.q.download('A',j['id'],f['id'])
        self.assertNotEqual(self.q.get('A',j['id'])['status'],'done')
