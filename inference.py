"""Local-only inference with bounded JSONL streaming and actual model metrics."""
import json
import time
from http.client import HTTPConnection,HTTPException
from local_ai import SERVICE, HOST, SMALL, BIG, approved, choose

class ModelError(Exception):pass

def request(path,data=None,timeout=6):
    if not SERVICE.alive():raise ModelError(SERVICE.error or '独立 Ollama 已退出，请重启 ORBIT')
    if path not in ('/api/tags','/api/show','/api/generate','/api/ps','/api/version'):
        raise ModelError('接口不可用')
    conn=HTTPConnection(HOST,SERVICE.port,timeout=timeout)
    start=time.perf_counter()
    try:
        body=json.dumps(data,ensure_ascii=False).encode() if data is not None else None
        conn.request('POST' if body else 'GET',path,body,{'Content-Type':'application/json'})
        r=conn.getresponse()
        if r.status!=200:
            message=r.read(2000).decode('utf-8','replace')
            raise ModelError(f'Ollama HTTP {r.status} '+message[:380])
        if data and data.get('stream'):
            parts=[]
            first=None
            size=0
            while line:=r.readline(1048576):
                size+=len(line)
                if size>4194304 or time.perf_counter()-start>timeout:raise ModelError('生成超过时长或大小限制')
                event=json.loads(line)
                if event.get('error'):raise ModelError(str(event['error'])[:400])
                token=event.get('response','')
                if token:
                    if first is None:first=time.perf_counter()
                    parts.append(token)
                if event.get('done'):
                    elapsed=time.perf_counter()-start
                    seconds=event.get('eval_duration',0)/1e9
                    count=event.get('eval_count',0)
                    return {'response':''.join(parts),'done_reason':event.get('done_reason'),
                            'metrics':dict(model=event.get('model'),elapsed_ms=round(elapsed*1000),
                              first_ms=round((first-start)*1000) if first else None,
                              tokens=count,prompt_tokens=event.get('prompt_eval_count'),
                              tokens_s=round(count/seconds,2) if seconds else None,
                              load_ms=round(event.get('load_duration',0)/1e6))}
            raise ModelError('响应中断，未收到结束标志')
        raw=r.read(4194305)
        if len(raw)>4194304:raise ModelError('响应过大')
        obj=json.loads(raw)
        if not isinstance(obj,dict):raise ModelError('Ollama 响应无效')
        return obj
    except (OSError,HTTPException,ValueError) as exc:
        raise ModelError(f'独立 Ollama 连接异常（{SERVICE.port}），请检查后重试') from exc
    finally:conn.close()

def names():
    return [item['name'] for item in request('/api/tags').get('models',[]) if approved(item)]

def loaded():
    return [dict(model=m.get('name'),size=m.get('size'),vram=m.get('size_vram'),context=m.get('context_length'))
            for m in request('/api/ps').get('models',[]) if m.get('name') in (SMALL,BIG)]

def reclaimable(resident,target):
    return sum((m.get('vram') or 0)//1048576 for m in resident
               if m.get('model') in (SMALL,BIG) and m['model']!=target)

def gpu_plan(hw,target,released):
    if target==BIG and hw.get('vram')==4096 and (hw.get('free_vram') or 0)+released>3600:
        return 32
    return None

def release_before_switch(target):
    # The runtime's size_vram excludes some driver allocations. Re-measure after unloading.
    for slot in loaded():
        model=slot['model']
        if model==target or model not in (SMALL,BIG):continue
        request('/api/generate',dict(model=model,keep_alive=0,stream=False),timeout=15)
        until=time.monotonic()+5
        while time.monotonic()<until and any(m['model']==model for m in loaded()):
            time.sleep(.1)

def select(data,available):
    if data['model']!='auto':return data['model'],'手选'
    hardware=SERVICE.hardware(refresh=data.get('complex',False) and SERVICE.last_model!=BIG)
    warm=SERVICE.last_model if time.monotonic()-SERVICE.last_time<75 else None
    return choose(data.get('complex',False),available,hardware['free_ram'],hardware['free_vram'],warm)

