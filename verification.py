"""Second reading of original evidence. Does not import Nexus extraction or arithmetic."""
import hashlib
import json
import re
from decimal import Decimal as D, ROUND_HALF_UP,localcontext

VALUE=re.compile(r'(?P<currency>[A-Z]{3}|RM|[$€¥])?(?(currency)\s*)(?P<value>[-+]?\d+(?:,\d{3}(?!\d))*(?:\.\d+)?)(?P<percent>%?)')
PRICE={'extra':'另加未计入的费用','included':'已计入原支出','refund':'未计入的退款冲减支出',
       'limit':'目标或限额','omit':'用户明确不扣'}
REVIEWS=('独立复算','文件核验','固定版本复核')

def require(ok,why):
    if not ok:raise ValueError('Echo 复核冲突 · '+why)

def currency(m):
    return (m['currency'] or '').replace('MYR','RM')

def amount(m):
    return D(m['value'].replace(',',''))

def fmt(n):
    return format(n.quantize(D('.01'),rounding=ROUND_HALF_UP),'f')

def read(t):
    ignored=[x.span() for x in re.finditer(r'\d{4}[-/]\d\d?(?:[-/]\d\d?)?|\d\d?:\d\d|(?:第|[Qq]|题号|班级)\s*\d+|\d+\s*(?:年|月|页|章|班|题|节|季度|位|个数|个样本|个数据|项|次|名学生|人参加)',t)]
    return [m for m in VALUE.finditer(t) if not any(i<=m.start()<k for i,k in ignored)]

def context(t,m):
    left=re.split(r'[，,、;；。!?\n？]',t[:m.start()])[-1]
    right=re.split(r'[，,、;；。!?\n？]',t[m.end():])[0]
    return left+m[0]+right

def purpose(line,t,only):
    x=line.casefold()
    if not only:
        for part in re.split('[，,。；;、]',t):
            if re.search('不要扣|不应扣|不用扣|别扣|不计入本次',part):
                name=re.split('这次|不要扣|不应扣|不用扣|别扣|不计入本次',part)[0].strip()
                if name and name in line:return 'omit'
    if only and re.search(r'不要扣|不用扣|不应扣|别扣|不计入本次|do not deduct',t,re.I):return 'omit'
    if re.search('目标|限额|上限|target|ceiling|had belanja',x):return 'limit'
    if re.search('不扣|不要计入|不应计入|不计入本次|不纳入|do not deduct',x):return 'omit'
    require(not re.search('不确定|是否|可能|不清楚|unclear|not sure|tidak pasti',x),'费用归属不明确')
    if re.search('(?:已|已经)(?:含|包含|计入|扣除)|其中',x):return 'included'
    if re.search('退款|退回|refund|bayaran balik',x):return 'refund'
    if re.search(r'未(?:含|包含|扣|计入)|没(?:有)?(?:计入|包含)|不包?含|还没扣|excluded|not included|(?:belum|tidak) termasuk',x):return 'extra'
    if re.search('包含|included|termasuk',x):return 'included'
    if re.search(r'另付|另外支付|额外|另加|新增|多付|extra|additional|tambahan',x):return 'extra'
    raise ValueError('Echo 无法确认明细是否已计入支出')

def budget(t,found,data,out):
    core={}
    rest=[]
    for m in found:
        require(not m['percent'],'金额带百分号')
        tag=re.search(r'(收入|income|pendapatan|支出|开支|expenses?|spending|perbelanjaan)\s*[为是:：=]?\s*$',t[:m.start()],re.I)
        if not tag:rest.append(m);continue
        role='income' if tag[1].lower() in ('收入','income','pendapatan') else 'base'
        require(role not in core,'多组收支')
        core[role]=m
    require(len(core)==2,'缺收入或支出')
    inc,cost=core['income'],core['base']
    unit=next((currency(m) for m in found if currency(m)),'')
    require(data['unit']==unit and not data['percent'],'币种或单位')
    items=data['samples']
    require(len(items)==len(found),'原文笔数与选取笔数不一致')
    income=amount(inc)
    net=income-amount(cost)
    detail=[]
    for i,(m,item) in enumerate(zip([inc,cost]+rest,items)):
        label=context(t,m)
        rel=('income','base')[i] if i<2 else purpose(label,t,len(rest)==1)
        require((currency(m) or unit)==unit==item.get('unit'),'明细币种')
        require(item.get('field')==('income' if not i else 'expense') and item.get('relation')==rel,'明细归属')
        require(item.get('included')==(rel in ('base','income','extra','refund')),'是否参与')
        require(item['span']==list(m.span()) and item['raw']==m[0] and D(item['value'])==amount(m) and item['context']==label,'金额、位置或重复次数')
        if rel=='extra':net-=amount(m)
        if rel=='refund':net+=amount(m)
        if i>=2:
            why=PRICE[rel]
            if rel=='omit' and item['reason']=='用户明确排除':why=item['reason']
            detail.append(label+' · '+why)
    expense=income-net
    pct=fmt(net*100/income)+'%' if income else '未定义（收入为零）'
    obj=data.get('totals',{})
    require(all(D(obj.get(k,'NaN'))==n for k,n in [('income',income),('expense',expense),('balance',net)])
            and obj.get('rate')==pct and obj.get('rounding')=='ROUND_HALF_UP','结果字段、分母或舍入')
    c=unit or '（未注明币种）'
    lines=[f'收入 {c}{fmt(income)} − 总支出 {c}{fmt(expense)} = 结余 {c}{fmt(net)}',
           f'储蓄率 = 结余 ÷ 收入 × 100% = {pct}',f'原支出 {c}{fmt(amount(cost))}',*detail,
           '显示保留两位，ROUND_HALF_UP；计算使用原值。']
    require(out.splitlines()==lines,'收支展示字段与独立计算不一致')
    return income,expense,net,pct

