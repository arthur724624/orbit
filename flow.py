"""Dependencies are executed in topological order, with at most one active step."""
import csv,io,re,hashlib,secrets,copy
from decimal import Decimal as D
from roles import plan,slide_count
from sources import data_files,ledger
from workers import step,NAMES,number,rate,money
import artifacts

def identify(steps):
    for s in steps:
        s.setdefault('id',secrets.token_hex(12))
    return steps

import contracts
def schedule(j):
    return contracts.annotate(j,contracts.job_plan(j,legacy_schedule))

def legacy_schedule(j):
    target=j['target']
    if target>=0:
        if j['model']:
            from quantities import operation
            items=[step(target,'模型撰写')]
            text=j['text']
            # Only explicit, deterministic operations can follow model text.
            if target==4 and (data_files(j['sources']) or operation(text) or re.search('收入|income',text,re.I) and re.search('支出|开支|expenses?',text,re.I)):
                items.append(step(4,deps=[0]))
            if target==3 and re.search('开始.*结束|起止时间|禁止写入|只预览',text) and not re.search('修改待办|取消待办',text):
                items.append(step(3,'时段复算',[0]))
            elif target==3 and re.search('提醒|预览日程|创建待办|修改待办|取消待办|remind me',text,re.I):
                items.append(step(3,deps=[0]))
            if target==6 and any(f.get('draft') for f in j['sources']):
                if data_files(j['sources']):
                    items=[step(6,'原始数据复算'),step(6,'模型撰写',[0])]
                items.append(step(6,deps=range(len(items))))
            if target==1 and data_files(j['sources']) and re.search('周次|课表|weekly',text,re.I):
                items.append(step(1,deps=[0]))
            if target==2 and j['sources']:items.append(step(2,deps=[0]))
            if target==5 and data_files(j['sources']):items.append(step(5,deps=[0]))
            if target==0 and re.search('分工|分派|职责',text) and plan(text):items.append(step(0,'分工表',[0]))
            if target==0 and data_files(j['sources']) and re.search('讲稿|script',text,re.I):items.append(step(0,'英文讲稿',[0]))
            return items
        if target==0 and re.search('讲稿|script',j['text'],re.I):return [step(0,'英文讲稿')]
        return [step(target)]
    actions=plan(j['text'])
    if not actions:
        return [step(0,'模型撰写' if j['model'] else '分工表')]
    if len(actions)==1:
        return legacy_schedule(dict(j,target=actions[0]['who'])) if j['model'] else actions
    if j['model'] and not j['sources']:
        return [step(role,'模型撰写',range(i)) for i,role in enumerate([0]+[s['who'] for s in actions]+[0])]
    if any(s['who']==3 for s in actions):
        raise ValueError('日程需要单独预览确认，请将日程单独分派给 Luna')
    if data_files(j['sources']) and not any(s['who']==2 for s in actions):
        actions.insert(0,step(2))
    result=[step(0,'任务分工')]
    if j['model']:result.append(step(0,'模型撰写',[0]))
    for action in actions:
        who=action['who']
        if who==6:continue
        action['deps']=[0,1] if j['model'] else [0]
        if who in (0,5):
            action['deps']+=[i for i,s in enumerate(result) if s['who'] in (2,4)]
        result.append(action)
    if j['model']:
        result.append(step(6,'模型撰写',range(1,len(result))))
    result.append(step(6,'固定版本复核',range(1,len(result))))
    result.append(step(0,'汇总交付',[len(result)-1]))
    return result

def describe(j):
    return '目标与限制\n'+j['text']+'\n\n'+'\n'.join(
        f"{i+1}. {NAMES[s['who']]} · {s['stage']} ← "+(', '.join(str(x+1) for x in s['deps']) or '原始需求')
        for i,s in enumerate(j['steps']))

def current_files(j):
    return {f['kind']:f for f in j['files'] if not f.get('old') and not f.get('stale')}

