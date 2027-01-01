'use strict';
const $=s=>document.querySelector(s);
const paths={
 box:'M12 2 2.7 7.1v10L12 22l9.3-4.9v-10L12 2ZM2.8 7.3 12 12.4l9.2-5.1M12 12.4V22M7.5 4.6l9.3 5',
 tasks:'M8 5H4v16h16V5h-4M9 3h6v4H9zM8 12l1.3 1.4 2.6-3M14 12h2m-8 5h8',
 team:'M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M8.5 3a4 4 0 1 0 0 8 4 4 0 1 0 0-8m7 .5a4 4 0 0 1 0 7.3M17 14a5 5 0 0 1 5 5v2',
 settings:'M9.5 2h5l.6 2.6 2 .98 2.5-.75 2.22 4.1L20 10.8v2.4l1.8 1.9-2.2 4.1-2.5-.8-2 1-.6 2.6h-5l-.6-2.6-2-1-2.5.8-2.2-4.1L4 13.2v-2.4L2.2 8.9l2.2-4.1 2.5.8 2-1L9.5 2ZM12 8.4a3.6 3.6 0 1 0 .01 0',
 focus:'M4 9V5a1 1 0 0 1 1-1h4m6 0h4a1 1 0 0 1 1 1v4m0 6v4a1 1 0 0 1-1 1h-4m-6 0H5a1 1 0 0 1-1-1v-4m5-3a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
 minus:'M5 12h14',plus:'M5 12h14m-7-7v14',close:'m6 6 12 12M6 18 18 6',
 send:'M21 3 3 10.7l7.1 2.9 3 7.4L21 3ZM10 14 21 3',mouse:'M5 9a7 7 0 1 1 14 0v6a7 7 0 1 1-14 0V9ZM12 6v4',
 down:'m6 9 6 6 6-6',spark:'M10 3c.8 6.5 2 8 8 9-6 1-7.2 2.5-8 9-1-6.5-2-8-8-9 6-1 7-2.5 8-9ZM19 2v6m-3-3h6',
 copy:'M9 9h12v12H9zM5 15H3V3h12v2',save:'M3 3h15l3 3v15H3V3ZM7 3v6h9V3M7 21v-8h10v8',
 play:'M7 4v16l13-8z',left:'m15 6-6 6 6 6',right:'m9 6 6 6-6 6'
};
const ic=k=>'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+paths[k]+'"/></svg>';
document.querySelectorAll('[data-i]').forEach(n=>n.innerHTML=ic(n.dataset.i));
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function avatar(t){
 if(!t.pic){const a=document.createElement('canvas');a.width=a.height=24;const p=a.getContext('2d'),b=(c,...v)=>{p.fillStyle=c;p.fillRect(...v)};
 b(t.color,4,18,16,7);b(t.skin,6,6,12,12);b(t.hair,5,4,14,5);b(t.hair,5,8,2,4);b(t.hair,17,8,2,4);b(t.hair,t.id%2?14:7,9,3,2);
 for(let x of [9,14])b('#121529',x,12,1,2);b('#ae564f',11,15,2,1);
 if([2,6].includes(t.id)){p.strokeStyle='#2f2631';for(let x of [7.5,12.5])p.strokeRect(x,11.5,4,3)}
 if([0,1,5].includes(t.id)){b(t.color,4,10,2,5);b(t.color,18,10,2,5)}
 if([4,5].includes(t.id))b(t.color,5,4,14,4);
 t.pic=a.toDataURL()}
 return '<img class="avatar" style="--c:'+t.color+'" src="'+t.pic+'" alt="">';
}
const statusNames={waiting:'等待确认',partial:'部分完成',review:'复核中',queued:'排队中',paused:'等待继续',running:'处理中',done:'已完成',cancelled:'已取消',failed:'失败'};
let tab='home',sel=-1,target=-1,jobId='',filter='all',models=[],checking=false,checkMsg='',toastTime,saveError=false,dismissed='',lastActive='';
const teamName=i=>i===-1?'全队协作':Team[i].name;
const p=$('#prompt'),contents=$('#body'),modeName=j=>j.model==='auto'?'自动 AI':j.model|| (j.real?'工具':'演示');
function notify(text){clearTimeout(toastTime);$('#toast').hidden=false;$('#toast').textContent=text;toastTime=setTimeout(()=>$('#toast').hidden=true,3000)}
function clock(){$('#clock').textContent=new Date().toTimeString().slice(0,5)}
clock();setInterval(clock,10000);
function choose(i){
 target=i;
 $('#pick').innerHTML='<i>'+ic(i===-1?'team':'spark')+'</i>'+teamName(i)+'<i>'+ic('down')+'</i>';
 $('#pickmenu').innerHTML=['<button type="button" data-who="-1" class="'+(i===-1?'active':'')+'">'+ic('team')+'全队协作<small>自动分工</small></button>',...Team.map(t=>'<button type="button" data-who="'+t.id+'" class="'+(i===t.id?'active':'')+'"><span class="led" style="--c:'+t.color+'"></span>'+t.name+'<small>'+t.role+'</small></button>')].join('');
 p.placeholder=i<0?'给团队分派任务…':'交给 '+Team[i].name+'…';pick(false)
}
function pick(show){$('#pickmenu').hidden=!show;$('#pick').setAttribute('aria-expanded',String(show))}
$('#pick').onclick=()=>pick($('#pickmenu').hidden);
document.addEventListener('pointerdown',e=>{if(!e.target.closest('#pick,#pickmenu'))pick(false)});
$('#pickmenu').onclick=e=>{const b=e.target.closest('[data-who]');if(b)choose(+b.dataset.who)};
choose(-1);
const scene=makeOffice(i=>openTab(i<0?'home':'member',i));
function openTab(next,id){
 pick(false);
 tab=next;
 if(next==='member')sel=id;else sel=-1;
 if(next==='detail')jobId=id;
 const home=tab==='home';
 document.body.className=home?'':sel>=0?'focus':'drawer';
 $('#shield').hidden=home;$('#panel').hidden=home;if(home)requestAnimationFrame(autosize);
 document.querySelectorAll('[data-tab]').forEach(b=>b.classList.toggle('on',b.dataset.tab===({detail:'jobs',member:'team'}[tab]||tab)));
 scene.look(sel);contents.scrollTop=0;contents.innerHTML='';
 if(!home)renderPanel();
 if(localHost&&tab==='settings')AIControl.refresh()
}
$('#nav').onclick=e=>{const b=e.target.closest('[data-tab]');if(b)openTab(tab===b.dataset.tab?'home':b.dataset.tab)};
$('#shield').onclick=$('#close').onclick=()=>openTab('home');
$('#fit').onclick=()=>openTab('home');
$('#zoomIn').onclick=()=>scene.enlarge(1.19);$('#zoomOut').onclick=()=>scene.enlarge(1/1.19);
$('#config').onclick=$('#mode').onclick=()=>openTab(tab==='settings'?'home':'settings');
document.onkeydown=e=>{if(e.key==='Escape'){if(!$('#pickmenu').hidden)pick(false);else openTab('home')}};
function autosize(){p.style.height='auto';if(p.scrollHeight)p.style.height=Math.min(p.scrollHeight,120)+'px'}
p.oninput=()=>{autosize();Workspace.requestId=null;Workspace.saveDraft()};p.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229){e.preventDefault();$('#command').requestSubmit()}};
$('#command').onsubmit=e=>{
 e.preventDefault();if(!p.value.trim()){sampleTask(target);return}
 if(localHost&&(prefs.tools||prefs.model))return Workspace.submit();
 const id=Engine.add(p.value,target,'');p.value='';Workspace.saveDraft();autosize();p.blur();pick(false);
 if(Engine.running?.id!==id)notify('已加入任务队列');
};
function sampleTask(i){openTab('home');choose(i);p.value=examples[Math.max(i,0)];autosize();p.focus();p.select();notify('已填入示例，可编辑后再分派')}
function status(t){
 const running=Workspace.active();
 if(current()===t.id){
   const step=running.steps[running.index];
   if(running.repairs&&running.status!=='review')return '返工中';
   return running.status==='review'?'复核中':({'十进制计算':'计算中','时段复算':'计算中','日程预览':'预览中','模型撰写':'撰写中','英文讲稿':'撰写中','任务分工':'分工中','证据检索':'检索中'})[step.stage]||'工作中'
 }
 if(running?.steps.some(s=>s.who===t.id))return '协作中';
 const j=Engine.jobs.find(x=>x.steps.some(s=>s.who===t.id));
 if(!j)return '待命';
 if(j.status==='queued'&&j.index>0)return '交接中';
 if(j.status==='cancelled')return '待命';
 return statusNames[j.status]||'待命'
}
function current(){const r=Workspace.active();return ['running','review'].includes(r?.status)?r.steps[r.index]?.who??-1:-1}
function card(j){
 return '<button class="box job" data-job="'+j.id+'"><div class="row"><span class="pill">'+statusNames[j.status]+'</span><small class="sub">'+esc(modeName(j))+' · '+new Date(j.time).toLocaleString('zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'})+'</small></div><div class="txt clamp">'+esc(j.text)+'</div><div class="flow">'+j.steps.map((s,i)=>'<span class="'+(s.out?'done':i===j.index&&j.status==='running'?'active':'')+'">'+Team[s.who].name+(s.out?' ✓':'')+'</span>').join('')+'</div></button>';
}
function renderPanel(){
 const scroll=contents.scrollTop,opened=[...contents.querySelectorAll('details[open]')].map(el=>+el.dataset.n);
 let title='',html='';
 if(tab==='team'){
   title='团队成员';
   html='<p style="margin-bottom:14px">7 名成员 · '+(current()>=0?'1 人工作中':'全员待命')+'</p>'+Team.map(t=>'<button class="entry" data-user="'+t.id+'">'+avatar(t)+'<div class="info"><strong>'+t.name+'</strong><small>'+t.role+'</small></div><span class="state '+(current()===t.id?'light':'')+'">'+status(t)+'</span></button>').join('')
 }else if(tab==='member'){
    let t=Team[sel];title='成员工位';
    const related=Engine.jobs.filter(j=>j.steps.some(s=>s.who===sel));
    const deliveries=related.flatMap(j=>(j.files||[]).filter(f=>f.who===sel&&!f.stale&&!f.old).map(f=>({j,f})));
    const inQueue=related.filter(j=>j.status==='queued'&&j.steps.slice(j.index).some(s=>s.who===sel)).length;
    html='<div class="hero">'+avatar(t)+'<div><strong>'+t.name+'</strong><div class="minor">'+t.role+'</div></div><span class="pill" style="margin-left:auto">'+status(t)+'</span></div><p>'+t.bio+'</p>'+(localHost?'<p class="light">工具 · '+esc(Workspace.tools[sel]||'载入中')+'</p>':'')+'<button class="primary wide" data-assign="'+sel+'">'+ic('send')+'分派给 '+t.name+'</button><div class="row"><button class="secondary" data-user="'+((sel+6)%7)+'">'+ic('left')+'上个工位</button><button class="secondary" data-act="team">团队</button><button class="secondary" data-user="'+((sel+1)%7)+'">下个工位'+ic('right')+'</button></div><h3>最近任务</h3>'+(related.slice(0,4).map(card).join('')||'<p>该成员还没有接到任务。</p><button class="entry" data-example="'+sel+'" style="margin-top:12px">'+ic('spark')+'<span class="info" style="font-size:14px">'+examples[sel]+'</span></button>')
    if(inQueue||deliveries.length){
      html+='<h3>排队 '+inQueue+' · 当前版文件 '+deliveries.length+'</h3>'+deliveries.slice(0,5).map(({j,f})=>'<button class="entry" data-job="'+j.id+'">'+ic('save')+'<span class="info">'+esc(f.name)+'<small>查看任务并下载 · '+f.size+' B</small></span></button>').join('')
    }
 }else if(tab==='jobs'){
   title='任务板';
   let jobs=Engine.jobs.filter(j=>filter==='all'||(filter==='active'?['running','queued','paused','waiting','review'].includes(j.status):j.status==='done'));
   html='<div class="modes">'+[['all','全部'],['active','进行中'],['done','已完成']].map(([v,n])=>'<button data-filter="'+v+'" class="'+(filter===v?'active':'')+'">'+n+'</button>').join('')+'</div>'+
     (jobs.map(card).join('')||'<div class="box"><h3 style="margin-top:0">这里还没有任务</h3><p>试试让全队准备一份英文演讲提纲，看看成员如何分工。</p><button class="primary wide" data-act="sample">'+ic('play')+(prefs.model?'填写示例':'运行协作演示')+'</button></div>')+
     (jobs.length?'<button class="secondary wide" data-act="sample" style="margin-bottom:10px">'+ic('play')+(prefs.model?'填写示例':'运行协作演示')+'</button>':'')+'<button class="secondary wide" data-assign="-1">'+ic('plus')+'新建任务</button><p class="sub" style="margin-top:16px">演示保存在浏览器，工具和模型任务保存在本机服务。关闭网页后本机服务继续运行。</p>'
 }else if(tab==='detail'){
    const j=Engine.jobs.find(x=>x.id===jobId);if(!j){openTab('jobs');return}
    title='<button class="iconbtn" data-act="jobs" title="返回任务板">'+ic('left')+'</button>任务详情';
    html='<div class="row"><span class="pill">'+statusNames[j.status]+'</span><small>'+esc(modeName(j))+' · '+j.index+' / '+j.steps.length+' 步</small></div><div class="txt">'+esc(j.text)+'</div>';
    if(j.real)html+=Workspace.detail(j);
    else {
    if(!j.model)html+='<p class="sub">演示模式使用预设模板，未调用 AI 或外部工具。</p>';
    if(j.error)html+='<p class="danger">'+esc(j.error)+'</p>';
    if(['running','queued','paused'].includes(j.status))html+='<button class="secondary danger" data-act="stop">取消任务</button> ';
    if(['paused','failed'].includes(j.status))html+='<button class="primary" data-act="resume">继续执行</button>';
    if(j.status==='done')html+='<h3>'+(j.model?'交付成果':'示例成果')+'</h3><div class="box txt">'+esc(j.steps.at(-1).out)+'</div><div class="line"><button class="secondary" data-act="copy">'+ic('copy')+'复制</button><button class="secondary" data-act="save">'+ic('save')+'导出 Markdown</button></div>';
    html+='<h3>工作记录</h3>'+j.steps.map((s,i)=>'<details data-n="'+i+'" '+(opened.includes(i)?'open':'')+'><summary>'+Team[s.who].name+' · '+s.stage+'<small>'+(s.out?'完成':j.index===i?statusNames[j.status]:j.status==='cancelled'?'已取消':'等待')+'</small></summary><p>'+esc(s.out||'尚无输出')+'</p></details>').join('');
    if(!['running','queued'].includes(j.status))html+='<div class="row"><button class="secondary" data-act="again">编辑并重做</button><button class="secondary danger" data-act="remove">删除记录</button></div>'
    }
 }else if(tab==='inputs'){
    title='本次任务资料';html=Workspace.inputs()
 }else if(tab==='settings'){
   title='运行设置';
   html='<div class="modes">'+(localHost?'<button class="'+(prefs.tools&&!prefs.model?'active':'')+'" data-act="tools">真实工具</button>':'')+'<button class="'+(!prefs.model&&!prefs.tools?'active':'')+'" data-act="demo">演示模式</button><button class="'+(prefs.model?'active':'')+'" data-act="local">本机 AI</button></div><p>'+(prefs.model?'使用 '+esc(prefs.model==='auto'?'自动调度':prefs.model)+'。可点名或全队协作，查看每步的实际模型、工具和耗时。':prefs.tools?'本机代码执行，离线可用。':'演示任务使用本地预设模板，方便体验分工和交接。')+'</p><h3>本机 Ollama</h3>';
   if(localHost)html+=AIControl.panel();
   else html+='<p id="localTip">此预览仅提供演示模式。要接入本地模型，请在电脑上解压独立版并运行 Start-Office.cmd，然后从这里选择已安装的模型。</p>';
   if(localHost)html+=Workspace.settings();
   html+='<h3>画面</h3><label class="row">显示成员姓名<input type="checkbox" data-pref="names" '+(prefs.names?'checked':'')+'></label><label class="row">角色动作与镜头过渡<input type="checkbox" data-pref="motion" '+(prefs.motion?'checked':'')+'></label><h3>操作</h3><p>拖动画面旋转，滚轮或双指缩放。点击人物或姓名进入工位，点击办公室回到全景。输入框留空时点分派可填入示例。</p><p class="sub" style="margin-top:18px">Orbit v1.0-rc6 · '+scene.renderer+' · 独立运行</p>'
 }
 $('#title').innerHTML=title;contents.innerHTML=html;contents.scrollTop=scroll
}
function setPrefs(){if(!save('settings',prefs))notify('当前浏览器无法保存设置');$('#modeText').textContent=prefs.model?'模型已选':prefs.tools?'真实工具':'演示模式';scene.refresh();if(tab==='settings')renderPanel()}
$('#panel').onchange=e=>{const n=e.target;if(n.id==='revision')return;if(n.dataset.index!=null){const j=Engine.jobs.find(x=>x.id===jobId);Workspace.api('action',{id:j.id,rev:j.rev,action:'assign',who:+n.value,index:+n.dataset.index}).then(()=>Workspace.sync()).catch(e=>notify(e.message));return}if(n.dataset.draft!=null){Workspace.uploads[+n.dataset.draft].draft=n.checked;return}if(n.id==='prefWho'){$('#preference').value=Workspace.memory[n.value]||'';return}if(n.id==='topic')return;if(n.id==='project'||n.id==='preference')return;if(n.dataset.pref)prefs[n.dataset.pref]=n.checked;else if(n.id==='models'){prefs.model=n.value;prefs.modeChosen=true;prefs.tools=true}setPrefs()};
async function detect(){
 if(!localHost){$('#localTip').style.color='var(--mint)';$('#localTip').scrollIntoView({block:'nearest'});notify('请在电脑独立版中连接模型');return}
 return AIControl.refresh(true)
}
$('#panel').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 const {user,assign,example,job,filter:f,act}=b.dataset;
 if(user!=null)return openTab('member',+user);
 if(assign!=null){openTab('home');choose(+assign);p.focus();return}
 if(example!=null)return sampleTask(+example);
 if(job)return openTab('detail',job);
 if(f){filter=f;contents.scrollTop=0;renderPanel();return}
 let j=Engine.jobs.find(x=>x.id===jobId);
 if(b.dataset.op)return Workspace.action(b,j).catch(e=>notify(e.message));
 switch(act){
 case 'team':case 'jobs':openTab(act);break;
 case 'local':detect();break;
 case 'tools':case 'demo':prefs.modeChosen=true;prefs.tools=act==='tools';prefs.model='';setPrefs();break;
 case 'sample':if(prefs.model)sampleTask(-1);else{openTab('home');Engine.add(examples[0],-1,'')}break;
 case 'stop':Engine.stop(jobId);break;
 case 'resume':Engine.resume(jobId);break;
 case 'again':openTab('home');choose(j.target);p.value=j.text;autosize();p.focus();break;
 case 'remove':b.textContent='确认删除';b.dataset.act='confirm';break;
 case 'confirm':Engine.remove(jobId);if(tab!=='jobs')openTab('jobs');break;
 case 'copy':copyText((j.model?'':'【演示模板】\n')+j.steps.at(-1).out);break;
 case 'save':{
  const md='# Orbit · '+modeName(j)+'\n\n'+j.text+'\n\n'+(j.model?'':'演示记录，仅含预设模板。\n\n')+j.steps.map(s=>'## '+Team[s.who].name+' · '+s.stage+'\n\n'+s.out).join('\n\n');
  let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([md],{type:'text/markdown;charset=utf-8'}));a.download='Orbit-'+j.id+'.md';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),3000);break}
 }
};
async function copyText(t){
 try{await navigator.clipboard.writeText(t);notify('已复制')}catch{const a=document.createElement('textarea');a.value=t;document.body.append(a);a.select();const ok=document.execCommand('copy');a.remove();notify(ok?'已复制':'请长按成果文字复制')}
}
function refresh(ok=true){
 if(!ok&&!saveError){saveError=true;notify('本地存储空间不足，请导出重要成果。')}
 const n=Engine.jobs.filter(j=>['queued','paused','running','waiting','review'].includes(j.status)).length;
 $('#count').hidden=!n;$('#count').textContent=n;scene.active(current(),Team.map(status));
 const run=Workspace.active();const show=run||Engine.jobs.find(x=>x.id===lastActive)||Engine.jobs.find(x=>x.status==='paused');
 if(run)lastActive=run.id;
 const bar=$('#activity');bar.hidden=!show||show.id===dismissed;
 if(show){
  const step=show.steps[show.index];
  const label=esc(modeName(show))+' · '+(current()>=0?Team[step.who].name+' '+step.stage+' '+(show.index+1)+'/'+show.steps.length:statusNames[show.status]+' · 查看任务');
  bar.innerHTML='<span class="led"></span><button id="now">'+label+'</button><button class="iconbtn" id="hideActivity" aria-label="收起提示">'+ic('close')+'</button>';
  $('#now').onclick=()=>openTab('detail',show.id);
  $('#hideActivity').onclick=()=>{dismissed=show.id;bar.hidden=true}
 }
 if(['jobs','detail','team','member'].includes(tab))renderPanel();
}
Engine.onupdate=refresh;
setPrefs();refresh();
Workspace.restore();
if(localHost){Workspace.init();AIControl.init()}
