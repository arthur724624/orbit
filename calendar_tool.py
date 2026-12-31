from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import re

try:
    TZ=ZoneInfo('Asia/Kuala_Lumpur')
except KeyError:
    from datetime import timezone
    TZ=timezone(timedelta(hours=8),'Asia/Kuala_Lumpur')

def numeral(match):
    word=match[0].replace('两','二').replace('〇','零')
    digits='零一二三四五六七八九'
    if '十' in word:
        tens,ones=word.split('十',1)
        if len(tens)>1 or len(ones)>1:raise ValueError('请写明时间数字')
        return str((digits.index(tens) if tens else 1)*10+digits.index(ones))
    return ''.join(str(digits.index(c)) for c in word)

def parse_local(text,clock=None,old=None):
    now=datetime.fromisoformat(clock).replace(tzinfo=TZ) if clock else datetime.now(TZ)
    t=text.lower()
    date=re.search(r'\d{4}-\d\d-\d\d',t)
    if date:day=datetime.fromisoformat(date[0]).date()
    elif re.search('后天|day after tomorrow|lusa',t):day=now.date()+timedelta(days=2)
    elif re.search('明天|明早|明晚|tomorrow|esok',t):day=now.date()+timedelta(days=1)
    elif re.search('今天|今晚|今早|today|tonight|hari ini',t):day=now.date()
    elif old:day=datetime.fromisoformat(old['start']).date()
    else:raise ValueError('请指定日期，例如明早或 YYYY-MM-DD')
    t=re.sub(r'\d{4}-\d\d-\d\d','',t).replace('一刻','15分').replace('三刻','45分')
    t=re.sub(r'[零〇一二两三四五六七八九十]+(?=点|时|分|个?半?小时)',numeral,t)
    t=re.sub(r'(\d+)个?半小时',lambda m:str(int(m[1])*60+30)+'分钟',t).replace('半小时','30分钟')
    dur=list(re.finditer(r'(\d+)\s*(个?小时|分钟|minutes?\b|minit\b|mins?\b|hours?\b|jam\b)',t))
    minutes=sum(int(d[1])*(60 if re.search('小时|hour|jam',d[2]) else 1) for d in dur) if dur else 30
    if old and not dur:minutes=int((datetime.fromisoformat(old['end'])-datetime.fromisoformat(old['start'])).total_seconds()/60)
    for d in reversed(dur):t=t[:d.start()]+' '+t[d.end():]
    times=list(re.finditer(r'(?<!\d)(\d{1,2})\s*(?:(?:[:.点时])\s*(\d{1,2}|半)?|(?=(?:am|pm|pagi|petang|malam)\b))',t))
    if len(times)!=1:raise ValueError('请提供唯一的开始时间 HH:MM')
    m=times[0]
    hour=int(m[1])
    minute=30 if m[2]=='半' else int(m[2] or 0)
    if re.search(r'pm\b|下午|晚|petang|malam|tonight',t) and hour<12:hour+=12
    if re.search(r'am\b|早|凌晨|pagi',t) and hour==12:hour=0
    if not 1<=minutes<=1440:raise ValueError('时长须在 1–1440 分钟内')
    start=datetime(day.year,day.month,day.day,hour,minute,tzinfo=TZ)
    return start,start+timedelta(minutes=minutes)

def interval(text,clock):
    """Resolve a preview only, without any calendar mutation or confirmation."""
    ref=re.search(r'(?:今天|今日|现在|当前时间|today)\s*(?:为|是|is|[:：])?\s*(\d{4}-\d\d-\d\d)(?:[ T](\d\d:\d\d))?',text,re.I)
    if ref:
        clock=ref[1]+'T'+(ref[2] or '00:00')
        text=text[:ref.start()]+text[ref.end():]
    start,end=parse_local(text,clock)
    return f'{start:%Y-%m-%d %H:%M} – {end:%Y-%m-%d %H:%M}\nAsia/Kuala_Lumpur · 本地复算，仅预览，未写入。'

def preview(q,j):
    t=j['text'].lower()
    events=q.events(j['project'])
    kind='cancel' if re.search('取消|cancel|batal',t) else 'edit' if re.search('修改|改到|改为|edit|ubah',t) else 'create'
    old=None
    if kind!='create':
        matches=[e for e in events if e['uid'] in t]
        if len(matches)!=1: raise ValueError('请附上设置中一条待办的完整编号')
        old=matches[0]
        t=t.replace(old['uid'],'')
    if kind=='cancel':
        event={**old,'kind':'cancel','previous':old}
    else:
        start,end=parse_local(t,q.clock,old)
        event=dict(uid=old['uid'] if old else j['id'],kind=kind,title=old['title'] if old else j['text'][:120],
                   start=start.isoformat(),end=end.isoformat(),previous=old)
    event['conflicts']=conflicts(event,events)
    j.update(status='waiting',event=event)
    return (dict(create='创建',edit='修改',cancel='取消')[kind]+'本地待办 · Asia/Kuala_Lumpur\n'+
            event['start'][:16].replace('T',' ')+' 至 '+event['end'][:16].replace('T',' ')+'\n'+
            ('冲突：'+', '.join(event['conflicts']) if event['conflicts'] else '未发现冲突')+
            '\n等待确认。仅保存本地记录，不发送提醒或同步外部日历。')

def conflicts(event,events):
    return sorted(e['uid'] for e in events if e['uid']!=event['uid'] and e['start']<event['end'] and e['end']>event['start'])
