"""Build editable files in memory. Reopen the serialized bytes before publication."""
from io import BytesIO
from datetime import datetime, timezone
from decimal import Decimal as D
import re, zipfile, math
from workers import money,rate
from sources import ledger,data_files
from roles import slide_count,schedule_project
from calendar_tool import TZ

def require(ok,msg):
    if not ok:raise ValueError('回读未通过 · '+msg)

def workbook(b):
    import xlsxwriter, openpyxl
    buf=BytesIO()
    wb=xlsxwriter.Workbook(buf,{'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False})
    sheet=wb.add_worksheet('Budget')
    sheet.freeze_panes(1,1)
    sheet.hide_gridlines(2)
    sheet.set_column('A:A',16)
    sheet.set_column('B:E',21)
    sheet.set_column('F:F',44)
    sheet.set_row(0,30)
    def fmt(num='',total=False):
        return wb.add_format({'num_format':num or 'General','font_color':'#FFFFFF' if total else '#16283B',
                              'bold':total,'bg_color':'#173758' if total else '#EAF6F4','valign':'vcenter'})
    header=fmt(total=True)
    sheet.write_row(0,0,['Month','Income / '+b['unit'],'Expenses / '+b['unit'],'Balance / '+b['unit'],'Savings rate','Source cells'],header)
    last=len(b['rows'])+2
    for row,(month,a,c) in enumerate(b['rows']+[('Total',b['a'],b['b'])],2):
        total=row==last
        amount=fmt('#,##0.00;[Red](#,##0.00);0.00',total)
        sheet.set_row(row-1,23)
        sheet.write(row-1,0,month,fmt(total=total))
        for col,val in [('B',a),('C',c)]:
            if total:sheet.write_formula(col+str(row),f'=SUM({col}2:{col}{last-1})',amount,float(val))
            else: sheet.write_number(col+str(row),float(val),amount)
        sheet.write_formula('D'+str(row),f'=B{row}-C{row}',amount,float(a-c))
        sheet.write_formula('E'+str(row),f'=IF(B{row}=0,"Undefined",D{row}/B{row})',
                            fmt('0.00%',total),float((a-c)/a) if a else 'Undefined')
        sheet.write(row-1,5,('Sum of rows 2–'+str(last-1)) if total else b['name']+' · '+', '.join(l+str(row) for l in b['loc']),fmt(total=total))
    chart=wb.add_chart({'type':'column'})
    chart.add_series({'name':'Monthly balance','categories':['Budget',1,0,last-2,0],'values':['Budget',1,3,last-2,3],
                      'fill':{'color':'#00867B'},'data_labels':{'value':True,'num_format':'#,##0.00'}})
    chart.set_title({'name':'Monthly balance ('+b['unit']+')'})
    chart.set_legend({'none':True})
    chart.set_size({'width':700,'height':320})
    sheet.insert_chart(last+3,0,chart)
    sheet.write(last+1,0,'Balance = income less expenses. Savings rate = balance / income. Totals use all income. Undefined for zero income.')
    wb.close()
    raw=buf.getvalue()
    check_book(raw,b)
    return raw

def check_book(raw,b):
    from openpyxl import load_workbook
    s=load_workbook(BytesIO(raw)).active
    v=load_workbook(BytesIO(raw),data_only=True).active
    require(len(s._charts)==1,'Excel 图表')
    last=len(b['rows'])+2
    series=s._charts[0].series
    require(len(series)==1,'Excel 系列数量')
    line=series[0]
    cat=line.cat.strRef or line.cat.numRef
    def address(col):
        return f'Budget!${col}$2'+(f':${col}${last-1}' if last>3 else '')
    require(cat.f.replace("'",'')==address('A') and line.val.numRef.f.replace("'",'')==address('D'),'Excel 图表数据范围')
    for r,(label,x,y) in enumerate(b['rows']+[('Total',b['a'],b['b'])],2):
        require(s[f'A{r}'].value==label and s[f'D{r}'].value==f'=B{r}-C{r}' and
                s[f'E{r}'].value==f'=IF(B{r}=0,"Undefined",D{r}/B{r})','公式或月份 '+str(r))
        if r==last:
            require(all(s[f'{c}{r}'].value==f'=SUM({c}2:{c}{last-1})' for c in 'BC'),'合计区间')
        for col,expected in zip('BCD',[x,y,x-y]):
            require(abs(D(str(v[f'{col}{r}'].value))-expected)<D('0.00001'),f'{col}{r}')
        val=v[f'E{r}'].value
        require(math.isclose(val,float((x-y)/x),abs_tol=1e-10) if x else val=='Undefined',f'E{r}')

def duration(text):
    from quantities import count
    n=count(text,'分钟|min(?:utes?)?',5)
    if not 1<=n<=8:raise ValueError('英文讲稿目前支持 1–8 分钟')
    return n

def speech(b,minutes):
    from docx import Document
    from docx.shared import Pt,RGBColor, Inches
    x,y,c=b['a'],b['b'],b['unit']
    def cash(v):return c+money(v)
    def pct(a,z):return rate(a,z) if a else 'undefined'
    rows=b['rows']
    target=125*minutes
    intro=f"How much of our income was left after expenses? For the period from {rows[0][0]} through {rows[-1][0]}, the answer is {cash(x-y)}. That is a savings rate of {pct(x,y)}."
    totals=f"Across all {len(rows)} months, income totals {cash(x)} and expenses total {cash(y)}. Subtracting the second figure from the first leaves {cash(x-y)}. We use total income as the denominator for the whole period. The result is {pct(x,y)}."
    close=f"To close, check the figures against {b['name']}, rows 2 through {len(rows)+1}. What additional evidence would you want before deciding whether this pattern will continue?"
    facts=[f"In {m}, income was {cash(a)}. Expenses came to {cash(z)}, leaving a balance of {cash(a-z)}. The savings rate was {pct(a,z)}." for m,a,z in rows]
    extras=[
      f"The figures come from {b['name']}. Each row covers one month, with all amounts expressed in {c}. Keep that time period in mind as you read the chart. A monthly figure cannot be read as a yearly estimate.",
      "Before comparing the months, imagine setting aside every payment for the period on one side of the desk and every expense on the other side. The gap between these two piles is the balance. A negative gap would mean expenses exceeded income.",
      "The bars in our chart represent balances in currency units. Read the label above each bar before comparing its height with the next one. The bars tell us how much money remains, while the percentages describe what fraction of the original income remains.",
      "Why do we need both measures? A student receiving more money might keep a larger amount while saving a smaller share. If we only rank the balances, we miss that distinction. A rate lets us compare the share left over across months with different incomes.",
      "There is a useful check we can do together. Add the expenses and the remaining balance within any row. That sum should take us back to the income in the same row. Try the calculation before looking at the total.",
      "For the combined rate, picture each unit of income as a vote. A month with more income contributes more votes. Giving every monthly percentage the same weight would discard this information and could change the answer.",
      "The percentages you see are rounded to two decimal places. The workbook keeps the original values when it calculates the total. If you multiply a displayed percentage back by income, a small rounding difference may appear. Use the currency amounts to reconcile the figures.",
      "What if income were zero? Division by zero has no defined result. We could still report the balance in currency units, but a percentage would be misleading. A blank cell also needs investigation before we can use it in a calculation.",
      "This exercise has a limit. We can compare the recorded amounts, but the table does not identify individual transactions. To explain any change in spending we would need additional records, such as receipts broken down by category and date.",
      "Take a moment to consider what the numbers leave out. We have no information about the timing of payments within a month. A positive balance at the end of a period does not tell us whether cash was available on every day of that period.",
      "One way to extend the class exercise is to change a single expense in a copy of the workbook. Predict which cells should change before editing it. Check the balance, the monthly rate, the total rate and the height of the corresponding bar.",
      "For a fair comparison, keep the same definition of income across all rows. If one row included transfers and the others excluded them, the arithmetic could still be correct while the comparison would be hard to interpret.",
    ]
    for i,(m,a,z) in enumerate(rows):
        if i:
            pm,pa,pz=rows[i-1]
            delta=a-z-pa+pz
            extras.insert(3,f"Compare {m} with {pm}. The change in balance was {cash(delta)}. We can check that by taking the income change of {cash(a-pa)} and subtracting the expense change of {cash(z-pz)}. This comparison describes a difference without assigning a cause.")
        extras.append(f"For {m}, try following the source cells in row {i+2}. Read the amount in column {b['loc'][1]} first, then subtract the amount in column {b['loc'][2]}. Your result should agree with the balance of {cash(a-z)}.")
    groups=[intro,totals,close]
    for line in facts+extras:
        if len(' '.join(groups+[line]).split())<=target+10:groups.insert(-2,line)
    n=len(' '.join(groups).split())
    require(.9*target<=n<=1.1*target,'可用内容不足以支撑目标时长，请调整分钟数')
    doc=Document()
    doc.styles['Normal'].font.name='Calibri'
    doc.styles['Normal'].font.size=Pt(12)
    section=doc.sections[0]
    section.top_margin=section.bottom_margin=Inches(.85)
    section.header.paragraphs[0].text='ORBIT     /     CLASSROOM BRIEFING                                  MONTHLY BUDGET'
    section.footer.paragraphs[0].text=f'{n} words   /   {n/125:.2f} minutes at 125 wpm   /   Source: '+b['name']
    for i,para in enumerate(groups):
        p=doc.add_paragraph()
        r=p.add_run(para)
        if i==0 or i==len(groups)-2:
            r.bold=True
            r.font.color.rgb=RGBColor.from_string('006D69')
        p.paragraph_format.keep_together=True
    buf=BytesIO()
    doc.save(buf)
    require([p.text for p in Document(BytesIO(buf.getvalue())).paragraphs]==groups,'Word 段落')
    return buf.getvalue(),f'{n} words · 预计 {n/125:.2f} min @ 125 wpm'

def slides(j,b=None,generated=None):
    from pptx import Presentation
    from pptx.util import Inches,Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR
    from pptx.enum.chart import XL_CHART_TYPE,XL_LABEL_POSITION
    from pptx.chart.data import CategoryChartData
    deck=Presentation()
    deck.slide_width,deck.slide_height=Inches(13+1/3),Inches(7.5)
    n=slide_count(j['text'])
    dark,white,sea,muted='102B42','FFFFFF','08756F','53697C'
    pages=[]
    if generated:
        pages=[(title,'',content,'text') for title,content,notes,_ in generated]
        source='Local AI draft  /  '+', '.join(f['name'] for f in j['sources']) if j['sources'] else 'Local AI draft  /  User brief'
    elif b:
        x,y,c,rows=b['a'],b['b'],b['unit'],b['rows']
        if len(rows)>8:raise ValueError('单页图表最多 8 个月，请拆分资料')
        def pct(a,z):return rate(a,z) if a else 'Undefined'
        source=f"{b['name']}   /   rows 2–{len(rows)+1}   /   {c} per month"
        pages=[('Monthly budget',f'{rows[0][0]}   —   {rows[-1][0]}',f'{c} {money(x-y)} remaining','title'),
               ('Balance by month','Income less expenses',f'Amounts in {c}','chart'),
               ('Monthly savings rates','Balance divided by monthly income','', 'table'),
               ('The combined result','Total balance divided by total income',f'{c} {money(x-y)}   /   {c} {money(x)}   =   {pct(x,y)}','stat'),
               ('Reading the figures','What the data can tell us','The amounts show how the balance changed. Explaining why would require transaction records.','text')]
        if n==3:pages=[pages[0],pages[1],pages[3]]
        if n==4:pages=pages[:4]
        for i in range(5,n):
            k=i-5
            if k<len(rows):
                m,a,z=rows[k]
                extra=(m+'   /   Detail',f'Income {c} {money(a)}    Expenses {c} {money(z)}',f'Balance {c} {money(a-z)}    Savings rate {pct(a,z)}','text')
            else:
                sections=[
                    ('Total income','Sum of monthly income',f'{c} {money(x)} across {len(rows)} months.'),
                    ('Total expenses','Sum of monthly expenses',f'{c} {money(y)} across {len(rows)} months.'),
                    ('Average income','Total income divided by months',f'{c} {money(x/len(rows))} per month.'),
                    ('Average expenses','Total expenses divided by months',f'{c} {money(y/len(rows))} per month.'),
                    ('Average balance','Total balance divided by months',f'{c} {money((x-y)/len(rows))} per month.'),
                    ('Check the denominator','When income is zero','A savings rate requires a nonzero income.')]
                extra=(*sections[k-len(rows)],'text')
            pages.insert(-1,extra)
    else:
        f=next(f for f in j['sources'] if not f.get('draft'))
        source=f['name']
        lines=[(i,l.strip('# ')) for i,l in enumerate(f['text'].splitlines(),1) if l.strip()]
        if len(lines)<n:raise ValueError('正文段落少于页数，请增加资料')
        pages=[(lines[0][1] if i==0 else f'Reading  /  {i+1}',f'Excerpt   ·   L{line}',v,'text') for i,(line,v) in enumerate(lines[:n])]
    def fit(value,limit):
        count=0
        for i,c in enumerate(value):
            count+=2 if ord(c)>255 else 1
            if count>limit:
                # Do not split a figure, decimal or date at the visible boundary.
                prefix=re.sub(r'(?:RM|USD|MYR)?\s*[+-]?\d[\d.,:/-]*$','',value[:i]) if c.isdigit() or c in '.,%' else value[:i]
                return prefix.rstrip()+'…'
        return value
    for i,(title,sub,body,kind) in enumerate(pages):
        slide=deck.slides.add_slide(deck.slide_layouts[6])
        bg=slide.background.fill
        bg.solid()
        bg.fore_color.rgb=RGBColor.from_string(dark if i==0 else 'F6F9F8')
        fg,accent=(white,'77EBD4') if not i else (dark,sea)
        def box(x,y,w,h,value,pt,color,bold=False):
            sh=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
            tf=sh.text_frame
            tf.word_wrap=True
            tf.vertical_anchor=MSO_ANCHOR.MIDDLE
            tf.margin_top=tf.margin_bottom=0
            para=tf.paragraphs[0]
            para.text=value
            para.font.name='Calibri'
            para.font.size=Pt(pt)
            para.font.bold=bold
            para.font.color.rgb=RGBColor.from_string(color)
        box(.65,.33,9,.4,'ORBIT    /    CLASSROOM BRIEFING',14,accent,True)
        box(11.26,.33,1.6,.4,f'{i+1:02}   /   {n:02}',14,accent,True)
        width=sum(2 if ord(ch)>255 else 1 for ch in title)
        title_size=(46 if not i else 38) if width<=30 else 34 if width<=42 else 26 if width<=82 else 23
        visible=fit(title,98)
        if visible!=title and re.search(r'\d',title[len(visible)-1:]):
            raise ValueError('标题关键数字超出版面，请先缩短标题')
        box(.62,1.35 if not i else .84,12,1.2,visible,title_size,fg,True)
        box(.65,2.75 if not i else 2,12,.6,fit(sub,65),21,accent)
        if kind=='chart':
            data=CategoryChartData()
            data.categories=[r[0] for r in rows]
            data.add_series('Balance ('+c+')',[float(a-z) for _,a,z in rows],number_format='#,##0.00')
            ch=slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(.7),Inches(2.8),Inches(11.85),Inches(3.68),data).chart
            ch.has_legend=False
            ch.has_title=False
            values=[float(a-z) for _,a,z in rows]
            ch.value_axis.minimum_scale=min(0,min(values)*1.22)
            ch.value_axis.maximum_scale=max(0,max(values)*1.25) or 1
            ch.value_axis.has_major_gridlines=False
            ch.chart_style=10
            ch.font.size=Pt(14)
            fill=ch.series[0].format.fill
            fill.solid()
            fill.fore_color.rgb=RGBColor.from_string(sea)
            plot=ch.plots[0]
            plot.has_data_labels=True
            plot.data_labels.position=XL_LABEL_POSITION.OUTSIDE_END
            plot.data_labels.font.size=Pt(14)
            plot.data_labels.number_format='#,##0.00'
        elif kind=='table':
            fields=[['Month','Income / '+c,'Expenses / '+c,'Balance / '+c,'Rate']]+[
                [m,money(a),money(z),money(a-z),pct(a,z)] for m,a,z in rows]
            for line,cols in enumerate(fields):
                for k,value in enumerate(cols):
                    box(.67+2.4*k,2.87+line*min(.78,3.55/len(fields)),2.4,min(.68,3.55/len(fields)),
                        value,14 if len(fields)>6 else 18,accent if not line or k==4 else fg,True)
        else:
            width=sum(2 if ord(ch)>255 else 1 for ch in body)
            visible=fit(body,210)
            if visible!=body and re.search(r'\d',body[len(visible)-1:]):
                raise ValueError('正文关键数字超出版面，请先缩短正文')
            box(.62,3.52,11.9,2.45,visible,36 if kind in ('stat','title') and width<43 else 25 if width<=124 else 19,fg,True)
        box(.65,6.75,12,.43,'Source   /   '+fit(source,88),14,accent if not i else muted)
        note=title+'\n'+sub+'\n'+body+'\n'+source
        if b:
            note+='\n'+ '\n'.join(f'{m}: income {c} {money(a)}, expenses {c} {money(z)}, balance {c} {money(a-z)}, rate {pct(a,z)}.' for m,a,z in rows)
        if generated:note+='\n'+generated[i][2]
        slide.notes_slide.notes_text_frame.text=note
    out=BytesIO()
    deck.save(out)
    check=Presentation(BytesIO(out.getvalue()))
    require(len(check.slides)==n and all(s.has_notes_slide and len(s.shapes)>=5 for s in check.slides),'幻灯片或备注')
    if b:require(any(x.has_chart for s in check.slides for x in s.shapes),'演示图表')
    return out.getvalue()

def calendar(event):
    from icalendar import Calendar,Event
    cal=Calendar()
    cal.add('prodid','-//Orbit//Local Office//EN')
    cal.add('version','2.0')
    ev=Event()
    ev.add('uid',event['uid']+'@orbit.local')
    ev.add('summary',event['title'])
    ev.add('dtstamp',datetime.now(timezone.utc))
    if event['kind']=='cancel':ev.add('status','CANCELLED')
    for k in ('start','end'):ev.add('dt'+k,datetime.fromisoformat(event[k]).astimezone(TZ))
    cal.add_component(ev)
    raw=cal.to_ical()
    check=Calendar.from_ical(raw).walk('VEVENT')[0]
    for k in ('start','end'):
        require(check.decoded('dt'+k).isoformat()==event[k] and str(check['dt'+k].params['TZID'])==str(TZ),'ICS 时区或时间')
    return raw

def deliver(j,s,out):
    if s['stage']=='单页修订':
        return out,[(s.get('kind','slides')+'.pptx',s.pop('_bytes'))]
    if s['stage'] in ('计划预览','仅文字','任务范围','独立复算','核算汇总','依赖排序','原文逐字对照','版本原文对照','文件核验','等待补充','时段复算'):return out,[]
    if s.get('format'):
        from assist import render,check
        item=render(j,s['format'],out.split('\n依据：')[0].split('\n缺口：')[0])
        check(s['format'],item[1],j)
        return out+('\n源码仅静态检查，未执行。' if s['format']=='python' else ''),[item]
    if s['stage'] in ('模型撰写','原始数据复算') or j['status']=='waiting':return out,[]
    files=j['sources']
    who=s['who']
    if who==1:
        project,note=schedule_project(files)
        buf=BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            for name,body in project.items():z.writestr(name,body)
        with zipfile.ZipFile(BytesIO(buf.getvalue())) as z:
            require(all(z.read(n).decode()==v for n,v in project.items()),'源码不完整')
        return note+' 静态检查通过，未在宿主机执行。',[('weekly.zip',buf.getvalue())]
    if who==4 and not s.get('selection') and data_files(files):return out,[('budget.xlsx',workbook(ledger(files)))]
    if s['stage']=='汇总交付':return out,[]
    if who==5 and s['stage']!='英文讲稿':return out,[('briefing.pptx',slides(j,ledger(files) if data_files(files) else None))]
    if s['stage']=='英文讲稿':
        raw,note=speech(ledger(files),duration(j['text']))
        return note,[('speech.docx',raw)]
    if who in (0,2,6):
        name={0:'plan',2:'evidence',6:'review'}[who]+'.md'
        return out,[(name,out.encode())]
    return out,[]
