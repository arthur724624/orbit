import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from local_ai import SERVICE,SMALL,BIG
import inference
with SERVICE:
    print(inference.status(),flush=True)
    for m in inference.names():
        data=dict(model=m,system='你负责数据复核。简洁回答，给出公式。',prompt='图书馆借出 36 本，收回 9 本。请核对仍借出的数量，说明过程。',structured=True,limit=180)
        try:
            print(inference.infer(data),flush=True)
            print(data.get('metrics'),SERVICE.hardware(True),flush=True)
        except Exception as e:print(type(e).__name__,e,flush=True)
