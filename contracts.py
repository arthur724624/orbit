"""Server-owned task intents, outputs, and postconditions shared by routing and storage."""
import re
from quantities import operation, money, rate, Clarify, cn
import verification
from workers import step, NAMES
from sources import data_files
from decimal import Decimal as D

ART={'任务分工':'plan','分工表':'plan','演示文稿':'briefing','英文讲稿':'speech','源码生成':'weekly',
     '证据检索':'evidence','固定版本复核':'review','逐项复核':'review','单页修订':'slides'}
OWNER={'slides':5,'python':1,'weekly':1,'budget':4,'briefing':5,'review':6,'evidence':2,'plan':0}
def wants_review(t):
    return bool(re.search(r'复核|审查|审核|review|echo.{0,6}(检查|核对)|核验',t,re.I)) and not re.search('不要复核|无需复核',t)
def written_only(t):
    return bool(re.search('只(?:需|要)?(?:列出|解释|规划|给出|给我)?(?:.{0,12}标题|文字|大纲|提纲|说明)|不要(?:生成文件|写代码|创建文件)|用文字解释|只规划|什么区别|解释增长率|不要计算|仅给.{0,6}实名|只给.{0,4}名字|先别创建|preview only text|text only',t,re.I))

def ask(j,msg):
    j['question']=msg
    return [step(0,'等待补充')]

def job_plan(j,legacy):
    t=j['text']
    target=j['target']
    files=j['sources']
    ai=bool(j['model'])
    table=data_files(files)
    if len({f['name'].casefold() for f in files})!=len(files):
        return ask(j,'存在同名资料，请按上传顺序指定第几份，或重新选择。')
    if re.search('沿用刚才|上一个项目|继续上一份',t):
        return ask(j,'请在当前项目打开原任务追加约束，或明确说明要处理哪些资料。')
    if re.search('只(?:要|需|做|给|列出)(?:一份)?分工|仅分工|先别执行',t):
        return [step(0,'分工表')]
    if target in (-1,0) and re.search('先.{0,5}(计划|方案|规划).{0,8}(?:确认|批准)|等我确认再',t) and not j.get('planApproved'):
        j['awaitPlan']=True
        j['question']='仅列计划，尚未执行。请确认执行或取消。'
        j['clarify']=dict(kind='approval',options=['确认执行'])
        return [step(0,'计划预览')]
    if target==-1 and table and re.search(r'只(?:做|要|生成|制作)\s*(?:Excel|工作簿)',t,re.I) and not re.search('不生成文件|不要生成文件|只分析',t):
        report=[step(4)]
        if wants_review(t):report.extend([step(6,'固定版本复核',[0]),step(0,'汇总交付',[1])])
        return report
    if target in (-1,0) and re.search(r'才能|必须等|须等|依赖|要等|在.{1,12}后',t) and not files and not re.search('PPT|讲稿',t,re.I):
        if dependencies(t):return ([step(0,'模型撰写')] if ai else [])+[step(0,'依赖排序',([0] if ai else []))]
    if target in (2,-1) and not files:
        from grounding import version_scalar
        if version_scalar(t):
            return ([step(2,'模型撰写')] if ai else [])+[step(2,'版本原文对照',[0] if ai else [])]
    if target in (6,-1) and not files:
        from grounding import inline_pair
        if inline_pair(t):
            return ([step(6,'模型撰写')] if ai else [])+[step(6,'原文逐字对照',[0] if ai else [])]
    if re.search(r'只分析|不生成文件|先别改文件|不生成\s*PPT|不改原稿|只帮我写草稿|不修改文件|只提供大纲',t,re.I):
        who=target if target>=0 else 6 if re.search('错误|复核|审核',t) else 5 if re.search('PPT|演示',t,re.I) else 0
        return [step(who,'模型撰写' if ai else '仅文字')]
    if written_only(t) and not (operation(t) and wants_review(t) and not table):
        who=target if target>=0 else 5 if re.search('PPT|演示',t,re.I) else 1 if re.search('Python|代码',t,re.I) else 0
        return [step(who,'模型撰写' if ai else '仅文字')]
    if target in (-1,3) and re.search(r'预览|提醒|日程|待办|tomorrow|esok|am\b|pm\b|明天|明早|明晚|今晚|改到|取消',t,re.I) and not re.search('不要[^，。]{0,10}(?:日程|日历)|别建日历',t):
        if re.search('预览|preview only|先不要写入|禁止写入|仅看|不写入',t,re.I):
            return ([step(3,'模型撰写')] if ai else [])+[step(3,'时段复算',[0] if ai else [])]
        return ([step(3,'模型撰写')] if ai else [])+[step(3,deps=[0] if ai else [])]
    op=operation(t)
    if target in (-1,4) and table and '列' in t and op in ('求和','平均数','平均值','极差','中位数'):
        return ([step(4,'模型撰写')] if ai else [])+[dict(step(4,deps=[0] if ai else []),selection=True)]
    if target in (-1,4) and not table and op and not re.search('PPT|excel|讲稿|幻灯片|工作簿',t,re.I):
        if wants_review(t):
            stages=[step(0,'任务范围'),step(4,deps=[0])]
            if ai:stages.append(step(6,'模型撰写',[1]))
            stages.extend([step(6,'独立复算',[1]),step(0,'核算汇总',[1,len(stages)])])
            return stages
        if target in (-1,4):
            return ([step(4,'模型撰写')] if ai else [])+[step(4,deps=[0] if ai else [])]
    if target in (-1,1) and re.search('周次|课表|weekly',t,re.I):
        return ([step(1,'模型撰写')] if ai else [])+[step(1,deps=[0] if ai else [])]
    deck=bool(re.search('ppt|演示|幻灯片|presentation',t,re.I)) and not re.search('不要(?:生成|做)?(?:PPT|演示文稿)',t,re.I)
    py=bool(re.search('python',t,re.I) and re.search('源码|zip|打包|下载',t,re.I))
    if (target in (-1,5,1) and not table and (deck or py) and
        re.search('生成|制作|做|创建|导出|提供|给我|附|create|generate|build',t,re.I)):
        if re.search(r'(?:[两二三四2-9]份|多个).{0,12}(PPT|演示|ZIP)',t,re.I):
            return ask(j,'每个任务每种文件目前只支持一份，请拆成多个任务。')
        actions=[]
        if deck:
            if not files and not py:
                rest=re.sub(r'请|帮我|给我|生成|一份|制作|关于|来个|做|创建|导出|[0-9一二三四五六七八九十两]+\s*页|英文|中文|幻灯片|演示文稿|演示|PPTX?|[，。！？,.\s的]+','',t,flags=re.I)
                if not rest:return ask(j,'请补充演示主题，将保留原页数和语言。')
            if files and not ai:actions.append(step(5))
            else:actions.append(dict(step(5,'模型撰写' if ai else '需要模型'),format='slides'))
        if py:actions.append(dict(step(1,'模型撰写' if ai else '需要模型'),format='python'))
        if len(actions)>1 or wants_review(t):
            actions+=[step(6,'文件核验',range(len(actions))),step(0,'汇总交付',[len(actions)])]
        return actions
    if target==-1 and table and re.search('excel|工作簿|数据表|xlsx',t,re.I) and not deck and not re.search('讲稿|word',t,re.I) and not wants_review(t):
        return ([step(4,'模型撰写')] if ai else [])+[step(4,deps=[0] if ai else [])]
    return legacy(j)

