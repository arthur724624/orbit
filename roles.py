import re, json, html
from workers import NAMES, TOOLS, step, money, rate, number
from sources import ledger, weekly, data_files, evidence
from calendar_tool import preview

def plan(text):
    rules=[(2,'资料|来源|出处|research|source|文献'),(4,'预算|excel|统计|数据|收支|收入|budget|xlsx|中位数|平均值|平均数|极差|增长率|百分点'),
           (1,'周次|软件|源码|课表|代码|应用|开发|filter'),(5,'汇报|ppt|幻灯|slides?|演示'),(3,'提醒|日程|待办|schedule')]
    from quantities import operation
    roles=[i for i,r in rules if re.search(r,text,re.I)]
    if operation(text) and 4 not in roles:roles.append(4)
    if re.search('不要.*(日历|提醒|日程)',text) and 3 in roles:roles.remove(3)
    actions=[step(i,deps=[roles.index(4)] if i==5 and 4 in roles else []) for i in roles]
    if re.search('讲稿|word|script',text,re.I):actions.append(step(0,'英文讲稿',[i for i,x in enumerate(actions) if x['who'] in (2,4)]))
    if len(actions)>1 or re.search('复核|审查|review|Echo.{0,5}检查',text,re.I):actions.append(step(6,deps=range(len(actions))))
    return actions

def assignment(j):
    actions=plan(j['text'])
    if not actions or (len(actions)==1 and actions[0]['who']==2 and not j['sources'] and len(j['text'])<6):raise ValueError('请明确预期成果，例如数据表、汇报、课表、日程或资料检索')
    return '目标与限制：'+j['text']+'\n'+'\n'.join(f"{i+1}. {NAMES[s['who']]} · {s['stage']} ← "+(', '.join(str(v+1) for v in s['deps']) or '输入资料') for i,s in enumerate(actions))

def schedule_project(files):
    rows,n=weekly(files)
    code="""'use strict';
const courses = """+json.dumps(rows,ensure_ascii=False)+""";
function filter(week) {
  return courses.filter(row => String(row.week) === String(week));
}
if(typeof module !== 'undefined') module.exports = filter;
if(typeof document !== 'undefined'){
 const week=document.querySelector('input'), list=document.querySelector('ul');
 function refresh(){
   list.replaceChildren();
   const rows=filter(week.value);
   if(!rows.length)list.textContent='No classes';
   for(const row of rows){
     const li=document.createElement('li');
     li.textContent=[row.day,row.start+' - '+row.end,row.course].join(' · ');
     list.append(li);
   }
 }
 week.oninput=refresh;
 refresh();
}
"""
    counts={r['week']:sum(v['week']==r['week'] for v in rows) for r in rows}
    tests="const filter=require('./filter.js'), assert=require('node:assert/strict');\n"+''.join(
        f"assert.equal(filter({json.dumps(w)}).length,{count});\n" for w,count in counts.items())
    empty=next(i for i in range(1,len(counts)+2) if str(i) not in counts)
    tests+=f'assert.deepEqual(filter({empty}),[]);\n'
    index='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Weekly classes</title><link rel="stylesheet" href="style.css">
