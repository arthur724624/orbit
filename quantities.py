"""Extract spans before computing. Never interpret input as executable code."""
import re
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
from fractions import Fraction
from statistics import median

TOKEN=re.compile(r'(?<![0-9.])(?P<unit>MYR|RM|[A-Z]{3}|[$€¥])?(?(unit)\s*)(?P<n>[+-]?(?:\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?:\.\d+)?)(?P<pct>%?)')
SEPARATOR=re.compile(r'(?:\s*[,，、;；|]\s*|\s+)')
OPS={'中位数':'中位数','平均数':'平均数','平均值':'平均值','均值':'平均值','极差':'极差',
     '个百分点':'百分点','增长率':'增长率','增长百分之几':'增长率','平均访客':'平均数',
     '平均每':'平均数','均摊':'均摊','平摊':'均摊','减少数量':'减少量','减少量':'减少量'}
CH='零一二三四五六七八九十两'
from amounts import Clarify, INCOME, COST, classify, totals

def cn(s):
    if s.isdigit():return int(s)
    s=s.replace('两','二')
    if '十' in s:
        pre,post=s.split('十',1)
        return (CH.index(pre) if pre else 1)*10+CH.index(post)
    return CH.index(s)

def count(text,key,default):
    hits=re.findall(r'(\d+|[一二三四五六七八九十两]{1,3})\s*(?:'+key+')',text,re.I)
    return cn(hits[-1]) if hits else default

def money(x):
    return str(x.quantize(D('.01'),rounding=ROUND_HALF_UP))

def rate(a,b):
    return money((a-b)*100/a)+'%' if a else '未定义（收入为零）'

def number(value):
    s=str(value).strip()
    if s.startswith('='):raise ValueError('检测到未重算公式，请提供明确的单元格数值')
    if not re.fullmatch(r'[+-]?(?:\d{1,15}|\d{1,3}(?:,\d{3}){1,4})(?:\.\d{1,8})?',s):
        raise ValueError('金额缺失或格式错误，不能当作零')
    return D(s.replace(',',''))

def operation(t):
    if re.search(r'不(?:要|用|必)计算|解释|什么区别|是什么|区别是|含义|定义是什么',t):return
    if '单利' in t:return '单利'
    if re.search(INCOME,t,re.I) and re.search(COST,t,re.I):return '收支'
    if re.search(r'\b(?:average|mean|purata)\b',t,re.I):return '平均值'
    if re.search(r'/year|年费|每年|年度',t,re.I) and re.search('每月|月均|月费',t):return '月均'
    ops=set(v for k,v in OPS.items() if k in t)
    if len(ops)>1:return '多种运算'
    if ops:return ops.pop()
    if re.search(r'储蓄率|通过率',t) and re.search(r'储蓄\s*\d|份通过',t):return '比例'
    if re.search(r'每[套张层台件箱瓶个].{0,10}\d',t) and re.search('总|剩余|产量',t):return '乘积'
    if re.search(r'每月\s*\d',t) and re.search('全年|每年',t):return '年计'
    if re.search('剩余|可用数量',t) and re.search('取走|报废|减去',t):return '减少量'
    if re.search('总页数|求和|求总和',t):return '求和'

def interest(t):
    # Require a principal, an annual rate and a single explicit year count.
    if re.search('月利率|月单利|复利|每月|每季|月息|计息日',t):
        raise Clarify('只支持按明确年利率计算单利，请核实计息口径。')
    principal=list(re.finditer(r'本金\s*(?:为|是|[:：])?\s*',t))
    rates=list(re.finditer(r'(?:年单利(?:率)?|年利率|年息)\s*(?:为|是|[:：])?\s*',t))
    periods=[m for m in re.finditer(r'(?<![\d.])(\d{1,2}(?:\.\d+)?|半|[一二三四五六七八九十两]{1,3})\s*年',t)]
    if len(principal)!=1 or len(rates)!=1 or len(periods)!=1:
        raise Clarify('请明确一个本金、年单利百分比和存期年数。')
    a=TOKEN.match(t,principal[0].end())
    b=TOKEN.match(t,rates[0].end())
    period=periods[0]
    if not a or not b or a['pct'] or b['unit'] or not b['pct'] or number(a['n'])<0:
        raise Clarify('请使用非负本金和明确标记 % 的年单利率。')
    duration=period[1]
    years=D('0.5') if duration=='半' else D(duration) if duration[0].isdigit() else D(cn(duration))
    if not years or re.search(r'\d+\s*(?:个月|月|天|日)',t):
        raise Clarify('请将期限换算为唯一的年数。')
    chosen=[dict(raw=m[0],value=str(number(m['n'])),span=list(m.span())) for m in (a,b)]
    chosen.append(dict(raw=period[0],value=str(years),span=list(period.span())))
    if any(not any(u['span'][0]<=v.start()<u['span'][1] for u in chosen) for v in TOKEN.finditer(t)):
        raise Clarify('输入有其他数字，请只提供本金、年单利率和年数。')
    return dict(operation='单利',samples=chosen,unit=a['unit'] or '',percent=False,excluded=[])