def revise(j,d):
    change=d['text'].strip()
    if not change or len(change)>1000 or len(j['text']+change)>3590:raise ValueError('请简述变更，任务总长度限 3600 字')
    from amounts import correction
    if j.get('awaitPlan'):
        if change not in ('确认','确认执行','同意执行','批准执行'):raise ValueError('请明确确认执行，或取消并重新发起')
        j.pop('awaitPlan')
        j['planApproved']=True
        updated=j['text']
    else:updated=correction(j,change) if j['status']=='waiting' else None
    j.setdefault('original',j['text'])
    j.setdefault('clarifications',[]).append(dict(version=j['version'],text=j['text'],question=j.get('question',''),
                                                  detail=j.pop('clarify',{}),answer=change))
    j['text']=updated if updated is not None else j['text']+'\n'+change
    files=current_files(j)
    j.pop('question',None)
    j.pop('deferred',None)
    if j.get('status')=='waiting' and len(j['sources'])>1:
        select=re.search(r'第([一二三四五六七八\d]+)份',change)
        if select:
            index=contracts.cn(select[1])-1
            if not 0<=index<len(j['sources']):raise ValueError('请核对资料序号')
            j['sources']=[j['sources'][index]]
            j['inputs']=[j['inputs'][index]]
    if j.get('event') and re.search('改到|改为|改成',change):
        j['pending_base']=j['event']
        j['edit_text']=change
        steps=[step(3)]
        obsolete=set()
    elif ('slides' in files or 'briefing' in files) and re.search(r'第\s*[一二三四五六七八九十\d]+\s*页',change):
        kind='slides' if 'slides' in files else 'briefing'
        index=contracts.cn(re.search(r'第\s*([一二三四五六七八九十\d]+)\s*页',change)[1])
        if not 1<=index<=slide_count(j['text'].splitlines()[0]):raise ValueError('页码超出原稿')
        if not re.search('标题改为|标题改成|正文改为|内容改为|改成|改为',change):
            raise ValueError('请明确要改的标题或正文，例如「第3页标题改为 …」')
        if kind=='briefing' and not re.search('标题改[为成]',change):raise ValueError('预算演示请指定要修订的标题')
        steps=[dict(step(5,'单页修订'),base=files[kind]['id'],page=index,change=change,kind=kind)]
        obsolete={kind}
        j['reviewExpired']='review' in files
    elif 'speech' in files and re.search('只改讲稿|只把讲稿|只重做讲稿|其他不变|其他都别动|其他照旧',change) and re.search(r'[一二三四五六七八\d]+\s*分钟',change):
        steps=[step(0,'英文讲稿'),step(6,'固定版本复核',[0]),step(0,'汇总交付',[1])]
        obsolete={'speech','review'}
    else:
        m=re.search(r'([一二三四五六七八九十]+|\d{1,2})\s*月(?:份)?(?:的)?(支出|收入)\s*(?:从\s*(?:[a-zA-Z]{2,3})?\s*[\d,.+-]+\s*)?(?:改为|改成|调整为|更正为)\s*([a-zA-Z]{2,3})?\s*([\d,.+-]+)',change)
        if m:
            labels='一 二 三 四 五 六 七 八 九 十 十一 十二'.split()
            month=int(m[1]) if m[1].isdigit() else labels.index(m[1])+1
            b=ledger(j['sources'])
            if m[3] and m[3].upper()!=b['unit']:raise ValueError('请核对币种')
            f=data_files(j['sources'])[0]
            rows=list(csv.reader(io.StringIO(f['text'])))
            def col(k):
                from openpyxl.utils import column_index_from_string
                return column_index_from_string(b['loc'][k])-1
            matches=[r for r in rows[1:] if r[col(0)].endswith(f'-{month:02d}')]
            if len(matches)!=1:raise ValueError('找不到唯一月份，请更新源文件后重做')
            old=re.search(r'从\s*([A-Za-z]{2,3})?\s*([\d,.+-]+)',change)
            if old and ((old[1] and old[1].upper()!=b['unit']) or number(old[2])!=number(matches[0][col(1 if m[2]=='收入' else 2)])):
                raise ValueError('原值或币种与选定月份不符，未修改')
            j.setdefault('internal',{}).setdefault('originalSources',copy.deepcopy(j['sources']))
            matches[0][col(1 if m[2]=='收入' else 2)]=str(number(m[4]))
            stream=io.StringIO()
            csv.writer(stream).writerows(rows)
            f['text']=stream.getvalue()
            f['scope']+=' · 用户修订 '+change
            f['sha']=hashlib.sha256(f['text'].encode()).hexdigest()
            j['inputs']=[{k:v for k,v in src.items() if k!='text'} for src in j['sources']]
        steps=schedule(j)
        j.pop('reviewExpired',None)
        obsolete=set(files)
    for f in j['files']:
        if f['kind'] in obsolete:f['old']=True
    j.pop('event',None)
    j.pop('confirmed',None)
    j.pop('acceptance',None)
    j.update(version=j['version']+1,index=0,steps=identify(steps),repairs=0,status='queued',error='',issues=[])

    contracts.annotate(j,j['steps'])
    for k in current_files(j):
        if k not in j['contract']['expected']:j['contract']['expected'].append(k)

