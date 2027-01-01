'use strict';
const AIControl={
 info:null,
 health(){
   const d=this.info;
   if(!d)return '<small>正在检查项目内的推理服务…</small>';
   if(!d.connected)return '<p class="danger">未连接 · '+esc(d.error||'请重启 ORBIT')+'</p><small>真实工具可离线使用。尚未安装请运行 Install-AI.cmd。</small>';
   const h=d.hardware,live=d.loaded[0],gib=n=>n==null?'未知':(n/1024).toFixed(1)+' GiB';
   return '<div class="row"><b class="light"><span class="led"></span> 已连接</b><small>127.0.0.1:'+d.port+'</small></div>'+
     '<p>Ollama '+esc(d.version)+' · 本地权重 '+d.models.length+' 个 · 云端关闭</p>'+
     '<p class="ai-state">'+esc(live?'已加载 '+live.model:'当前无驻留模型')+'</p>'+
     (live?'<small>模型显存 '+Math.round((live.vram||0)/1048576)+' MiB · 上下文 '+esc(live.context??'未知')+'</small>':'')+
     '<p>'+esc(h.gpu||'显卡未知')+'</p><small>显存可用 '+gib(h.free_vram)+' / '+gib(h.vram)+' · GPU '+(h.gpu_pct==null?'未知':h.gpu_pct+'%')+'</small>'+
     '<p>'+esc(h.cpu)+'</p><small>内存可用 '+gib(h.free_ram)+' / '+gib(h.ram)+'</small>'
 },
 panel(){
   return '<section id="ai-health" class="box" aria-live="polite">'+this.health()+'</section>'+
     '<button class="secondary wide" data-act="local" '+(checking?'disabled':'')+'>'+(checking?'正在检测…':this.info&&!this.info.connected?'启动并重新检测独立模型':'重新检测本地模型')+'</button>'+
     (models.length?'<label class="minor">模型调度<select id="models" aria-label="选择模型"><option value="">仅使用工具</option><option value="auto" '+(prefs.model==='auto'?'selected':'')+'>自动 · 轻量 2B / 复杂 4B</option>'+
       models.map(m=>'<option '+(m===prefs.model?'selected':'')+' value="'+esc(m)+'">'+esc(m)+'</option>').join('')+'</select></label><p class="sub">七名成员串行共享一个模型。自动模式优先复用已加载的 4B，资源不足时回退。</p>':'')
 },
 async refresh(activate=false){
    if(checking)return;
    checking=true;
    const prev=models.join();
    try{
      const retry=activate&&this.info&&!this.info.connected;
      const r=retry?await fetch('/api/reconnect',{method:'POST',headers:{'X-Orbit':'1','Content-Type':'application/json'},body:'{}'}):await fetch('/api/ai',{headers:{'X-Orbit':'1'}});
      this.info=await r.json();
      models=this.info.models||[]
    }catch{models=[];this.info={connected:false,error:'本机服务不可达'}}
    finally{checking=false}
    if(activate&&models.length){prefs.modeChosen=true;prefs.model=prefs.model&&models.includes(prefs.model)?prefs.model:'auto';prefs.tools=true;setPrefs()}
    else if(!prefs.modeChosen&&models.length&&!prefs.model){prefs.model='auto';prefs.tools=true;setPrefs()}
    else if(tab==='settings'&&prev!==models.join())renderPanel();
    if($('#ai-health'))$('#ai-health').innerHTML=this.health();
    if(prefs.model)$('#modeText').textContent=models.length?(prefs.model==='auto'?'自动 AI':'本机 AI'):'AI 未就绪'
 },
 init(){
   this.refresh();
   setInterval(()=>{if(!document.hidden&&tab==='settings')this.refresh()},6500)
 },
 trace(s){
   const d=s.metrics;
   if(!d)return '';
   const v=d.loaded?.find(m=>m.model===d.model)?.vram;
   return '<p class="light">'+esc(d.reason)+(d.attempts?.length>1?' · 推理尝试 '+d.attempts.length+' 次':'')+(d.switch_ms?' · 切换释放 '+d.switch_ms+' ms':'')+' · 首个非空片段 '+(d.first_ms??'未知')+' ms · '+(d.tokens_s??'未知')+' tokens/s'+(v!=null?' · 模型显存 '+Math.round(v/1048576)+' MiB':'')+'</p>'
 }
};