def annotate(j,steps):
    promised=[]
    for i,s in enumerate(steps):
        who=s['who']
        if who not in range(7) or any(k<0 or k>=i for k in s['deps']):raise ValueError('步骤成员或前置依赖无效')
        output=s.get('kind') or s.get('format') or ART.get(s['stage'])
        if s['stage']=='十进制计算' and data_files(j['sources']) and not s.get('selection'):output='budget'
        if output:
            if output in OWNER and OWNER[output]!=who:raise ValueError('交付权限与成员不符')
            if output in promised:raise ValueError('同类文件每次限一份，请拆分任务')
            promised.append(output)
        s.update(output=output,allowed=[s['stage']],version=j['version'])
    j['contract']=dict(roles=[dict(who=s['who'],stage=s['stage'],deps=s['deps'],output=s['output']) for s in steps],requested=j['target'],expected=promised,goal=j['text'],forbidden=re.findall('(?:不要|禁止|先别)[^，。\\n]+',j['text']),
                       version=j['version'],sources=[f.get('sha') for f in j.get('sources',[])],
                       language=next(iter(re.findall('中文|英文|马来文|English',j['text'],re.I)),''),counts=re.findall(r'[一二三四五六七八九十两\d]+\s*(?:页|分钟|份)',j['text']),confirmation=any(s['stage'] in ('日程预览','计划预览') for s in steps),success='交付齐全、可回读，指定复核已完成')
    return steps