def status():
    hw=SERVICE.hardware()
    info=dict(port=SERVICE.port,connected=False,models=[],loaded=[],hardware=hw,cloud=False)
    try:
        info.update(models=names(),loaded=loaded(),version=request('/api/version')['version'],connected=True)
    except (KeyError,ModelError) as err:info['error']=str(err)
    return info

SCHEMA={'type':'object','properties':{'result':{'type':'string'},
        'evidence':{'type':'array','maxItems':4,'items':{'type':'string'}},
        'gaps':{'type':'array','maxItems':3,'items':{'type':'string'}}},
        'required':['result','evidence','gaps'],'additionalProperties':False}

def infer(data,call=None):
    call=call or request
    requested=data['model']
    available=names()
    model,reason=select(data,available)
    if model not in available:raise ModelError('所选本地权重缺失或摘要不匹配')
    info=request('/api/show',{'model':model},timeout=15)
    if info.get('remote_host') or info.get('remote_model') or not info.get('model_info') or (info.get('capabilities') and 'completion' not in info['capabilities']):
        raise ModelError('不能确认本地文本权重，已拒绝')
    payload=dict(model=model,system=data['system'],prompt=data['prompt'],stream=True,think=False,
                 keep_alive='90s',options=dict(num_ctx=4096,num_predict=min(data.get('limit',1200),1500),
                 temperature=0.35,top_p=0.9,seed=73,presence_penalty=0.35,repeat_penalty=1.07,num_batch=128))
    switch_ms=0
    if SERVICE.last_model and SERVICE.last_model!=model:
        start_switch=time.monotonic()
        release_before_switch(model)
        switch_ms=round(1000*(time.monotonic()-start_switch))
    if data.get('exact'):
        # Literal extraction needs neither sampling diversity nor repetition penalties.
        payload['options'].update(temperature=0,presence_penalty=0,repeat_penalty=1)
    if model==BIG:
        hw=SERVICE.hardware(refresh=SERVICE.last_model!=model)
        # Leave room for the vision adapter, the driver and the foreground browser.
        if SERVICE.last_model==model and time.monotonic()-SERVICE.last_time<75 and getattr(SERVICE,'gpu_layers',None):
            payload['options']['num_gpu']=SERVICE.gpu_layers
        else:
            layers=gpu_plan(hw,model,reclaimable(loaded(),model))
            if layers:payload['options']['num_gpu']=layers
    if data.get('structured'):
        from structured import spec
        payload['format']=spec(data) or SCHEMA
    attempts=[]
    for attempt in range(3):
        try:
            attempts.append(dict(model=model,gpu=payload['options'].get('num_gpu')))
            result=call('/api/generate',payload,timeout=300)
            break
        except ModelError as err:
            attempts[-1]['error']='资源不足'
            if not any(x in str(err).lower() for x in ('memory','alloc','cuda','out of','runner process','内存')):raise
            if attempt==0 and requested=='auto' and model==BIG and SMALL in available:
                model=payload['model']=SMALL
                release_before_switch(model)
                payload['options'].pop('num_gpu',None)
                reason='资源不足，改用 2B'
            elif payload['options'].get('num_gpu'):
                payload['options'].pop('num_gpu')
                reason+=' · 自动混合推理'
            elif 'num_gpu' not in payload['options']:
                payload['options']['num_gpu']=0
                reason+=' · CPU 重试'
            else:raise
    else:raise ModelError('模型显存和内存均不足')
    metrics=result['metrics']
    if metrics['model']!=model:raise ModelError('响应模型与调度不符')
    metrics.update(attempts=attempts,reason=reason,switch_ms=switch_ms,gpu_layers_requested=payload['options'].get('num_gpu'))
    try:metrics['loaded']=loaded()
    except ModelError:pass
    data['metrics']=metrics
    SERVICE.gpu_layers=payload['options'].get('num_gpu')
    SERVICE.last_model=model
    SERVICE.last_time=time.monotonic()
    if result.get('done_reason')=='length':raise ModelError('超出输出上限，请缩小任务')
    answer=result.get('response','').strip()
    if not answer:raise ModelError('本机模型没有输出')
    return answer
