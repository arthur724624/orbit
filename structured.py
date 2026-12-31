"""Schemas for validated applications. Always preserve generated field values for inspection."""
import json,re

def record(fields):
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)

def spec(data):
    string={'type':'string'}
    kind=data.get('format')
    if kind=='slides':
        count=data['pages']
        slide=record(dict(title=string,body=string,notes=string))
        return record(dict(slides=dict(type='array',items=slide,minItems=count,maxItems=count)))
    if kind=='python':return record(dict(source=string,assertion=string))
    if kind=='draft_review':
        item=record(dict(location=string,claim=string,status={'type':'string','enum':['通过','待改','证据不足']},evidence=string,suggestion=string))
        return record(dict(findings=dict(type='array',items=item,minItems=1,maxItems=10)))
    if kind=='correction':return record({'incorrect_draft_value':string,'correct_value_from_original':string})
    if kind=='citation':return record({'answer':string,'source_number':dict(type='integer',minimum=1)})
    if kind=='time':return record({'start_local':string,'end_local':string})
    if kind=='expression':return record({'expression':string})
    if kind=='review':return record({'verification':string,'verdict':string})
    if kind=='formula':return record({'equation':string,'answer':string})
    if kind=='order':return record({'sequence':dict(type='array',items=string,minItems=1,maxItems=24)})
    return None

def unpack(data,content):
    obj=json.loads(content)
    if data['format']=='slides':
        if len(obj['slides'])!=data['pages']:raise ValueError('模型幻灯片页数不符')
        lines=[]
        for slide in obj['slides']:
            values=[slide[key] for key in ('title','body','notes')]
            if any(not isinstance(v,str) or not v.strip() for v in values):raise ValueError('模型幻灯片有空字段')
            lines.append(' | '.join(' '.join(v.splitlines()).replace('|','/').replace('｜','/') for v in values))
        return dict(result='\n'.join(lines),evidence=[],gaps=[])
    kind=data['format']
    if kind=='draft_review':
        findings=obj['findings']
        if not findings or any(not row[key].strip() for row in findings for key in ('claim','location','status','evidence','suggestion')):
            raise ValueError('缺少草稿核对依据')
        result='\n'.join(' · '.join(row[k] for k in ('status','location','claim','evidence','suggestion')) for row in findings)
    elif kind=='correction':result=obj['incorrect_draft_value']+' -> '+obj['correct_value_from_original']
    elif kind=='citation':
        key='['+str(obj['source_number'])+']'
        if key not in data['prompt']:raise ValueError('引用编号不在原文中')
        result=obj['answer']+' '+key
    elif kind=='time':result=obj['start_local']+' – '+obj['end_local']
    elif kind=='expression':result=obj['expression']
    elif kind=='review':result=obj['verification']+' · '+obj['verdict']
    elif kind=='formula':result=obj['equation']+' · '+obj['answer']
    elif kind=='order':result=' → '.join(obj['sequence'])
    else:
        code=obj['source'].strip()
        assertion=obj['assertion'].strip()
        if not assertion.startswith('assert '):raise ValueError('模型缺失 assert')
        result=code+'\n'+assertion
    return dict(result=result,evidence=[],gaps=[])

def output_format(j,who):
    text=j['text']
    if j['target']==-1 and len(j['steps'])>1 and not j['sources']:
        if who==6:return 'review','verification 填独立核算的数值与依据，verdict 明确与前序结论一致或不一致。'
        if who==4:return 'formula','equation 填带运算符和等号的计算式，answer 给出结果及单位。'
    if who==0 and re.search('先后顺序|排序|依赖顺序',text):
        return 'order','按执行先后列出 sequence 数组。A 依赖 B 表示 B 在 A 前面。只使用原始步骤名称。'
    if who==2 and re.search(r'\[\d+\]',text) and re.search('引用|引文|IEEE',text,re.I):
        return 'citation','answer 只写所问的原值与单位，source_number 填匹配资料的方括号内数字。'
    if who==6 and j['target']==6 and any(f.get('draft') for f in j['sources']):return 'draft_review','逐条复核。'
    if who==6 and re.search('原值|错误值|修正值|纠错',text):
        return 'correction','找出草稿里不正确的值填在 incorrect_draft_value。再依据原始资料复核正确值填在 correct_value_from_original。只填被比较的两个值，保留原单位。'
    if who==3 and re.search('开始.*结束|起止时间|提醒|remind me|创建待办',text,re.I) and not re.search('取消|修改|cancel|edit',text,re.I):
        return 'time','解析为本地时间。先确定活动实际开始的年月日和时刻，再加持续时长，start_local 和 end_local 均用 YYYY-MM-DD HH:MM。相对日期以用户给定基准或系统日期换算，注意月末和年末进位。'
    if who==1 and '表达式' in text:
        return 'expression','expression 只包含一条 Python 表达式，保留变量名，禁止输出解释、赋值或函数定义。'
    return '',''