def assess(j):
    available={f['kind'] for f in j['files'] if not f.get('old') and not f.get('stale')}
    expected=j.get('contract',{}).get('expected',[])
    missing=[k for k in expected if k not in available]
    finished=j['index']==len(j['steps']) and not j.get('question') and not j.get('error')
    conflict=any(s.get('conflict') for s in j['steps']) or bool(j.get('issues'))
    review=next((x for x in reversed(j['steps']) if x['stage'] in verification.REVIEWS),None)
    ok=bool(review and verification.valid(j,review))
    if ok and finished and review['stage']=='独立复算':
        ok=j['steps'][-1].get('out')==verification.summary(j,review)
    reviewed=bool(ok and finished and not missing and not conflict and j['status']=='done')
    j['acceptance']=dict(finished=finished,complete=not missing,missing=missing,conflict=conflict,
                         reviewed=reviewed,scope=review['stage'] if reviewed else '',version=j['version'],
                         verdict='存在冲突' if conflict else '需要澄清' if j.get('question') else '通过' if reviewed else '未复核')
    if j['status']=='done' and missing:j.update(status='partial',error='未交付或已失效：'+'、'.join(missing))

def dependencies(t):
    graph={}
    for part in re.split('[，。；,;？?\\n]',t):
        part=re.split('[:：]',part)[-1].strip()
        part=re.sub('^请|^然后|^再','',part)
        if re.search(r'依赖(?:顺序|关系|排序|有向图|列表|图|链)',part) or re.match(r'(?:按|按照|根据|只列|仅列|列出|整理|给出)依赖',part):continue
        part=re.sub('前还?需(?:要)?','依赖',part)
        m=re.fullmatch(r'(.{1,16}?)完成才能(.{1,16})',part)
        if m:a,b=m.groups()
        else:
            m=re.fullmatch(r'(.{1,16}?)(?:必须等|须等|依赖|要等)(.{1,16}?)',part)
            if not m:m=re.fullmatch(r'(.{1,16}?)在(.{1,16}?)之?后',part)
            if not m:continue
            b,a=m.groups()
        graph.setdefault(a.strip(),set())
        graph.setdefault(b.strip(),set()).add(a.strip())
    order=[]
    while graph:
        ready=[k for k,v in graph.items() if not v]
        if not ready:return '依赖循环，请调整：'+'、'.join(graph)
        for k in ready:order.append(k);del graph[k]
        for remaining in graph.values():remaining.difference_update(ready)
    return ' → '.join(order)

