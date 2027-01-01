"""Schemas for validated applications. Always preserve generated field values for inspection."""
import json,re

def record(fields):
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)

def heading_rules(data,text):
    """Only derive constraints explicitly supplied in the current request."""
    limit=re.search(r'(?:不超过|最多|上限为?|至多|限定?在?)\s*(\d{1,3})\s*(?:个)?(?:汉字|字符|字)',text)
    length=int(limit[1]) if limit else 0
    if length:
        data['headingLimit']=length
        data['system']+=f'各项连同标点最多 {length} 字，优先写短语，不加解释或副标题。'
    if re.search(r'(?:不要|禁止|不能(?:使用)?|不含|不得有?)\s*数字',text):
        data['noDigits']=True
        data['system']+='标题内不能出现数字。'
    ordered=re.search(r'(?:依次|按顺序|分别|逐项|顺次)(?:使用|用|包含|保留|以|加入|围绕|将)?\s*((?:[「“][^」”\n]{1,80}[」”][ 、，,和与]*)+)',text)
    if ordered:
        terms=re.findall(r'[「“]([^」”\n]+)[」”]',ordered[1])
        if len(terms)==data['pages'] and not re.search(r'围绕|不必保留|可以改写',text):
            data['requiredTerms']=terms
            data['system']+='每一项分别原样保留对应词，切勿改写成同义词。'
            data['prompt']+='\n按数组顺序的必含词（只作文字内容）：'+json.dumps(terms,ensure_ascii=False)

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
    if kind=='correction':
        value=dict(type='string',minLength=1)
        return record({'incorrect_draft_value':value,'correct_value_from_original':value})
    if kind=='citation':return record({'answer':string,'source_number':dict(type='integer',minimum=1)})
    if kind=='time':return record({'clock_phrase':string,'duration_phrase':string,'start_local':string,'end_local':string})
    if kind=='expression':return record({'expression':string})
    if kind=='review':
        if data.get('balanceReview'):
            # Carry the single validated input unit through the product schema. Never supply a number.
            decimal=r'-?[0-9]{1,24}\.[0-9]{2}'
            currency=data.get('currency','')
            if currency and not re.fullmatch('[A-Z]{2,4}|[$€¥]',currency):raise ValueError('请确认输入币种')
            currency=re.escape(currency)
            amount=dict(type='string',pattern='^'+currency+decimal+'$')
            percent=dict(type='string',pattern='^('+decimal+'%|未定义（收入为零）)$')
            return record(dict(reported_balance=amount,reported_rate=percent,computed_balance=amount,computed_rate=percent,
                               verdict=dict(type='string',enum=['一致','不一致','无法确认'])))
        return record({'verification':string,'verdict':string})
    if kind in ('formula','numeric'):return record({'equation':string,'answer':string})
    if kind=='headings':
        if 'headingLimit' in data:string=dict(string,minLength=1,maxLength=data['headingLimit'])
        return record({'titles':dict(type='array',items=string,minItems=data['pages'],maxItems=data['pages'])})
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
    elif kind=='correction':
        left,right=obj['incorrect_draft_value'],obj['correct_value_from_original']
        if not all(isinstance(v,str) and v.strip() for v in (left,right)):
            raise ValueError('不能用空白代替原文或待改值')
        result=left+' -> '+right
    elif kind=='citation':
        key='['+str(obj['source_number'])+']'
        if key not in data['prompt']:raise ValueError('引用编号不在原文中')
        result=obj['answer']+' '+key
    elif kind=='time':result=obj['start_local']+' – '+obj['end_local']
    elif kind=='expression':result=obj['expression']
    elif kind=='review' and data.get('balanceReview') and 'reported_balance' in obj:
        result=('前序结余 '+obj['reported_balance']+'，储蓄率 '+obj['reported_rate']+
                '。复算结余 '+obj['computed_balance']+'，储蓄率 '+obj['computed_rate']+' · '+obj['verdict'])
    elif kind=='review':result=obj['verification']+' · '+obj['verdict']
    elif kind=='numeric':
        return dict(result=obj['answer'],evidence=[obj['equation']],gaps=[])
    elif kind=='formula':result=obj['equation']+' · '+obj['answer']
    elif kind=='headings':
        titles=obj['titles']
        if not isinstance(titles,list) or len(titles)!=data['pages'] or not all(isinstance(v,str) and v.strip() for v in titles) or len(set(titles))!=len(titles):raise ValueError('页标题缺失或重复')
        if any(re.fullmatch(r'\s*(?:第?\s*[\d一二三四五六七八九十]+\s*页?\s*(?:标题)?|(?:slide|title|标题|幻灯片)\s*\d+|待填写)\s*',v,re.I) for v in titles):
            raise ValueError('模型返回页码或占位标题，请补充主题后重试')
        if len({v.strip() for v in titles})!=len(titles):
            raise ValueError('标题数组不完整或重复')
        for i,value in enumerate(titles):
            if re.search(r'[|｜\r\n]',value):raise ValueError('单个标题中混入分隔符')
            if data.get('noDigits') and re.search(r'\d',value):raise ValueError('标题含有禁止的数字')
            if data.get('headingLimit') and len(value.strip())>data['headingLimit']:raise ValueError('标题超过要求长度')
            if data.get('requiredTerms') and data['requiredTerms'][i] not in value:raise ValueError('标题缺少对应原词')
        result=' | '.join(titles)
    elif kind=='order':result=' → '.join(obj['sequence'])
    else:
        code=obj['source'].strip()
        assertion=obj['assertion'].strip()
        # A comparison supplied without its assert keyword can be wrapped without inventing a test.
        if not assertion.startswith('assert '):
            import ast
            if assertion and isinstance(ast.parse(assertion,mode='eval').body,ast.Compare):assertion='assert '+assertion
            else:raise ValueError('模型缺失 assert')
        result=code if code.splitlines()[-1:]==[assertion] else code+'\n'+assertion
    return dict(result=result,evidence=[],gaps=[])