def review(q,j):
    from pptx import Presentation
    from docx import Document
    from zipfile import ZipFile
    files=current_files(j)
    b=ledger(j['sources']) if {'budget','speech'}&files.keys() else None
    report=['# Echo · v'+str(j['version']),'仅核对以下项目，讲述风格和版面仍需人工检查。']
    bad=[]
    if b:report+=['## 原始数据独立复算',b['summary']]
    for kind,f in files.items():
        if kind in ('review','plan'):continue
        loc=f"{f['name']} · {f['sha'][:12]}"
        try:
            raw=(q.root/j['id']/f['name']).read_bytes()
            artifacts.require(hashlib.sha256(raw).hexdigest()==f['sha'],'文件已变更')
            if kind=='budget':
                artifacts.check_book(raw,b)
                note='逐行金额、合计分母、公式及图表'
            elif kind=='speech':
                doc=Document(io.BytesIO(raw))
                text=' '.join(p.text for p in doc.paragraphs)
                n=len(text.split())
                target=artifacts.duration(j['text'])*125
                artifacts.require(target*.9<=n<=target*1.1,'时长')
                artifacts.require(b['name'] in text and b['unit']+money(b['a']-b['b']) in text,'讲稿来源与总额')
                if b['a']:artifacts.require(rate(b['a'],b['b']) in text,'讲稿合计比率')
                note=f'讲稿 {n} 词，合计、比率及出处'
            elif kind=='briefing':
                deck=Presentation(io.BytesIO(raw))
                artifacts.require(len(deck.slides)==slide_count(j['text']),'页数')
                for i,slide in enumerate(deck.slides):
                    labels=' '.join(x.text for x in slide.shapes if x.has_text_frame)
                    artifacts.require('Source' in labels and slide.has_notes_slide,'来源或备注')
                    if b:
                        artifacts.require(b['name'] in labels and b['unit'] in labels,'演示来源或单位')
                        if not i:artifacts.require(money(b['a']-b['b']) in labels,'封面结余')
                if b:
                    vals=next(x.chart.series[0].values for slide in deck.slides for x in slide.shapes if x.has_chart)
                    artifacts.require([money(D(str(v))) for v in vals]==[money(a-z) for _,a,z in b['rows']],'图表数值')
                note=f'{len(deck.slides)} 页，来源、备注'+('、单位及图表值' if b else '')
            elif kind in ('slides','python'):
                from assist import check
                check(kind,raw,j)
                note='回读演示或 Python 结构，未执行源码'
            elif kind=='weekly':
                with ZipFile(io.BytesIO(raw)) as z:artifacts.require('test.cjs' in z.namelist(),'缺少测试')
                note='ZIP 结构及测试文件，未执行生成代码'
            else:
                artifacts.require('[1]' in raw.decode(),'引用')
                note='已列出原文位置'
            report.append('通过 · '+loc+' · '+note)
        except Exception as err:
            f['stale']=True
            bad.append(dict(owner=f['who'],location=loc,reason=str(err) or type(err).__name__,status='待改',kind=kind))
            report.append('待改 · '+loc+' · '+bad[-1]['reason']+' · 请负责人从原始资料重建')
    j.setdefault('repairsLog',[]).append(dict(version=j['version'],round=j.get('repairs',0),issues=copy.deepcopy(bad)))
    j['issues']=bad
    if bad:
        if j.get('repairs',0)>=2:
            j.update(status='partial',error='已返工两轮，等待人工处理。')
        else:
            retry=[]
            for issue in bad:
                f=files[issue['kind']]
                f['old']=True
                old=next(s for s in j['history'] if s['id']==f['step'])
                retry.append(step(old['who'],old['stage'],[j['index']]))
            j['repairs']=j.get('repairs',0)+1
            start=j['index']+1
            retry.append(step(6,'固定版本复核',range(start,start+len(retry))))
            retry.append(step(0,'汇总交付',[start+len(retry)-1]))
            j['steps'][start:]=identify(retry)
    return '\n\n'.join(report)

