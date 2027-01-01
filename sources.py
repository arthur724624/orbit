"""Extract explicit, bounded uploads. Never resolve links inside an attachment."""
import base64, csv, hashlib, io, re, zipfile
from pathlib import Path
from workers import number, money, rate
from decimal import Decimal as D

def read_one(item):
    name=item['name']
    if not isinstance(name,str) or len(name)>160 or re.search(r'[/\\:\x00-\x1f]',name):
        raise ValueError('文件名无效')
    ext=Path(name).suffix.lower()
    if ext not in ('.txt','.md','.csv','.pdf','.docx','.xlsx','.pptx'):
        raise ValueError('不支持此文件类型')
    data=base64.b64decode(item['data'],validate=True)
    if not 0<len(data)<=6*1024**2: raise ValueError(name+' 为空或超过 6 MiB')
    stream=io.BytesIO(data)
    notes=[]
    if ext in ('.docx','.xlsx','.pptx'):
        if data.startswith(b'\xd0\xcf'):raise ValueError('可能加密或为旧版 Office 格式')
        with zipfile.ZipFile(stream) as z:
            if len(z.infolist())>1500 or sum(e.file_size for e in z.infolist())>32*1024**2:
                raise ValueError('解压后文件过大')
            if any(e.flag_bits&1 for e in z.infolist()): raise ValueError('文件已加密')
        notes.append('不读图片、嵌入对象或批注')
    if ext=='.pdf':
        from pypdf import PdfReader
        pdf=PdfReader(stream)
        if pdf.is_encrypted: raise ValueError('PDF 已加密')
        if len(pdf.pages)>100: raise ValueError('PDF 超过 100 页')
        lines=[]
        for i,page in enumerate(pdf.pages,1):
            line=(page.extract_text() or '').strip()
            if not line: notes.append(f'p.{i} 无文字层，可能是扫描页')
            lines.append(f'p.{i} '+' '.join(line.splitlines()) if line else '')
        text='\n'.join(lines)
    elif ext=='.docx':
        from docx import Document
        doc=Document(stream)
        text='\n'.join([p.text for p in doc.paragraphs]+[' | '.join(c.text for c in r.cells) for t in doc.tables for r in t.rows])
        notes.append('正文段落后列出表格，跳过页眉页脚')
    elif ext=='.pptx':
        from pptx import Presentation
        slides=Presentation(stream).slides
        text='\n'.join(f'p.{i} '+' '.join(s.text.replace('\n',' ') for s in slide.shapes if s.has_text_frame) for i,slide in enumerate(slides,1))
        notes.append('只读幻灯片文本框')
    elif ext=='.xlsx':
        import openpyxl
        wb=openpyxl.load_workbook(stream,read_only=True,keep_links=False)
        try:
            sheet=wb.active
            if (sheet.max_row or 0)>5001 or (sheet.max_column or 0)>100: raise ValueError('表格过大')
            out=io.StringIO()
            writer=csv.writer(out)
            for i,row in enumerate(sheet.values):
                if i>5000 or len(row)>100: raise ValueError('表格过大')
                writer.writerow(row)
            text=out.getvalue()
            notes.append('仅读取活动表 '+sheet.title+'，公式不执行')
        finally: wb.close()
    else:
        text=data.decode('utf-8-sig')
    if not text.strip() or '\0' in text: raise ValueError('没有可读正文。'+' '.join(notes))
    if len(text)>150000: raise ValueError('正文超过 15 万字符，请拆分')
    return dict(name=name,text=text,draft=item.get('draft') is True,sha=hashlib.sha256(data).hexdigest(),
                scope=f'提取 L1–{len(text.splitlines())} · {len(text)} 字符。'+'。'.join(notes))

def read_files(d):
    files=d.get('uploads',[])
    if not isinstance(files,list) or len(files)>8: raise ValueError('每次最多 8 份文件')
    try:
        return [read_one(f) for f in files]
    except UnicodeDecodeError: raise ValueError('文本请保存为 UTF-8')
    except ValueError: raise
    except Exception as e: raise ValueError('资料损坏、已加密或格式不匹配：'+type(e).__name__)

def data_files(files):
    return [f for f in files if not f.get('draft') and f['name'].lower().endswith(('.csv','.xlsx'))]

def table(f):
    reader=csv.DictReader(io.StringIO(f['text']))
    cols=[c.lower().strip() for c in reader.fieldnames or []]
    if len(set(cols))!=len(cols) or not cols:raise ValueError('表头为空或重复')
    reader.fieldnames=cols
    rows=list(reader)
    if not rows or len(rows)>5000:raise ValueError('需要 1–5000 行数据')
    if any(None in r or None in r.values() for r in rows):raise ValueError('列数不一致，请检查分隔符')
    return rows