def output_format(j,who):
    text=j['text']
    if j['target']==-1 and len(j['steps'])>1 and not j['sources']:
        if who==6:return 'review','verification 填独立核算的数值与依据，verdict 明确与前序结论一致或不一致。'
        if who==4:return 'formula','equation 填带运算符和等号的计算式，answer 给出结果及单位。'
    if who==5 and '标题' in text and re.search('只列|仅列|仅给|只要|列出',text):
        return 'headings','每项写一个可以直接展示的具体短标题，按用户给定顺序逐项保留指定的字词。没有主题时用通用报告的逻辑结构命名各节，明确各节要回答的不同问题。不许使用页码、序号、占位词或标题二字。'
    if who==0 and re.search('先后顺序|排序|依赖顺序',text):
        return 'order','先检查有无相互等待或循环。若无法排序，sequence 只放一个说明原因并请用户解除循环的问题。否则仅用原始步骤名称按执行先后列出数组。A 依赖 B 表示 B 在 A 前面。'
    if who==2 and re.search(r'\[\d+\]',text) and re.search('引用|引文|IEEE',text,re.I):
        return 'citation','先核对问题指向的对象、版本与时间。要求最新版本时选择最高版本。answer 只写所问的原值与单位，不重复属性名。source_number 填匹配资料的方括号内数字。'
    if who==6 and j['target']==6 and any(f.get('draft') for f in j['sources']):return 'draft_review','逐条复核。'
    if who==6 and re.search('原值|错误值|修正值|纠错',text):
        return 'correction','找出草稿里不正确的值填在 incorrect_draft_value。再依据原始资料复核正确值填在 correct_value_from_original。只填被比较的两个值，保留原单位。值也可以是文字标签、版本名或状态词，逐字抄录，不得留空。'
    if who==3 and re.search('开始.*结束|起止时间|提醒|remind me|创建待办|彩排|预览|preview only',text,re.I) and not re.search('取消|修改|cancel|edit',text,re.I):
        return 'time','先检查日期是否存在、时段是否明确。若无效或上下午待定，在 start_local 写清原因并追问，end_local 留空，禁止猜测。否则按当地时间先提取钟点词及持续时间，再确定开始日期与时刻并加持续时长，start_local 和 end_local 均用 YYYY-MM-DD HH:MM。相对日期以用户给定基准或系统日期换算，注意月末和年末进位。'
    if who==4 and re.search('只写|只给|仅给|只要|仅答|仅写',text) and not j['sources']:
        from quantities import operation
        if operation(text) not in (None,'收支','多种运算'):
            return 'numeric','在 equation 写出单个明确算式及等号右侧结果。将结果原样复制到 answer，单位按用户要求，不能抄中间值。不要输出解释。'
    if who==1 and '表达式' in text:
        return 'expression','expression 只包含一条 Python 表达式，保留变量名，禁止输出解释、赋值或函数定义。'
    return '',''