def parse(t):
    op=operation(t)
    if op=='单利':return interest(t)
    if not op:raise ValueError('请提供明确的运算类型与数值')
    if op=='多种运算':raise Clarify('请指定本次要计算的指标。')
    tokens=list(TOKEN.finditer(t))
    if len(tokens)>500:raise Clarify('输入过长，请上传表格并选择范围')
    dates=[m.span() for m in re.finditer(r'\d{4}[-/]\d{1,2}(?:[-/]\d{1,2})?|\d{1,2}:\d{2}',t)]
    def meta(m):
        pre=t[:m.start()].rstrip()
        post=t[m.end():].lstrip()
        if any(i<=m.start()<j for i,j in dates):return '日期或时间'
        if re.search(r'第$|[Qq]$|题号$|班级$',pre) or re.match(r'页|章|班|年级|题|节|季度|年|月份|月\b|[Qq]\d',post):return '日期或编号'
        if re.match(r'个(?:数|数据|样本)|项|次|名学生|人参加',post):return '样本说明'
        if re.match(r'位(?:小数)?',post):return '精度'
    selected=[m for m in tokens if not meta(m)]
    if op=='收支':
        items,unit=classify(t,selected,meta,number)
        excluded=[dict(raw=m[0],span=list(m.span()),reason=meta(m)) for m in tokens if meta(m)]
        return dict(operation=op,samples=items,excluded=excluded,unit=unit,percent=False)
    elif op in ('中位数','平均值','平均数','极差','求和'):
        groups=[]
        for m in selected:
            if not groups or not SEPARATOR.fullmatch(t[groups[-1][-1].end():m.start()]):groups.append([])
            groups[-1].append(m)
        if re.search(r'[,，、；;]\s*(?:缺失|空值|N/A|null)?\s*[,，、；;]',t,re.I):raise Clarify('列表有缺失项，请补充样本。')
        if len(groups)>1:
            labels=[]
            for group in groups:
                tag=re.search(r'([a-zA-Z])\s*组\s*[:：]?\s*$',t[:group[0].start()])
                labels.append(tag[1].upper() if tag else None)
            target=re.search(r'([a-zA-Z])\s*组(?:的)?\s*(?:平均|均值|中位|极差|求和)',t)
            if target and labels.count(target[1].upper())==1:selected=groups[labels.index(target[1].upper())]
            elif not re.search('合并|合在一起',t):raise Clarify('有多组数据，请指定哪组，或说明合并计算。')
        expected=count(t,'个数|个样本|项数据|个数据',None)
        grouped=[m for m in selected if ',' in m['n'] and '.' not in m['n'] and not m['unit'] and not m['pct']]
        expanded=len(selected)+sum(m['n'].count(',') for m in grouped)
        if grouped and expected==expanded:
            pieces=[]
            for m in selected:
                if m not in grouped:pieces.append(m);continue
                for x in re.finditer(r'[+-]?\d+',m[0]):
                    pieces.append(TOKEN.fullmatch(t,m.start()+x.start(),m.start()+x.end()))
            selected=pieces
            if len(selected)>500:raise Clarify('样本超过 500 项，请上传表格。')
        elif grouped and ((not expected and len(selected)==1) or (expected and len(selected)<expected<=expanded)):
            m=grouped[0]
            raise Clarify('「'+m[0]+'」是一个带千位符的数，还是逗号分隔的多个数？','comma',m.span(),('一个数，逗号是千位符','多个数，逗号分隔'))
        if expected and expected!=len(selected):
            delta=expected-len(selected)
            if delta>0 and selected:raise Clarify(f'已找到 {len(selected)} 项，缺 {delta} 项，请补充数值。','missing',selected[-1].span())
            raise Clarify(f'已找到 {len(selected)} 项，'+('缺' if delta>0 else '多出')+f' {abs(delta)} 项，请补充完整列表。')
        if not selected:raise Clarify('请提供需要计算的数字列表。')
    else:
        n={'月均':1,'年计':1,'乘积':3 if re.search('送出|减去',t) else 2}.get(op,2)
        if len(selected)!=n:raise Clarify(f'请明确给出 {n} 个参与计算的数值。')
        if op=='比例' and '份通过' in t:selected.reverse()
        if op=='均摊' and re.match('人',t[selected[0].end():]):selected.reverse()
    units={m['unit'].replace('MYR','RM') for m in selected if m['unit']}
    pct={bool(m['pct']) for m in selected}
    if len(units)>1:raise Clarify('不同币种请先统一币种。')
    if len(pct)>1 or (True in pct and (units or op in ('收支','月均','年计'))) or (op=='百分点' and False in pct):
        raise Clarify('请核对百分比和金额的单位。')
    items=[dict(raw=m[0],value=str(number(m['n'])),span=list(m.span()),unit=m['unit'] or m['pct'],field='sample',included=True,reason='参与'+op) for m in selected]
    excluded=[dict(raw=m[0],span=list(m.span()),reason=meta(m) or '未选分组或字段') for m in tokens if not any(m.start()<=v.start()<m.end() for v in selected)]
    return dict(operation=op,samples=items,excluded=excluded,unit=next(iter(units),''),percent=True in pct)

