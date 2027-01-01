'use strict';
const Workspace={
 uploads:[], previews:[],memory:{},events:[],topic:'',project:activeProject, version:0, tools:[], sending:false,
 active(){return Engine.jobs.find(j=>j.real&&['running','review'].includes(j.status))||Engine.running},
 async api(route,body={}){
   const response=await fetch('/api/'+route,{method:'POST',headers:{'X-Orbit':'1','Content-Type':'application/json'},body:JSON.stringify({...body,project:this.project})});
   const d=await response.json();if(!response.ok)throw Error(d.error);
   return d
 },
 async sync(){
   const project=this.project;
   const d=await this.api('state',{since:this.version});
   if(project!==this.project||!d.jobs||d.version<this.version)return;
   this.events=d.events;this.memory=d.memory;this.tools=d.tools;this.version=d.version;
   Engine.jobs=[...d.jobs,...Engine.jobs.filter(j=>!j.real)].sort((a,b)=>b.time-a.time);
   window.dispatchEvent(new CustomEvent('orbit:tasks',{detail:Engine.snapshot()}));
   refresh();
 },
 async submit(){
   if(this.sending)return;
   this.sending=true;$('#send').disabled=true;
   try{
    const job=await this.api('submit',{text:p.value,target,model:prefs.model,uploads:this.uploads,topic:this.topic,hold:!!prefs.hold,key:this.requestId??=crypto.randomUUID()});
    this.clearFiles();this.requestId=null;p.value='';this.saveDraft();autosize();p.blur();pick(false);
    lastActive=job.id;
    await this.sync();openTab('detail',job.id);
   }catch(e){notify(e.message)}finally{this.sending=false;$('#send').disabled=false}
 },
 detail(j){
    let html=j.error?'<p class="danger">'+esc(j.error)+'</p>':'';
    const a=j.acceptance,c=j.contract,s=j.steps[j.index];
    if(j.revoked)html+='<p class="danger">已撤权，附件和交付记录已清除。</p>';
    if(s&&['running','review'].includes(j.status))html+='<p class="light">'+Team[s.who].name+' · '+esc(s.stage)+' · <span data-elapsed="'+s.start+'">0</span> 秒</p>';
    if(j.question)html+='<p class="light">等待补充 · '+esc(j.question)+'</p>';
    if(j.status==='waiting'&&j.clarify?.options?.length)html+='<div class="flow" role="group" aria-label="选择回答">'+j.clarify.options.map((label,i)=>'<button class="secondary" data-op="choice'+i+'">'+esc(label)+'</button>').join('')+'</div>';
    if(a){
      const state=a.conflict?'内容有冲突 · 需核对':a.reviewed&&a.scope&&a.version===j.version?a.scope+' · v'+j.version+' 已复核':a.verdict==='需要澄清'?'等待补充':'内容待人工确认';
      html+='<div class="box txt">'+(a.finished?'步骤已结束':'步骤未全部完成')+' · '+esc(state);
      if(c?.expected.length)html+='<br>'+esc(a.missing.length?'缺少交付 · '+a.missing.join('、'):'文件已回读 · '+c.expected.length+' 项');
      html+='</div>';
    }
    if(j.reviewExpired)html+='<p class="danger">演示文稿已更新，旧复核仅适用于此前版本。</p>';
    if(j.files.length)html+='<h3>成果文件</h3>'+j.files.map(f=>'<button class="entry" data-op="download" data-file="'+f.id+'" '+(f.stale?'disabled':'')+'>'+ic('save')+'<span class="info">'+esc(f.name)+'<small>'+Team[f.who].name+' · v'+f.version+' · '+f.size+' B · '+(['weekly','python'].includes(f.kind)?'仅静态检查，未执行 · ':'')+(f.stale?'已失效':f.old?'历史版本':j.reviewExpired&&f.kind==='review'?'此前版本复核 · 未覆盖本次修订':'当前版 · 已回读')+'</small></span></button>').join('');
    if(j.inputs?.length)html+='<details><summary>已选资料 · '+j.inputs.length+'</summary>'+j.inputs.map(f=>'<p>'+esc(f.name+' · '+f.scope)+'</p>').join('')+'<button class="secondary danger" data-op="revoke">撤权并清除本任务成果</button></details>';
    if(j.event&&j.status==='waiting')html+='<button class="primary" data-op="confirm">确认本地待办</button>';
    if(j.confirmed)html+='<p class="light">已确认本地待办 · 未设置后台通知或外部日历同步</p>';
    const controls={running:['pause','cancel'],queued:['pause','cancel'],review:['pause','cancel'],paused:['resume','cancel'],failed:['resume'],waiting:['cancel'],partial:(j.index<j.steps.length||j.deferred!=null)?['resume']:[]};
    const labels={pause:'暂停',cancel:'取消任务',resume:'继续 / 重试'};
    html+='<div class="flow">'+(controls[j.status]||[]).map(k=>'<button class="secondary" data-op="'+k+'">'+labels[k]+'</button>').join('')+'</div>';
    if(!j.question&&j.status==='waiting'&&!j.event&&j.index>0&&j.index<j.steps.length)html+='<p class="danger">'+esc(j.steps[j.index-1].out)+'</p>';
    if(j.steps.at(-1)?.out)html+='<h3>'+(j.steps.at(-1).source==='本机 AI'?'模型输出 · 请核实':'执行结果')+'</h3><div class="box txt">'+esc(j.steps.at(-1).out)+'</div>';
    for(const step of j.steps){
      const d=step.calculation;
      if(d)html+='<details class="numbers"><summary>工具复算 · '+esc(d.operation)+' · '+d.samples.length+' 项</summary><p>'+esc(d.samples.map(x=>x.raw+(x.reason?'（'+x.reason+'）':'')).join('、'))+'</p><p>'+esc(d.excluded.map(x=>x.raw+'（'+x.reason+'）').join('、'))+'</p></details>';
      if(step.excerpt)html+='<details><summary>引文原文 · '+esc(step.provider)+'</summary><p>'+esc(step.excerpt)+'</p></details>';
      if(step.quotes)html+='<details><summary>逐字对照依据 · 仅核对本次输入</summary>'+step.quotes.map(q=>'<p>'+esc((q.role==='original'?'原文':'草稿')+' · 第 '+(q.start+1)+'–'+q.end+' 字 · '+q.value)+'</p>').join('')+'</details>';
      if(step.conflict)html+='<p class="danger">'+esc(step.conflict)+'</p>';
    }
    if(c)html+='<details><summary>任务要求 · v'+c.version+'</summary><p>'+esc(c.goal)+'</p><p>'+esc(c.success)+'</p></details>';
    html+='<h3>工作记录 · v'+j.version+'</h3>';
    if(j.status==='paused'){
      html+='<h3>编辑分工</h3>'+j.steps.map((s,i)=>i<j.index?'':'<div class="row">'+esc(s.stage)+'<span>'+Team[s.who].name+'</span>'+((s.stage==='模型撰写'||s.stage==='英文讲稿')?'<select aria-label="改派负责人" data-index="'+i+'">'+Team.filter(t=>s.stage==='模型撰写'||[0,5].includes(t.id)).map(t=>'<option value="'+t.id+'" '+(s.who===t.id?'selected':'')+'>'+t.name+'</option>').join('')+'</select>':'')+'</div>').join('')
    }
    if(['done','partial','paused','failed','waiting'].includes(j.status)){
      const asking=j.status==='waiting'&&j.question;
      html+='<label>'+(asking?'补充说明':'追加约束或修改任务')+'<input id="revision" class="field" maxlength="1000" placeholder="'+(asking?'输入回答或完整更正内容':'只改讲稿为 4 分钟')+'"></label><button class="secondary" data-op="revise">'+(asking?'提交回答':'生成新版本')+'</button>';
    }
    if(j.clarifications?.length)html+='<details><summary>原始要求及补充记录</summary><p>'+esc(j.original)+'</p>'+j.clarifications.map(x=>'<p>v'+x.version+' · '+esc(x.question||'更改要求')+'<br>'+esc(x.answer)+'</p>').join('')+'</details>';
    if(j.history.length>1){
      html+='<details><summary>交接记录 · '+j.history.length+'</summary>'+j.history.map(s=>'<p><b>'+Team[s.who].name+' · v'+s.input+'</b> '+esc(s.stage)+' · '+esc(s.provider)+'<br>'+esc((s.error||s.out||'').slice(0,200))+'</p>').join('')+'</details>';
    }
    const fmt=t=>t?new Date(t).toLocaleTimeString():'…';
    return html+j.steps.map((s,i)=>'<details data-n="'+i+'"><summary>'+Team[s.who].name+' · '+esc(s.stage)+'<small>'+(s.error?'失败':s.conflict?'有冲突':s.out?'完成':i===j.index?statusNames[j.status]:'等待')+'</small></summary><p>'+esc('依赖步骤 '+(s.deps.map(v=>v+1).join(', ')||'无')+'\n')+esc(s.source?s.source+(s.source==='本机 AI'?'（模型草稿，内容未独立核实）':'')+' / '+s.provider+' · 输入 v'+s.input+' · 第 '+s.attempt+' 次\n'+'排队 '+s.queuedMs+' ms · '+fmt(s.start)+' – '+fmt(s.end)+(s.end?' · '+(s.end-s.start)+' ms':''):'尚未执行')+'</p>'+AIControl.trace(s)+'<p>'+esc(s.error||s.out||'')+(s.unread?' · 未读 '+s.unread+' 字符':'')+'</p></details>').join('')+'<button class="secondary" data-act="again">编辑并重做</button>';
 },
 legacy(){try{return JSON.parse(localStorage.getItem('orbit.standalone.v1.jobs')||'[]')}catch{return []}},
 settings(){
    const old=this.legacy();
    return '<label class="row">分派后先暂停，查看分工<input type="checkbox" data-pref="hold" '+(prefs.hold?'checked':'')+'></label><h3>独立项目</h3><input class="field" id="project" value="'+esc(this.project)+'" maxlength="48"><button class="secondary" data-op="switch">切换 / 新建项目</button>'+
    '<h3>成员偏好</h3><p>仅本项目指定成员的模型请求使用。来源为你在这里保存的内容。</p><select id="prefWho">'+Team.map(t=>'<option value="'+t.id+'">'+t.name+'</option>').join('')+'</select><input id="preference" class="field" maxlength="500" value="'+esc(this.memory[0]||'')+'"><div class="line"><button class="secondary" data-op="remember">保存偏好</button><button class="secondary" data-op="forget">删除偏好</button></div>'+
    '<h3>本地待办</h3><p>修改或取消时请附上完整编号。</p>'+this.events.map(e=>'<div class="box txt">'+esc(e.title+'\n'+e.start+' · '+e.uid)+'</div>').join('')+
    '<h3>旧版只读存档 · '+old.length+'</h3><p>保留原键，不执行历史任务。</p>'+old.slice(0,40).map(j=>'<p>'+esc(j.text)+'</p>').join('')+
    '<div class="flow"><button class="secondary" data-op="import">导入并去重</button><button class="secondary" data-op="export">导出原记录</button><button class="secondary" data-op="undo">撤销导入</button></div>'
 },
 async action(b,j){
   const action=b.dataset.op;
   if(action==='download'){
     const file=j.files.find(f=>f.id===b.dataset.file);
     const r=await fetch('/api/download',{method:'POST',headers:{'Content-Type':'application/json','X-Orbit':'1'},body:JSON.stringify({project:this.project,id:j.id,file:file.id})});
     if(!r.ok)throw Error((await r.json()).error);
     const a=document.createElement('a');a.href=URL.createObjectURL(await r.blob());a.download=file.name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);return
   }
   if(action==='switch'){
     if(Engine.running||this.sending)throw Error('请先等待分派完成或取消浏览器演示');
     const project=$('#project').value.trim();if(!/^[\p{L}\p{N} _-]{1,48}$/u.test(project))throw Error('请检查项目名称');
     this.saveDraft();this.clearFiles();this.requestId=null;p.value='';this.project=project;this.restore();this.memory={};this.events=[];this.version=0;save('project',project);activeProject=project;Engine.jobs=load('jobs',[]);lastActive='';openTab('home');refresh();await this.sync();notify('项目 · '+project);return
   }
   if(action==='remember'||action==='forget'){
     await this.api('memory',{who:+$('#prefWho').value,value:action==='forget'?'':$('#preference').value});await this.sync();renderPanel();notify('已更新');return
   }
   if(action==='browse')return $('#files').click();
   if(action==='clear'){this.clearFiles();renderPanel();return}
   if(action==='ready'){
     this.topic=$('#topic')?.value.trim()||'';
     if(this.topic&&!confirm('仅发送以下公开词条给英文 Wikipedia，分派时请求正文。请勿输入个人资料。\n'+this.topic)){this.topic='';return}
     if(this.topic)choose(2);openTab('home');p.focus();return
   }
   if(action==='export'){
     const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(this.legacy())]));a.download='Orbit-v01.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);return
   }
   if(['import','undo'].includes(action)){
     Engine.jobs=Engine.jobs.filter(j=>!j.legacy);
     if(action==='import'){
       const seen=new Set();
       for(const o of this.legacy()){
         if(seen.has(o.id)||!Array.isArray(o.steps)||!o.steps.every(s=>Team[s.who]))continue;
         seen.add(o.id);
         Engine.jobs.push({id:'archive'+crypto.randomUUID(),legacy:true,target:-1,text:String(o.text),time:Number(o.time),status:'done',model:o.model?'旧模型存档':'',index:o.steps.length,steps:o.steps.map(s=>({who:s.who,stage:'历史存档',out:String(s.out||'未完成')}))})
       }
     }
     Engine.persist();notify('存档已更新');return
   }
   if(action==='revoke'&&!confirm('清除本任务的上传资料和文件？本地待办将保留。'))return;
   const answer=action.startsWith('choice')?j.clarify?.options?.[Number(action.slice(6))]:null;
   await this.api('action',{id:j.id,rev:j.rev,action:answer?'revise':action,text:answer??$('#revision')?.value});await this.sync()
 },
 clearFiles(){this.topic='';this.uploads=[];this.previews=[];$('#files').value='';$('#attach small').textContent=''},
 inputs(){
   return '<p>仅本次使用，最多 8 份，共 8 MiB。先查看读取范围，将待核对的文件勾为草稿。</p><button class="primary" data-op="browse">选择文件</button> <button class="secondary" data-op="clear">清空</button>'+
   this.previews.map((f,i)=>'<div class="box"><b>'+esc(f.name)+'</b><label class="row">作为待审草稿<input type="checkbox" data-draft="'+i+'" '+(this.uploads[i].draft?'checked':'')+'></label><small>'+esc(f.scope)+'</small><p class="txt">'+esc(f.text)+'</p></div>').join('')+
   '<details><summary>Atlas · 可选公开检索</summary><p>仅发送下方英文 Wikipedia 公开词条，留空即关闭。禁止个人信息。</p><input class="field" id="topic" placeholder="公开词条名" value="'+esc(this.topic)+'"></details><button class="primary wide" data-op="ready">返回分派</button>'
 },
 async select(){
   const items=Array.from($('#files').files);
   this.clearFiles();
   if(items.reduce((n,f)=>n+f.size,0)>8388608)throw Error('选择总计超过 8 MiB');
   const uploads=await Promise.all(items.map(file=>new Promise((resolve,reject)=>{
     const reader=new FileReader();reader.onerror=()=>reject(Error('读取失败'));reader.onload=()=>resolve({name:file.name,data:reader.result.split(',')[1],draft:false});reader.readAsDataURL(file)
   })));
   const d=await this.api('preview',{uploads});
   this.uploads=uploads;this.previews=d.files;$('#attach small').textContent=uploads.length||'';renderPanel()
 },
 saveDraft(){
   try{sessionStorage.setItem('orbit.draft.'+this.project,JSON.stringify({text:p.value,target}))}catch{}
 },
 restore(){
   try{const d=JSON.parse(sessionStorage.getItem('orbit.draft.'+this.project));if(d){p.value=d.text;choose(d.target);autosize()}}catch{}
 },
 init(){
   $('#attach').hidden=false;$('#attach').onclick=()=>openTab('inputs');
   $('#files').onchange=()=>this.select().catch(e=>{renderPanel();notify(e.message)});
   const pull=async()=>{try{await this.sync();this.offline=false}catch{if(!this.offline)notify('服务已断开，正在重连');this.offline=true}setTimeout(pull,document.hidden?4000:650)};
   pull();
 }
};

setInterval(()=>{
 const timer=document.querySelector('[data-elapsed]');
 if(timer&&Number(timer.dataset.elapsed))timer.textContent=Math.max(0,Math.floor((Date.now()-Number(timer.dataset.elapsed))/1000));
},1000);