def statistics(t,found,data,out):
    op=data['operation']
    for pattern,expected in [(r'平均值|平均数|均值|平均访客|平均每|\b(?:average|purata|mean)\b',('平均值','平均数')),
                             ('中位数',('中位数',)),('极差',('极差',)),('求和|求总和|总页数',('求和',)),
                             ('百分点',('百分点',)),('增长率|增长百分之几',('增长率',))]:
        if re.search(pattern,t,re.I):require(op in expected,'运算类型不符')
    rows=data['samples']
    target=re.search(r'([A-Za-z])\s*组(?:的)?\s*(?:平均|均值|中位|极差|求和)',t)
    if target:
        groups=list(re.finditer(r'([a-zA-Z])\s*组\s*[:：]?\s*(?=[-+\dA-Z])',t))
        spans=[(m.end(),groups[i+1].start() if i+1<len(groups) else len(t)) for i,m in enumerate(groups) if m[1].upper()==target[1].upper()]
        require(len(spans)==1,'无法确认分组')
        found=[x for x in found if spans[0][0]<=x.start()<spans[0][1]]
    if (op=='比例' and '份通过' in t) or (op=='均摊' and found and t[found[0].end():].startswith('人')):
        found.reverse()
    size=re.search(r'(\d+|[一二三四五六七八九十两]+)\s*(?:个数|个样本|项数据|个数据)',t)
    if size:
        from quantities import cn
        n=cn(size[1])
        if n>len(found):
            spans=[]
            for m in found:
                if re.fullmatch(r'[+-]?\d+(?:,\d+)+',m[0]):
                    spans.extend(VALUE.fullmatch(t,m.start()+part.start(),m.start()+part.end()) for part in re.finditer(r'[+-]?\d+',m[0]))
                else:spans.append(m)
            found=spans
        require(len(found)==n,'指定项数有误')
    elif len(found)==1 and re.fullmatch(r'[+-]?\d+(?:,\d+)+',found[0][0]):
        raise ValueError('Echo 无法确认列表分隔符')
    require(len(rows)==len(found)>0,'数量不符')
    values=[]
    for m,r in zip(found,rows):
        require(r['raw']==m[0] and r['span']==list(m.span()) and D(r['value'])==amount(m),'位置、原文或数值不符')
        require((currency(m) or data['unit'])==data['unit'] and bool(m['percent'])==data['percent'],'数值单位不符')
        values.append(amount(m))
    n=len(values)
    ordered=sorted(values)
    if op in ('减少量','均摊','比例','乘积'):
        require(len(values) in (2,3),'算式输入数量')
        a,b=values[:2]
        symbol='%' if data['percent'] else ''
        if op=='减少量':x,formula=a-b,f'{a} − {b}'
        elif op in ('均摊','比例'):
            if not b:
                require(out=='未定义（分母为零）','未标明零分母')
                return
            x=a/b
            formula=f'{a} ÷ {b}'
            if op=='比例':x*=100;symbol='%';formula+=' × 100%'
        else:
            x,formula=a*b,f'{a} × {b}'
            if n==3:x-=values[2];formula+=' − '+str(values[2])
        require(out.splitlines()==[op+' = '+data['unit']+fmt(x)+symbol,
                    formula+f'。共 {n} 项，显示采用 ROUND_HALF_UP。','输入 '+'、'.join(m[0] for m in found)],'公式或结果不符')
        return
    if op in ('年计','月均','增长率','百分点'):
        a=values[0]
        c=data['unit']
        if op=='年计':expected=f'{c}{fmt(a)}/月 × 12 = {c}{fmt(a*12)}/年'
        elif op=='月均':expected=f'{c}{fmt(a)}/年 ÷ 12 = {c}{fmt(a/12)}/月'
        else:
            require(n==2,'比率需要两个数')
            b=values[1]
            if op=='百分点':expected=f'变化 = {b} − {a} = {fmt(b-a)} 个百分点'
            else:expected='增长率 = (期末 − 期初) ÷ 期初 × 100% = '+(f'({b} − {a}) ÷ {a} × 100% = {fmt((b-a)*100/a)}%' if a else '未定义（基数为零）')
        require(out==expected,'折算单位、方向或百分比不符')
        return
    if op=='中位数':x=(ordered[n//2]+ordered[(n-1)//2])/2;formula='升序排列后取中间值，偶数项取中间两项平均'
    elif op=='求和':x=sum(values);formula=' + '.join(map(str,values))
    elif op=='极差':x=ordered[-1]-ordered[0];formula=f'{ordered[-1]} − {ordered[0]}'
    elif op in ('平均数','平均值'):x=sum(values)/n;formula=f'{sum(values)} ÷ {n}'
    else:raise ValueError('Echo 暂未独立核对该运算，请人工复算')
    require(out.splitlines()==[op+' = '+data['unit']+fmt(x)+('%' if data['percent'] else ''),
            formula+f'。共 {n} 项，显示采用 ROUND_HALF_UP。','输入 '+'、'.join(m[0] for m in found)],'统计展示值、公式或样本不符')

def simple_interest(t,data,out):
    from quantities import cn
    principal=re.search(r'本金\s*[是为:：]?\s*((?:[A-Z]{2,3}|[$¥€])?\s*[\d,]+(?:\.\d+)?)',t)
    annual=re.search(r'年(?:利率|息|单利率?)\s*[是为:：]?\s*([+-]?\d+(?:\.\d+)?)%',t)
    term=re.search(r'(\d+(?:\.\d+)?|半|[一二三四五六七八九十两]+)\s*年',t)
    require(principal and annual and term,'单利缺少明确的本金、利率或年数')
    p=VALUE.fullmatch(principal[1].strip())
    require(p and currency(p)==data['unit'],'单利币种')
    a,b=amount(p),D(annual[1])
    years=D('0.5') if term[1]=='半' else D(term[1]) if term[1][0].isdigit() else D(cn(term[1]))
    require([D(row['value']) for row in data['samples']]==[a,b,years],'单利取值')
    for row,original in zip(data['samples'],(principal[1].strip(),annual[1]+'%',term[0])):
        require(t[slice(*row['span'])]==row['raw']==original,'单利来源')
    c=currency(p)
    require(out==f'单利利息 = {c}{fmt(a*(b/100)*years)}\n本金 {c}{a} × 年利率 {b}% × {years} 年，仅计算利息。','单利展示')

def audit(j,base):
    t=j['text']
    require(base.get('end') is not None and base.get('input')==j['version'] and base['who']==4 and base['source']=='工具','前置步骤版本或来源不符')
    require(t==j['contract']['goal'],'当前输入与版本不一致')
    data=base['calculation']
    with localcontext() as ctx:
        ctx.prec=50
        if data['operation']=='单利':return simple_interest(t,data,base['out'])
        found=read(t)
        if data['operation']=='收支':return budget(t,found,data,base['out'])
        statistics(t,found,data,base['out'])

def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def checked(j,s,report):
    # Only the verifier that actually read the inputs may bind its report.
    s['checked']=digest([s['id'],j['version'],j['text'],report])
    return report

def assert_checked(j,s,report):
    if s['stage'] in REVIEWS:
        require(s.get('checked')==digest([s['id'],j['version'],j['text'],report]),'缺少与报告匹配的复算证据')

def receipt(j,s):
    files=[(f['id'],f['version'],f['sha']) for f in j['files'] if not f.get('old') and not f.get('stale')]
    return dict(version=j['version'],scope=s['stage'],step=s['id'],
                inputs=digest([j.get(k) for k in ('project','original','text','clarifications','inputs','clock')]),
                files=digest(files),results=digest([(x['id'],x.get('input'),x.get('out'),x.get('calculation')) for x in j['steps'][:j['steps'].index(s)+1]]))

def valid(j,s):
    return (s.get('receipt') and s.get('checked')==digest([s['id'],j['version'],j['text'],s.get('out')]) and s.get('who')==6 and s.get('source')=='工具' and
            s.get('input')==j['version'] and s.get('end') is not None and s.get('out') and not s.get('error')
            and receipt(j,s)==s['receipt'])

def summary(j,s):
    require(valid(j,s) and s['stage']=='独立复算','没有本轮有效复核证据')
    failed=any(x.get('conflict') for x in j['steps']) or 'deferred' in j
    return ('模型意见未通过核对，仅提供工具复算结果。\n' if failed else 'Echo 已复核\n')+s['out']