def compute(data):
    x=[D(m['value']) for m in data['samples']]
    op,c=data['operation'],data['unit']
    a=x[0]
    b=x[1] if len(x)>1 else None
    suffix='%' if data['percent'] else ''
    if op=='收支':
        c=c or '（未注明币种）'
        a,b=totals(data['samples'])
        data['totals']=dict(income=str(a),expense=str(b),balance=str(a-b),rate=rate(a,b),rounding='ROUND_HALF_UP')
        detail=[m['context']+' · '+m['reason'] for m in data['samples'][2:]]
        return (f'收入 {c}{money(a)} − 总支出 {c}{money(b)} = 结余 {c}{money(a-b)}\n'
                f'储蓄率 = 结余 ÷ 收入 × 100% = {rate(a,b)}\n原支出 {c}{money(x[1])}\n'
                +''.join(line+'\n' for line in detail)+'显示保留两位，ROUND_HALF_UP；计算使用原值。')
    if op=='单利':
        return f'单利利息 = {c}{money(a*b*x[2]/100)}\n本金 {c}{a} × 年利率 {b}% × {x[2]} 年，仅计算利息。'
    if op=='百分点':return f'变化 = {b} − {a} = {money(b-a)} 个百分点'
    if op=='增长率':return '增长率 = (期末 − 期初) ÷ 期初 × 100% = '+(f'({b} − {a}) ÷ {a} × 100% = {money(100*(b-a)/a)}%' if a else '未定义（基数为零）')
    if op=='月均':return f'{c}{money(a)}/年 ÷ 12 = {c}{money(a/12)}/月'
    if op=='年计':return f'{c}{money(a)}/月 × 12 = {c}{money(a*12)}/年'
    n=len(x)
    if op=='中位数':value,formula=median(x),'升序排列后取中间值，偶数项取中间两项平均'
    elif op=='极差':value,formula=max(x)-min(x),f'{max(x)} − {min(x)}'
    elif op=='求和':value,formula=sum(x),' + '.join(map(str,x))
    elif op=='减少量':value,formula=a-b,f'{a} − {b}'
    elif op in ('均摊','比例'):
        if not b:return '未定义（分母为零）'
        value,formula=a/b,f'{a} ÷ {b}'
        if op=='比例':value,suffix,formula=value*100,'%',formula+' × 100%'
    elif op=='乘积':
        value,formula=a*b,f'{a} × {b}'
        if n==3:value-=x[2];formula+=' − '+str(x[2])
    else:value,formula=sum(x)/n,f'{sum(x)} ÷ {n}'
    return f'{op} = {c}{money(value)}{suffix}\n{formula}。共 {n} 项，显示采用 ROUND_HALF_UP。\n输入 '+'、'.join(s['raw'] for s in data['samples'])

def calculate(text):
    with localcontext() as ctx:
        ctx.prec=50
        return compute(parse(text))

def statistic(text):
    if operation(text) not in (None,'收支'):return calculate(text)