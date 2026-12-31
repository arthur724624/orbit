"""Manual live gate. Writes no verdict about semantic quality."""
import sys,json,time,tempfile,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import office
from local_ai import SERVICE
import atexit
from workers import NAMES
from runtime import Queue
parser=argparse.ArgumentParser()
parser.add_argument('--model',required=True)
args=parser.parse_args()
SERVICE.start()
atexit.register(SERVICE.close)
try:
    if args.model not in office.list_models():sys.exit('BLOCKED: local model unavailable')
except office.ModelError as e:sys.exit('BLOCKED: '+str(e))
prompts=[
 '列出制作一份英文预算幻灯片的工作流及依赖。',
 '用 Python 写带零分母保护的储蓄率函数及测试。',
 '依据 [1] L3 Income was RM100. 引用证据，不要猜支出。',
 '2027-01-02 09:00 在吉隆坡彩排30分钟，列出起止时间。',
 '收入 RM500，支出 RM125，求结余和储蓄率。',
 '给大一学生设计三页英文演示，主题为按月储蓄。',
 '收入 500，支出 125，草稿说结余 350，请复核。',
 '协作分析预算。收入 RM500，支出 RM125。写英文汇报并复核。']
with tempfile.TemporaryDirectory() as tmp, Queue(tmp,office.generate) as q:
    for i,text in enumerate(prompts):
        j=q.submit(dict(key=str(i),project='test',text=text,target=i if i<7 else -1,model=args.model))
        while j['status'] in ('queued','running','review'):
            time.sleep(.4)
            j=q.get('test',j['id'])
        for s in j['history']:
            print(json.dumps(dict(model=args.model,role=NAMES[s['who']],ms=s['end']-s['start'],
                                  text=text,output=s.get('out'),error=s.get('error')),ensure_ascii=False),flush=True)
        if j['status']!='done':sys.exit('FAIL: '+j.get('error',''))
print('PARTIAL: review evidence, factual correctness and role-specific completeness manually.')
