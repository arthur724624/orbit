"""Render saved live content without another inference. No model scores are assigned."""
import json,sys,time
from pathlib import Path
from io import BytesIO
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import assist
from pptx import Presentation
if __name__=='__main__':
    base=ROOT/'docs/evidence/rc4'
    source=base/'1798726630781'
    dest=base/('reflow'+str(time.time_ns()))
    dest.mkdir()
    print(dest.name)
    for case in ['F01-team','F02-team','F07-team','F08-revised']:
        job=json.loads((source/case/'job.json').read_text(encoding='utf8'))
        job['sources']=[]
        s=next(x for x in job['steps'] if x.get('format')=='slides')
        assert s['metrics']['tokens'] and s['source']=='本机 AI'
        _,raw=assist.render(job,'slides',s['out'])
        assist.check('slides',raw,job)
        deck=Presentation(BytesIO(raw))
        titles=[x.shapes[2].text for x in deck.slides]
        assert titles==[x.split(' | ')[0] for x in s['out'].splitlines()]
        (dest/(case+'.pptx')).write_bytes(raw)
        print(case,titles)