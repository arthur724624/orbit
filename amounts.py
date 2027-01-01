"""Identify expense relationships and keep clarification edits scoped to their source spans."""
import re
from decimal import Decimal as D

class Clarify(ValueError):
    def __init__(self,message,kind='',span=(),options=()):
        super().__init__(message)
        self.details=dict(kind=kind,span=list(span),options=list(options))

INCOME=r'收入|income|pendapatan'
COST=r'支出|开支|expenses?|spending|perbelanjaan'
CUT=r'[，。、；;,\n!?？]'
def bounds(t,m):
    a=max((i.end() for i in re.finditer(CUT,t[:m.start()])),default=0)
    right=re.search(CUT,t[m.end():])
    return a,m.end()+right.start() if right else len(t)

def relationship(t,m,extra_count):
    a,b=bounds(t,m)
    clause=t[a:b].strip().lower()
    tail=t[b:]
    if re.match(r'^[，,、]\s*(?:但|不过|实际)?(?:已含|已计入|已扣|已包含|未扣|未计入)(?![^，,、。；]*\d)',tail):
        clause+=re.split(CUT,tail[1:])[0]
    exceptions=re.findall(r'([\u4e00-\u9fff]{2,12}?)(?:这次)?(?:不要扣|不用扣|不应扣|别扣|不计入本次)',t)
    if extra_count>1 and any(x in clause for x in exceptions):return 'omit','用户明确不扣'
    if extra_count==1 and re.search(r'不要扣|不用扣|不应扣|别扣|不计入本次|do not deduct',t,re.I):
        return 'omit','用户明确不扣'
    if re.search('上限|目标|限额|ceiling|target|had belanja',clause):
        return 'limit','目标或限额'
    if re.search(r'不扣|不应计入|不要计入|不计入本次|不纳入|do not deduct',clause):
        return 'omit','用户明确排除'
    add=re.search(r'不含|不包含|没有包含|未包?含|未计入|没(?:有)?计入|未扣|还没扣|not included|excluded|belum termasuk|tidak termasuk',clause)
    included=re.search(r'已(?:经)?(?:包含|含|计入|扣除)|其中|(?<![不未])包含|(?<!not )included|(?<!belum )(?<!tidak )termasuk',clause)
    unknown=re.search(r'是否|不确定|可能|不清楚|unclear|not sure|tidak pasti',clause)
    if not unknown and not (included and add):
        if included:return 'included','已计入原支出'
        if re.search('退款|退回|refund|bayaran balik',clause):return 'refund','未计入的退款冲减支出'
        if add or re.search(r'另付|另外支付|额外|另加|新增|多付|extra|additional|tambahan',clause):
            return 'extra','另加未计入的费用'
    raise Clarify('请确认「'+clause+'」是否已包含在支出中？','relation',(a,b),('已包含','未包含，请扣掉','这次不要扣'))

def classify(t,chosen,meta,number):
    if len(set(re.findall(r'本月|上月|下月|明年|今年|去年|\d{1,2}月份?|\d{4}年|\d{4}[-/]\d{1,2}',t)))>1:
        raise Clarify('请指定同一期间的一组收支。')
    fields=[]
    for label in (INCOME,COST):
        hits=[m for m in chosen if re.search('(?:'+label+r')\s*(?:为|是|[:：=])?\s*$',t[:m.start()],re.I)]
        if len(hits)!=1:raise Clarify('请明确一组收入和支出数值及币种。')
        fields.append(hits[0])
    extras=[m for m in chosen if m not in fields]
    unit=next(((m['unit'] or '').upper().replace('MYR','RM') for m in fields if m['unit']),'')
    if not unit:unit=next(((m['unit'] or '').upper().replace('MYR','RM') for m in extras if m['unit']),'')
    items=[]
    for i,m in enumerate(fields+extras):
        if m['pct']:raise Clarify('金额与百分比不能混合，请提供实际金额。')
        if re.match(r'\s*[,，]\d',t[m.end():]):raise Clarify('金额分隔符有歧义，请确认千位与小数。')
        currency=(m['unit'] or unit).upper().replace('MYR','RM')
        if currency!=unit:
            raise Clarify('「'+m[0]+'」币种不同，请更正为 '+unit+' 金额，或提供明确折算后的同币种数值。','currency',m.span())
        rel,why=[('income','收入'),('base','原支出')][i] if i<2 else relationship(t,m,len(extras))
        value=number(m['n'])
        if i>=2 and value<0:raise Clarify('请用正数和明确的退款或扣款方向标记明细。')
        a,b=bounds(t,m)
        items.append(dict(raw=m[0],span=list(m.span()),value=str(value),unit=currency,
                          field='income' if i==0 else 'expense',relation=rel,reason=why,
                          included=rel in ('extra','refund','income','base'),context=t[a:b]))
    return items,unit

def totals(items):
    a,b=(D(m['value']) for m in items[:2])
    changes=sum((D(m['value'])*{'extra':1,'refund':-1}.get(m['relation'],0) for m in items[2:]),D(0))
    return a,b+changes

def correction(j,answer):
    """Keep the original immutable. The effective input is a versioned, localized edit."""
    details=j.get('clarify',{})
    t=j['text']
    if not details.get('kind'):return
    kind=details['kind']
    a,b=details['span']
    original=t[a:b]
    updated=None
    if kind=='comma':
        if re.search(r'千位|一个数|1个数|单个',answer):
            updated=original.replace(',','')
        elif re.search(r'分隔|多个|列表|分开|\d+个数|[二三四五六七八九十两]个数',answer):
            from quantities import count
            n=count(answer,'个数',None)
            if n and n!=original.count(',')+1:raise ValueError('项数与该段不符，请明确填写分隔后的列表')
            updated=original.replace(',','、')
    elif kind=='missing':
        hit=re.fullmatch(r'(?:补充|再加|还缺)?(?:第[一二三四五六七八九十\d]+个数)?(?:是|为|[:：])?\s*((?:RM|USD|MYR)?[+-]?\d+(?:\.\d+)?%?)',answer)
        if hit:updated=original+'、'+hit[1]
    elif kind=='relation':
        if re.search('不要扣|不扣|排除',answer):tag='不要扣'
        elif re.search('未含|未包含|没有|未计入|不含|扣掉|扣除',answer):tag='未计入'
        elif re.search('包含|已含|计入|其中',answer):tag='已包含'
        else:tag=None
        if tag:
            desc=re.sub('是否|尚未|不确定|不清楚|可能|已经|已|未|包含|计入|支出|不含|其中|另付|另加','',original)
            updated=tag+desc
    elif kind=='currency':
        hits=re.findall(r'(?:[A-Z]{2,3}|[$€¥])\s*[+-]?\d+(?:\.\d+)?',answer)
        if len(hits)==1:updated=hits[0]
    if updated is None:
        if re.search(r'收入|支出|平均|均值|中位数|求和|极差|income|expenses',answer,re.I):return answer
        raise ValueError('请按追问选项作答，或重新输入完整的计算请求。')
    return t[:a]+updated+t[b:]
