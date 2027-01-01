"""Create editable decks via the application. Rendering is done by tests/render.ps1."""
import sys,time,tempfile
from pathlib import Path
from io import BytesIO
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from runtime import Queue
from test_runtime import wait
from test_roles import source
if __name__=='__main__':
    dest=ROOT/'docs/evidence/rc6'/('slides'+str(time.time_ns()))
    dest.mkdir()
    print(dest.name,flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp,Queue(tmp,None) as q:
        for n in [3,5,8,12,13]:
            j=wait(q,q.submit(dict(key=str(n),target=5,project='preview',text=f'生成 {n} 页英文 PPT',uploads=[source('budget.csv')])))
            if n==13:
                assert j['status']=='failed' and not j['files']
                print('13 pages rejected',j['error'])
                continue
            assert j['status']=='done',j['error']
            name,blob=q.download('preview',j['id'],j['files'][0]['id'])
            (dest/f'budget-{n}.pptx').write_bytes(blob)
            deck=Presentation(BytesIO(blob))
            assert abs(deck.slide_width/deck.slide_height-16/9)<.0001
            assert len(deck.slides)==n and all(s.has_notes_slide for s in deck.slides)
            assert len(set(s.shapes[2].text for s in deck.slides))==n
            assert any(x.has_chart for s in deck.slides for x in s.shapes)
            print(n,len(blob),flush=True)