"""One persistent scheduler. Only a matching in-flight revision can commit."""
import json, time, secrets, sqlite3, threading, re
from pathlib import Path
import workers, sources, calendar_tool, artifacts, hashlib, flow

def uid(): return secrets.token_hex(12)
def now(): return time.time_ns()//1_000_000
def dump(value): return json.dumps(value,ensure_ascii=False)
ACTIVE=('running','review')
def project_name(p):
    if not isinstance(p,str) or not re.fullmatch(r'[\w -]{1,48}',p) or not p.strip():
        raise ValueError('项目名限 1–48 个文字、数字、空格或短横线')
    return p

def public(j):
    return {k:v for k,v in j.items() if k not in ('sources','internal')}

class Queue:
    def __init__(self,root,generate,clock=None):
        self.root=Path(root)
        self.root.mkdir(exist_ok=True,parents=True)
        self.generate=generate
        self.clock=clock
        self.cv=threading.Condition()
        self.closed=False
        self.checked={}
        self.owner=sqlite3.connect(self.root/'scheduler.lock',timeout=0,check_same_thread=False)
        try:self.owner.execute('BEGIN EXCLUSIVE')
        except sqlite3.OperationalError:
            self.owner.close()
            raise ValueError('该数据目录已被占用，请使用其他 --data-dir')
        self.db=sqlite3.connect(self.root/'office.sqlite3',check_same_thread=False)
        self.db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS prefs(project TEXT, who INTEGER, value TEXT, PRIMARY KEY(project,who));
        CREATE TABLE IF NOT EXISTS events(project TEXT, uid TEXT, body TEXT, PRIMARY KEY(project,uid));
        CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,project TEXT,k TEXT,status TEXT,body TEXT,UNIQUE(project,k));
        """)
        self.version=now()
        with self.cv:
            for (raw,) in self.db.execute("SELECT body FROM jobs WHERE status IN ('running','review')").fetchall():
                j=json.loads(raw)
                j.update(status='paused',error='服务中断，当前步骤的结果未知。请核对后继续，仅重试未提交步骤。')
                self.save(j)
        self.thread=threading.Thread(target=self.loop,daemon=True)
        self.thread.start()

    def __enter__(self): return self
    def __exit__(self,*args): self.close()
    def close(self):
        with self.cv:
            if self.closed: return
            self.closed=True
            self.cv.notify_all()
        self.thread.join(1)
        if not self.thread.is_alive(): self.db.close()
        self.owner.close()

    def save(self,j):
        j['rev']+=1
        with self.db:
            self.db.execute('INSERT INTO jobs VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body,status=excluded.status',
                            (j['id'],j['project'],j['key'],j['status'],dump(j)))
        self.version+=1
        self.cv.notify_all()
        return j

    def get(self,p,id):
        with self.cv:
            row=self.db.execute('SELECT body FROM jobs WHERE project=? AND id=?',(p,id)).fetchone()
            if not row: raise ValueError('无此任务')
            return json.loads(row[0])

    def submit(self,d):
        p=project_name(d['project'])
        k=d['key']
        if not isinstance(k,str) or not 1<=len(k)<=80: raise ValueError('缺少请求编号')
        text=d['text'].strip()
        target=d['target']
        model=d.get('model','')
        if not (0<len(text)<=3600 and type(target)==int and -1<=target<=6 and isinstance(model,str) and len(model)<=180):
            raise ValueError('无效任务或输入过长')
        files=sources.read_files(d)
        if d.get('topic'):
            if target!=2 or model:raise ValueError('公开检索限 Atlas 工具模式')
            from lookup import article
            files.append(article(d['topic']))
        with self.cv:
            dup=self.db.execute('SELECT body FROM jobs WHERE project=? AND k=?',(p,k)).fetchone()
            if dup: return json.loads(dup[0])
            j=dict(id=uid(),key=k,project=p,time=now(),text=text,target=target,real=True,
                   model=model,rev=0,version=1,status='queued',index=0,history=[],files=[],sources=files,inputs=[{k:v for k,v in f.items() if k!='text'} for f in files])
            j['steps']=flow.schedule(j)
            if d.get('hold'):j['status']='paused'
            for s in j['steps']: s['id']=uid()
            return self.save(j)

    def preferences(self,j,who):
        with self.cv:
            return [row[0] for row in self.db.execute('SELECT value FROM prefs WHERE project=? AND who=?',(j['project'],who))]

    def events(self,p):
        with self.cv:
            return [json.loads(row[0]) for row in self.db.execute('SELECT body FROM events WHERE project=?',(p,))]

    def store(self,j,s,items):
        for name,raw in items:
            if not raw: raise ValueError('空文件')
            fid=uid()
            base,ext=name.rsplit('.',1)
            filename=f"{base}-v{j['version']}-{fid[:8]}.{ext}"
            folder=self.root/j['id']
            folder.mkdir(exist_ok=True)
            path=folder/filename
            with path.open('xb') as fp: fp.write(raw)
            if path.read_bytes()!=raw: raise ValueError('文件回读不一致')
            j['files'].append(dict(id=fid,name=filename,kind=base,who=s['who'],step=s['id'],
                                   version=j['version'],provider=s['provider'],size=len(raw),sha=hashlib.sha256(raw).hexdigest()))

    def download(self,p,id,fid):
        with self.cv:
            j=self.get(p,id)
            f=next((x for x in j['files'] if x['id']==fid),None)
            if not f or f.get('stale'): raise ValueError('文件不存在或已失效')
            try:
                raw=(self.root/id/f['name']).read_bytes()
                if hashlib.sha256(raw).hexdigest()!=f['sha']: raise OSError()
            except OSError:
                j.update(status='partial',error=f['name']+' 已损坏或缺失，请重新生成')
                f['stale']=True
                self.save(j)
                raise ValueError(j['error'])
            return f['name'],raw

    def confirm(self,j):
        e=j['event']
        p=j['project']
        events=self.events(p)
        prev=next((x for x in events if x['uid']==e['uid']),None)
        if prev!=e['previous'] or calendar_tool.conflicts(e,events)!=e['conflicts']:
            raise ValueError('待办已变化，请重新预览')
        self.store(j,j['steps'][j['index']-1],[('event.ics',artifacts.calendar(e))])
        with self.db:
            if e['kind']=='cancel':
                self.db.execute('DELETE FROM events WHERE project=? AND uid=?',(p,e['uid']))
            else:
                body={k:e[k] for k in ('uid','title','start','end')}
                self.db.execute('INSERT OR REPLACE INTO events VALUES(?,?,?)',(p,e['uid'],dump(body)))
                if body not in self.events(p):raise ValueError('本地待办回读失败')
            j.update(status='done',confirmed=True)
            return self.save(j)

    def action(self,d):
        with self.cv:
            j=self.get(d['project'],d['id'])
            if j['rev']!=d['rev']: return j
            action=d['action']
            if action=='revise' and j['status'] in ('partial','done','failed','paused'):
                flow.revise(j,d)
                return self.save(j)
            if action=='assign' and j['status']=='paused':
                i,w=d['index'],d['who']
                if not (j['index']<=i<len(j['steps']) and w in range(7)): raise ValueError('无效步骤')
                s=j['steps'][i]
                if s['stage'] not in ('模型撰写','英文讲稿'):
                    raise ValueError('该工具仅指定岗位可用，讲稿可在 Orion 和 Vision 之间改派')
                if s['stage']=='英文讲稿' and w not in (0,5):raise ValueError('讲稿仅 Orion 或 Vision 可写')
                s.update(who=w)
                j['version']+=1
                return self.save(j)
            if action=='confirm' and j['status']=='waiting' and j.get('event'):
                return self.confirm(j)
            if action=='revoke' and j['inputs']:
                for f in j['files']:
                    (self.root/j['id']/f['name']).unlink(missing_ok=True)
                j.pop('issues',None)
                j.update(sources=[],inputs=[],files=[],steps=[],index=0,history=[],status='cancelled',error='资料已撤权，已清除提取内容和执行记录。')
                j.pop('event',None)
                return self.save(j)
            if action=='pause' and j['status']=='waiting': raise ValueError('请确认或取消')
            if action in ('pause','cancel') and j['status'] in (*ACTIVE,'queued','waiting','paused'):
                j.update(status='paused' if action=='pause' else 'cancelled',
                         error='已停止调度。已发出的模型请求可能仍在运行，迟到结果将丢弃。' if j['model'] and j['status'] in ACTIVE else '')
            elif action=='resume' and j['status'] in ('paused','failed'):
                j.update(status='queued',error='')
            else: raise ValueError('状态已变化，无法执行该操作')
            return self.save(j)

    def verify(self,p):
        rows=self.db.execute("SELECT body FROM jobs WHERE project=? AND status='done'",(p,)).fetchall()
        for row in rows:
            job=json.loads(row[0])
            for f in flow.current_files(job).values():
                try:self.download(p,job['id'],f['id'])
                except ValueError:break
        self.checked[p]=time.monotonic()

    def api(self,route,d):
        p=project_name(d['project'])
        if route=='preview':
            return dict(files=[{**f,'text':f['text'][:360]} for f in sources.read_files(d)])
        if route=='submit': return public(self.submit(d))
        if route=='action': return public(self.action(d))
        with self.cv:
            if route=='memory':
                w,v=d['who'],d['value'].strip()
                if w not in range(7) or len(v)>500: raise ValueError('偏好内容或成员无效')
                with self.db:
                    if v: self.db.execute('INSERT OR REPLACE INTO prefs VALUES(?,?,?)',(p,w,v))
                    else: self.db.execute('DELETE FROM prefs WHERE project=? AND who=?',(p,w))
                self.version+=1
                return dict(ok=True)
            if route=='state':
                if not d.get('since') or time.monotonic()-self.checked.get(p,0)>10:
                    self.verify(p)
                if d.get('since')==self.version: return dict(version=self.version)
                jobs=[public(json.loads(x[0])) for x in self.db.execute('SELECT body FROM jobs WHERE project=? ORDER BY rowid DESC',(p,))]
                return dict(version=self.version,jobs=jobs,tools=workers.TOOLS,events=self.events(p),
                            memory=dict(self.db.execute('SELECT who,value FROM prefs WHERE project=?',(p,))))
        raise ValueError('未知操作')

    def loop(self):
        while True:
            with self.cv:
                if self.closed: return
                row=self.db.execute("SELECT body FROM jobs WHERE status='queued' ORDER BY rowid LIMIT 1").fetchone()
                if not row:
                    self.cv.wait()
                    continue
                j=json.loads(row[0])
                s=j['steps'][j['index']]
                ai=s['stage']=='模型撰写'
                s['queuedMs']=max(0,now()-(j['history'][-1]['end'] if j['history'] else j['time']))
                for key in ('end','error','unread'):s.pop(key,None)
                s.update(start=now(),attempt=s['attempt']+1,input=j['version'],source='本机 AI' if ai else '工具',
                         provider=j['model'] if ai else s['stage'])
                j['status']='review' if s['who']==6 else 'running'
                self.save(j)
                rev=j['rev']
            items=[]
            try:
                out=workers.execute(self,j,s)
                out,items=artifacts.deliver(j,s,out)
                if not out: raise ValueError('步骤没有有效输出')
                s.update(out=out,end=now())
                j['index']+=1
                if j['status'] in ACTIVE: j['status']='done' if j['index']==len(j['steps']) else 'queued'
            except Exception as err:
                s.update(end=now(),error=str(err)[:500] or type(err).__name__)
                j.update(status='failed',error=s['error'])
            with self.cv:
                if self.closed: return
                if self.get(j['project'],j['id'])['rev']==rev:
                    try:
                        self.store(j,s,items)
                    except (ValueError,OSError) as err:
                        s.pop('out',None)
                        s.update(error='文件写入失败，请检查权限与空间')
                        j.update(status='failed',index=j['index']-1,error=s['error'])
                    j['history'].append(s.copy())
                    self.save(j)