def independent(j):
    base=next((s for s in j['steps'] if 'calculation' in s),None)
    if not base:raise ValueError('缺少原始工具结果')
    data=base['calculation']
    audited=verification.audit(j,base)
    if audited:
        a,b,bal,pct=audited
        for s in j['steps']:
            if s['stage']!='模型撰写' or not s.get('out'):continue
            draft=s['out'].replace('−','-')
            if s.get('comparison'):
                pairs=s['comparison']
                for prefix in ('reported','computed'):
                    amount_text=re.sub(r'\s','',pairs[prefix+'_balance'].replace('−','-'))
                    amount_hit=re.fullmatch(r'([A-Za-z]{2,4}|[$€¥])?([+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)',amount_text)
                    rate_text=re.sub(r'\s','',pairs[prefix+'_rate'].replace('−','-'))
                    unit=(amount_hit[1] or '').upper().replace('MYR','RM') if amount_hit else ''
                    if (not amount_hit or unit!=data['unit'] or len(amount_text)>35 or
                            D(amount_hit[2].replace(',',''))!=D(money(bal))):
                        s['conflict']='前序摘录或独立复算的金额、币种不符'
                    if pct.endswith('%'):
                        if not re.fullmatch(r'[+-]?\d{1,24}(?:\.\d+)?%',rate_text) or D(rate_text[:-1])!=D(pct[:-1]):
                            s['conflict']='前序摘录或独立复算的比率不符'
                    elif rate_text!=pct:s['conflict']='请核实分母为零时的比率'
            terms=list(re.finditer(r'(?:RM|USD|MYR|EUR)?[+-]?\d+(?:,\d{3})*(?:\.\d+)?%?',draft))
            amount=r'[+-]?\d+(?:,\d{3})*(?:\.\d+)?'
            field=rf'(收入|原始支出|原支出|总支出|支出|结余|余额|income|original expenses?|expenses?|balance)\s*(?:[=:：为是]\s*)?(?:[A-Z]{{2,3}})?\s*({amount})(?![\d.%])'
            for match in re.finditer(field,draft,re.I):
                tag,token=match.groups()
                # A labelled equation starts with an operand. Verify both arithmetic and result.
                equation=re.match(rf'\s*([-+])\s*(?:RM|MYR|USD|EUR)?\s*({amount})\s*=\s*(?:RM|MYR|USD|EUR)?\s*({amount})(?![\d.%])',draft[match.end():],re.I)
                if equation:
                    op,other,result=equation.groups()
                    left,right,total=(D(x.replace(',','')) for x in (token,other,result))
                    if (left+right if op=='+' else left-right)!=total:
                        s['conflict']='模型算式两侧数值不符'
                    token=result
                if tag.lower() in ('收入','income'):expected=a
                elif tag.lower() in ('结余','余额','balance'):expected=bal
                elif tag.lower().startswith(('原','original')):expected=D(data['samples'][1]['value'])
                else:expected=b
                if money(D(token.replace(',','')))!=money(expected):
                    s['conflict']='模型字段与原始收支方向不一致'
            if re.search(r'不一致|不相符|有误|无法核实|存疑|不符|不同意|证据不足|结果错误|结论错误|计算错误|未通过|无法确认|\b(?:incorrect|disagree|mismatch|inconsistent)\b',draft,re.I):
                s['conflict']='模型提出异议，请检查原始输入和复算结果'
            got_balance=got_rate=False
            if not terms:s['conflict']='未提供复核数值，不能确认模型意见'
            allowed={money(a),money(b),money(bal)}|{money(D(v['value'])) for v in data['samples']}
            for found in terms:
                token=found[0].replace(',','')
                unit=re.match('[A-Z]+',token)
                if unit and unit[0].replace('MYR','RM')!=data['unit']:
                    s['conflict']='模型币种与原始输入不符'
                    break
                v=re.sub('[A-Z]','',token)
                lead=draft[:found.start()].rstrip()
                if v.startswith('-') and lead and lead[-1].isdigit():v=v[1:]
                value=D(v.rstrip('%'))
                if abs(value)>=D('1e24'):
                    s['conflict']='模型返回超出核验范围的金额'
                    break
                if v.endswith('%'):
                    if value==100 and re.search(r'[×*/÷]\s*$',lead):continue
                    ok=money(value)+'%'==pct
                    got_rate=got_rate or ok
                else:
                    ok=money(value) in allowed
                    got_balance=got_balance or money(value)==money(bal)
                    if a and (value==bal/a or money(value)+'%'==pct):
                        ok=ok or bool(re.search('储蓄率|比率|率计算|[÷/×*]',lead[-60:]))
                if not ok:
                    s['conflict']='模型金额、单位或比率与工具不一致'
                    break
            if not got_balance or (pct.endswith('%') and re.search(r'储蓄率|结余率|savings? rate',j['text'],re.I) and not got_rate):
                s.setdefault('conflict','模型缺少所需的结余或比率，请核对工具复算')
    else:
        for draft in j['steps']:
            if draft['stage']!='模型撰写' or not draft.get('out'):continue
            # A free-form draft cannot grant approval. Only compare a determinate labelled value.
            def result_number(line):
                match=re.search(r'(?:=|为|是|:|：)\s*(?:RM|USD|MYR)?\s*([+-]?\d+(?:\.\d+)?)(%?)\s*$',line.strip())
                return (money(D(match[1])),match[2]) if match and len(match[1])<23 else None
            value=result_number(base['out'].splitlines()[0])
            proposal=result_number(draft['out'].split(' · ')[0].splitlines()[0])
            if value is None or value!=proposal:draft['conflict']='无法从模型草稿确认统计结论，请采用工具结果并人工核对'
    return '依据原始输入复算，显示保留两位。\n'+base['out']
def compare(j,s,out):
    """Compare a machine-checkable draft with the actual tool, leaving both intact."""
    if not s.get('deps') or s['stage'] not in ('时段复算','日程预览','十进制计算'):return
    for i in s['deps']:
        model=j['steps'][i]
        if model.get('source')!='本机 AI' or not model.get('out'):continue
        draft=model['out'].split('\n依据：')[0].split('\n缺口：')[0]
        if s['who']==3:
            def dates(t):return re.findall(r'\d{4}-\d\d-\d\d \d\d:\d\d',t.replace('T',' '))
            if dates(draft)!=dates(out):model['conflict']='模型候选时段与日程工具不符，请以本地预览为准。'
        if s['who']==4 and s.get('calculation'):
            def nums(t):return re.findall(r'[+-]?\d+(?:\.\d+)?%?',t.replace('−','-').replace(',',''))
            data=s['calculation']
            a=nums(draft)
            b=nums(out.splitlines()[0])
            if not b:continue
            def same(x,y):
                return D(x.rstrip('%'))==D(y.rstrip('%')) and x.endswith('%')==y.endswith('%')
            if data['operation']=='收支':
                if not any(same(x,b[-1]) for x in a) or any(x.endswith('%') and x not in out for x in a):
                    model['conflict']='模型结余或比率未能与工具结果对应。'
            elif not a or not same(a[-1],b[-1]):
                model['conflict']='模型答案和工具复算结果不符，或缺少可核验的数值。'
