"""RTX 3050 Laptop trial. Benchmarks a denser GPU split via ORBIT's private process."""
import json, time, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from local_ai import SERVICE, BIG, resources
import inference

def main():
    folder=ROOT/'docs/evidence/rc4'/str(time.time_ns()//1000000)
    folder.mkdir(exist_ok=True,parents=True)
    print(folder,flush=True)
    with SERVICE:
        hw=resources()
        print(hw,flush=True)
        if hw['vram']!=4096 or hw['free_vram']<3600 or hw['free_ram']<3600:
            raise RuntimeError('Insufficient free resources to test GPU plan')
        def generate(path,payload,timeout):
            if payload['model']!=BIG:raise ValueError(payload['model'])
            return inference.request(path,dict(payload,options=dict(payload['options'],num_gpu=32)),timeout)
        for count in range(7):
            prompt='一场讲座计划容纳 '+str(130+count*9)+' 人，已有 '+str(57+count*4)+' 人报名。给出剩余名额与报名率，列出算式，给一句建议。'
            data=dict(model=BIG,system='核对数值，输出 JSON，result 不超过 100 字，写明算式，evidence 和 gaps 为空数组。',prompt=prompt,limit=480,structured=True)
            result=inference.infer(data,generate)
            hw=resources()
            record=dict(metrics=data['metrics'],hardware=hw,prompt=prompt,result=result)
            print(record['metrics'],hw['free_vram'],hw['free_ram'],flush=True)
            with (folder/'gpu.jsonl').open('a',encoding='utf8') as f:print(json.dumps(record,ensure_ascii=False),file=f)
            if hw['free_vram']<400 or hw['free_ram']<550:break

if __name__=='__main__':main()