def run(q,j,s):
    if any(i>=j['index'] or (not j['steps'][i].get('out') and i!=j.get('deferred')) for i in s['deps']):raise ValueError('依赖步骤尚未交付')
    stage=s['stage']
    if stage=='计划预览':
        proposed=schedule(dict(j,planApproved=True))
        j['status']='waiting'
        return describe(dict(j,steps=proposed))+'\n'+j['question']
    if stage=='等待补充':
        j['status']='waiting'
        return j['question']
    if stage=='仅文字':
        if '规划' in j['text']:return '仅规划，尚未执行。\n'+describe(j)
        raise ValueError('当前工具仅支持确定性操作，请启用本机 AI 后重新分派文字任务。')
    if stage=='需要模型':raise ValueError('这项创作需要本机 AI，请在设置中选择模型后重新分派。')
    if stage=='任务范围':return describe(j)
    if stage=='独立复算':return contracts.verification.checked(j,s,contracts.independent(j))
    if stage=='核算汇总':
        return contracts.verification.summary(j,j['steps'][s['deps'][-1]])
    if stage=='版本原文对照':
        from grounding import version_scalar
        quote=version_scalar(j['text'])
        if not quote or s['who']!=2 or j['sources']:raise ValueError('请确认来源编号及版本对应的原文')
        result,s['excerpt']=quote
        for index in s['deps']:
            draft=j['steps'][index]
            if re.sub(r'\s','',draft.get('out','').split('\n')[0])!=re.sub(r'\s','',result):
                draft['conflict']='模型引文与所需版本原文不符。请核对版本、数值和单位。'
        return result
    if stage=='原文逐字对照':
        from grounding import inline_pair
        quotes=inline_pair(j['text'])
        if s['who']!=6 or not quotes or j['sources']:raise ValueError('请提供唯一的原文值和待审稿值')
        s['quotes']=quotes
        before,after=(q['value'] for q in quotes)
        result='两处原值相同，未发现逐字差异。' if before==after else after+' -> '+before
        for index in s['deps']:
            draft=j['steps'][index]
            if draft.get('out','').split('\n')[0].strip()!=result:
                draft['conflict']='模型与原文逐字对照不同，请核对两处引用。'
        return result
    if stage=='依赖排序':
        result=contracts.dependencies(j['text'])
        if result.startswith('依赖循环'):j.update(status='waiting',question=result)
        return result
    if stage=='文件核验':
        import assist
        for f in current_files(j).values():
            raw=(q.root/j['id']/f['name']).read_bytes()
            artifacts.require(hashlib.sha256(raw).hexdigest()==f['sha'],'文件摘要变化')
            assist.check(f['kind'],raw,j)
        if not current_files(j):raise ValueError('没有可核验的交付文件')
        return contracts.verification.checked(j,s,'已回读当前文件，核对格式与内容结构。生成程序未执行。')
    if stage=='单页修订':
        return '按原版修订单页'
    if s['stage']=='原始数据复算':
        return ledger(j['sources'])['summary']
    if s['stage']=='时段复算':
        from calendar_tool import interval
        return interval(j['text'],j.get('clock',q.clock))
    if s['stage']=='英文讲稿':return '按目标时长生成'
    if s['stage']=='任务分工':return describe(j)
    if s['stage']=='固定版本复核':return contracts.verification.checked(j,s,review(q,j))
    if s['stage']=='汇总交付':
        extra='模型意见未核实，请展开模型步骤查看。文件核对范围见复核记录。\n' if any(x['stage']=='模型撰写' for x in j['steps']) else ''
        verified=next((x for x in reversed(j['steps']) if x['stage'] in ('固定版本复核','文件核验')),None)
        if not verified or not contracts.verification.valid(j,verified):raise ValueError('当前版本缺少文件核验记录')
        title='文件已回读，仍有冲突' if any(x.get('conflict') for x in j['steps']) else '已复核文件'
        return extra+'\n'+title+'\n'+'\n'.join(f['name'] for f in current_files(j).values())+'\n\n未解决项 · 版面和表达请人工终审。'
    from roles import run as role
    return role(q,j,s)
