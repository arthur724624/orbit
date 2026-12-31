"""Summarize recorded performance and the original verdicts. Never rescore failures."""
import argparse, json, statistics
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'docs/evidence/live'

def read(name):
    if not name.replace('-','').isalnum():raise ValueError('Invalid run name')
    return [json.loads(line) for line in (OUT/(name+'.jsonl')).read_text(encoding='utf8').splitlines()]

def summary(run):
    rows=read(run)
    samples=read(run+'-samples')
    if sorted(r['index'] for r in rows)!=list(range(1,81)):raise ValueError('Need 80 distinct tasks')
    model=rows[0]['model']
    assert all(r['model']==model for r in rows)
    for r in rows:
        ai=[s for s in r['steps'] if s.get('source')=='本机 AI']
        if r['real']:
            assert len(ai)==(4 if r['role']=='Team' else 1)
            assert all(s['metrics']['tokens']>0 and s['metrics']['model']==model for s in ai)
    roles={}
    for role in dict.fromkeys(r['role'] for r in rows):
        group=[r for r in rows if r['role']==role]
        assert len(group)==10
        roles[role]=dict(actual=sum(r['real'] for r in group),passed=sum(r['passed'] for r in group),
                         failed=[r['index'] for r in group if not r['passed']])
    metrics=[s['metrics'] for r in rows for s in r['steps'] if s.get('metrics',{}).get('model')==model]
    warm=[m for m in metrics if m['load_ms']<1000]
    def median(key):return round(statistics.median(m[key] for m in warm if m.get(key) is not None),2)
    def peak(key):return max((s[key] for s in samples if s.get(key)!=None),default=None)
    usage=[s['vram']-s['free_vram'] for s in samples if s.get('vram') and s.get('free_vram')!=None]
    return dict(model=model,actual=sum(r['real'] for r in rows),passed=sum(r['passed'] for r in rows),
        accuracy=round(sum(r['passed'] for r in rows)*100/len(rows),2),roles=roles,
        tool_cases=sum(r.get('tool_passed') is not None for r in rows),
        tool_passed=sum(r.get('tool_passed') is True for r in rows),
        generations=len(metrics),warm=len(warm),first_request_ms=metrics[0]['first_ms'],
        median_first_warm_ms=median('first_ms'),median_speed_warm=median('tokens_s'),
        median_generation_ms=median('elapsed_ms'),peak_gpu_pct=peak('gpu_pct'),samples=len(samples),
        peak_total_vram_MiB=max(usage,default=None),
        model_vram_MiB=max((round((m.get('vram') or 0)/1048576) for d in metrics for m in d.get('loaded',[]) if m['model']==model),default=None),
        minimum_free_ram_MiB=min((s['free_ram'] for s in samples if s.get('free_ram') is not None),default=None),
        max_resident=max(len(m.get('loaded',[])) for m in metrics))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('runs',nargs='+')
    args=ap.parse_args()
    results={r:summary(r) for r in args.runs}
    raw=json.dumps(results,ensure_ascii=False,indent=2)
    (OUT/('-'.join(args.runs)+'-summary.json')).write_text(raw,encoding='utf8')
    for name,r in results.items():
        print(name,{k:v for k,v in r.items() if k!='roles'})
        print({role:group['passed'] for role,group in r['roles'].items()})