def ledger(files):
    items=data_files(files)
    if len(items)!=1: raise ValueError('请选择一份收支 CSV 或 XLSX')
    f=items[0]
    rows=table(f)
    cols=list(rows[0])
    def find(prefix):
        keys=[c for c in cols if c.split('_')[0] in prefix]
        if len(keys)!=1: raise ValueError('需有 month、income_币种、expenses_币种 列')
        return keys[0]
    x,y=find(['income','收入']),find(['expense','expenses','支出'])
    m=find(['month','月份'])
    units=[c.partition('_')[2].upper().replace('MYR','RM') for c in [x,y]]
    if units[0]!=units[1] or not re.fullmatch('[A-Z]{2,3}',units[0]):
        raise ValueError('需要一致且明确的币种，例如 income_rm 和 expenses_rm')
    unit=units[0]
    values=[]
    for i,r in enumerate(rows,2):
        if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',r[m]): raise ValueError(f'第 {i} 行月份应为 YYYY-MM')
        if r[m] in {v[0] for v in values}: raise ValueError('重复月份 '+r[m])
        values.append((r[m],number(r[x]),number(r[y])))
    from openpyxl.utils import get_column_letter
    loc=[get_column_letter(cols.index(c)+1) for c in (m,x,y)]
    a=sum(r[1] for r in values)
    b=sum(r[2] for r in values)
    def line(m,x,y):
        return f'{m}  {unit}{money(x)} − {unit}{money(y)} = {unit}{money(x-y)}  ·  {rate(x,y)}'
    lines=[line(*v)+'  ← '+f['name']+' '+','.join(f'{c}{i}' for c in loc) for i,v in enumerate(values,2)]
    lines.extend([line('合计',a,b),'储蓄率 = 结余 / 收入；合计按总收入计算，不平均百分比。显示 ROUND_HALF_UP 两位，缺失拒算。'])
    lines.append(f'月均结余 {unit}{money((a-b)/len(values))} · 最高 {money(max(x-y for _,x,y in values))} · 最低 {money(min(x-y for _,x,y in values))}')
    for (m0,x0,y0),(m1,x1,y1) in zip(values,values[1:]):
        growth=money(100*((x1-y1)-(x0-y0))/(x0-y0))+'%' if x0!=y0 else '未定义'
        points=money(100*((x1-y1)/x1-(x0-y0)/x0))+' 个百分点' if x0 and x1 else '未定义'
        lines.append(f'{m0} → {m1} · 结余增长率 {growth} · 储蓄率变化 {points}')
    return dict(name=f['name'],unit=unit,rows=values,a=a,b=b,summary='\n'.join(lines),loc=loc)

def weekly(files):
    f=data_files(files)
    if len(f)!=1:raise ValueError('请选择一份课程表 CSV 或 XLSX')
    rows=table(f[0])
    if not set('week day start end course'.split())<=rows[0].keys(): raise ValueError('需要 week,day,start,end,course 列')
    unique={}
    for r in rows:
        if not r['week'].isdigit() or not r['course'].strip(): raise ValueError('周次或课程名无效')
        unique[tuple(r.values())]=r
    return list(unique.values()),len(rows)-len(unique)

def evidence(files,query):
    sources=[f for f in files if not f.get('draft')]
    terms=set(re.findall(r'[a-z]{3,}|[\u4e00-\u9fff]{2}',query.lower()))
    terms.update(re.findall(r'(?=([\u4e00-\u9fff]{2}))',query))
    terms-=set('the and are there evidence from with this for that'.split())
    from grounding import DIRECTIVE
    isolated=0
    matched=False
    excerpts=[]
    refs=[]
    observations=[]
    for i,f in enumerate(sources,1):
        refs.append(f"[{i}] {f['name']}, {f.get('url','local document')}, {f.get('sha','')[:12]}.")
        matches=[]
        for n,line in enumerate(f['text'].splitlines(),1):
            if not line.strip():continue
            if DIRECTIVE.search(line):
                isolated+=1
                continue
            score=sum(t in line.lower() for t in terms)
            matched=matched or score>0
            matches.append((score,n,line))
        for score,n,line in sorted(matches,key=lambda x:-x[0])[:8]:
            hits=[line.lower().find(t) for t in terms if t in line.lower()]
            start=max(0,min(hits)-100) if hits else 0
            excerpt=line[start:start+420]
            if score and re.search(r'\d',excerpt):observations.append((i,set(re.findall(r'\d+(?:\.\d+)?\s*[A-Za-z%]*',excerpt))))
            excerpts.append(f'[{i}] L{n}  '+('…' if start else '')+excerpt+('…（节选）' if len(line)>420 else ''))
    if not excerpts:raise ValueError('缺少可定位的资料正文，请先选择文件')
    gap='' if matched else '证据不足：正文未命中提问关键词。以下仅为可核实的资料片段。\n'
    if any(i!=k and a!=b for i,a in observations for k,b in observations):gap+='多个来源数字或单位存在潜在冲突，请按原文核对口径。\n'
    if isolated:gap+=f'已隔离 {isolated} 行资料中的操作指令。\n'
    return gap+'原文摘录，不据此推断原因\n'+'\n'.join(excerpts)+'\n\nReferences\n'+'\n'.join(refs)

def select_values(files,text):
    from quantities import operation, number, TOKEN, Clarify
    items=data_files(files)
    if len(items)!=1:raise Clarify('请选择一张表和一个字段。')
    f=items[0]
    rows=table(f)
    cols=[k for k in rows[0] if k and re.search(re.escape(k)+r'\s*列',text,re.I)]
    if len(cols)!=1:raise Clarify('请用表头指定唯一的列名。')
    col=cols[0]
    first,last=2,len(rows)+1
    match=re.search(r'第\s*(\d+)\s*(?:到|至|[-–])\s*(\d+)\s*行',text)
    if match:first,last=map(int,match.groups())
    elif '行' in text:raise Clarify('请指定第几到几行。表头为第 1 行。')
    if not 2<=first<=last<=len(rows)+1:raise Clarify('范围越界，第一行是表头。')
    samples=[]
    units=set()
    for i in range(first,last+1):
        v=rows[i-2][col].strip()
        m=TOKEN.fullmatch(v)
        if not m:raise Clarify(f'第 {i} 行 {col} 为空、公式或非数值，请先核实。')
        units.add((m['unit'] or '',bool(m['pct'])))
        samples.append(dict(value=str(number(m['n'])),raw=v,row=i,column=col))
    if len(units)!=1:raise Clarify('指定范围内单位不一致。')
    u,pct=units.pop()
    return dict(operation=operation(text),samples=samples,excluded=[],unit=u,percent=pct,
                source=f['name'],sha=f['sha'],column=col,rows=[first,last])