<main><h1>Weekly classes</h1><label>Week <input type="number" min="1" value="1"></label>
<ul aria-live="polite"></ul></main><script src="filter.js"></script></html>'''
    return {'index.html':index,'filter.js':code,'test.cjs':tests,
            'style.css':'body{font:18px/1.6 system-ui;background:#102037;color:#feffff}main{max-width:36em;margin:8vh auto;padding:1em}input{font:inherit;width:5em}li{margin:12px 0;color:#8afbe2}',
            'README.md':'Open index.html locally. Change Week with the arrow keys. Exact duplicate rows are removed. Run node test.cjs in an isolated environment.'},f'{len(rows)} 条课程，去除 {n} 条重复。分周条数 {counts}。第 {empty} 周无结果。'

def slide_count(text):
    from quantities import count
    n=count(text.splitlines()[0],'页|slides?',5)
    if not 3<=n<=12:raise ValueError('支持 3 到 12 页')
    return n

def outline(j):
    if not j['sources']:raise ValueError('需要可引用的本地资料')
    n=slide_count(j['text'])
    if data_files(j['sources']):
        b=ledger(j['sources'])
        return f"{n} 页 · {b['name']} · {len(b['rows'])} months\n"+b['summary']
    return f'{n} 页 · '+evidence(j['sources'],j['text'])

def audit(j):
    files=j['sources']
    drafts=[f for f in files if f.get('draft')]
    if not drafts:raise ValueError('请将要检查的文件标记为草稿，并选择独立原始资料')
    refs=[f for f in files if not f.get('draft')]
    if not refs:raise ValueError('缺少独立原始资料')
    b=ledger(refs) if data_files(refs) else None
    issues=[]
    checked=[]
    for draft in drafts:
        for i,line in enumerate(draft['text'].splitlines(),1):
            loc=f"{draft['name']} L{i} · {line[:150]}"
            def issue(reason):
                issues.append(dict(location=loc,reason=reason,owner='作者',status='待改',
                    draft=draft.get('sha'),references=[f.get('sha') for f in refs],
                    impact='可能改变结论或误导读者，修订后需重新核实'))
            if b:
                for unit in re.findall(r'\b([A-Z]{2,3})(?=\s*\d)',line):
                    if unit not in (b['unit'],'MYR' if b['unit']=='RM' else b['unit']):issue(f"币种冲突，应使用 {b['unit']}，见 {b['name']} 表头")
                for citation in re.findall(r'\[(\d+)\]',line):
                    if 1<=int(citation)<=len(refs) and re.search(r'\d{2,}',line):
                        src=refs[int(citation)-1]
                        if src['name']!=b['name'] and not all(v in src['text'] for v in re.findall(r'\d{3,}',line.replace(',',''))):
                            issue('引文未支持数字，请核对 '+b['name'])
                for raw in re.findall(re.escape(b['unit'])+r'\s*([+-]?\d[\d,]*(?:\.\d+)?)',line,re.I):
                    v=number(raw.rstrip(','))
                    if re.search('total|quarter|季度|合计',line,re.I):
                        a,c=b['a'],b['b']
                        expected=c if re.search('expense|支出',line,re.I) else a if re.search('income|收入',line,re.I) else a-c
                        if v!=expected:issue(f"总额应为 {b['unit']}{money(expected)}，见 {b['name']} 第 2–{len(b['rows'])+1} 行")
                        else:checked.append('通过 · '+loc+' · 合计一致')
                    else:
                        import calendar
                        candidates=[(k,m,x,z) for k,(m,x,z) in enumerate(b['rows'],2)
                                    if m in line or re.search(r'\b'+calendar.month_name[int(m[-2:])]+r'\b',line,re.I)]
                        if len(candidates)==1:
                            k,month,x,z=candidates[0]
                            field=1 if re.search('income|收入',line,re.I) else 2 if re.search('expense|支出',line,re.I) else 3 if re.search('balance|结余',line,re.I) else None
                            if field:
                                value={1:x,2:z,3:x-z}[field]
                                cell=(b['loc'][field]+str(k) if field<3 else b['loc'][1]+str(k)+'−'+b['loc'][2]+str(k))
                                proof=f"{month} 月度 {b['unit']}{money(value)}，见 {b['name']} {cell}"
                                if v!=value:issue('月数据有误，请改为 '+proof)
                                else:checked.append('通过 · 月金额 · '+proof)
                        elif not any(v in (x,y,x-y) for _,x,y in b['rows']):issue('月数据未匹配，请检查 '+b['name'])
                if re.search(r'annual|yearly|per year|年度|每年',line,re.I):issue('年度单位错误，来源 '+b['name']+' 的 month 列为每月，请改成月度。')
                if re.search('储蓄率|savings rate',line,re.I) and '百分点' in line and not re.search('变化|升|下降|change',line,re.I):
                    issue('百分点是比率之差，单个储蓄率应以百分比表示。')
                for pct in re.findall(r'\d+(?:\.\d+)?%',line):
                    if pct not in [rate(x,y) for _,x,y in b['rows']]+[rate(b['a'],b['b'])]:issue('比率不符，请按同期结余 / 收入计算')
            if re.search(r'\bbecause\b|\bcaused\b|due to|因为|导致|由于',line,re.I) and not any(line in f['text'] for f in refs):
                issue('因果推断证据不足，请删除原因或补充直接证据。')
            for citation in re.findall(r'\[(\d+)\]',line):
                if not 1<=int(citation)<=len(refs):issue('引文无对应来源，请补充正文和位置。')
    j['issues']=issues
    j['status']='partial' if issues or not checked else 'done'
    return '\n'.join([f"{x['status']} · {x['location']}\n{x['reason']} · {x['impact']}" for x in issues]+checked+['其余语义证据不足，需人工核对。'])

def run(q,j,s):
    text,files,who=j['text'],j['sources'],s['who']
    if who==0:return assignment(j)
    if who==1:
        project,summary=schedule_project(files)
        return summary+'\n'+project['filter.js']
    if who==2:
        result=evidence(files,text)
        if '潜在冲突' in result or '证据不足' in result:s['conflict']=result.splitlines()[0]
        s['references']=[dict(project=j['project'],version=j['version'],name=f['name'],sha=f.get('sha')) for f in files if not f.get('draft')]
        return result
    if who==3:return preview(q,j)
    if who==4:
        from workers import calculate
        if s.get('selection'):
            from sources import select_values
            from quantities import compute
            d=s['calculation']=select_values(files,text)
            return compute(d)+f"\n{d['source']} · {d['column']} 列，行 {d['rows']}（含表头）"
        if data_files(files):return ledger(files)['summary']
        from quantities import parse,compute
        s['calculation']=parse(text)
        return compute(s['calculation'])
    if who==5:return outline(j)
    return audit(j)
