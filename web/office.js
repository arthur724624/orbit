/* Standalone stage, with a CSS-pixel camera and clickable projected nameplates. */
function makeOffice(onPick) {
 const T=THREE,view=document.getElementById('view'),scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,.1,140);
 const sky=document.createElement('canvas');sky.style='position:absolute;inset:0;width:100%;height:100%;pointer-events:none';view.before(sky);
 let renderer=null, fallback=null;
 try{if(new URLSearchParams(location.search).has('canvas'))throw Error('Canvas');const ctx=view.getContext('webgl2',{alpha:true,antialias:true})||view.getContext('webgl',{alpha:true,antialias:true});if(ctx)renderer=new T.WebGLRenderer({canvas:view,context:ctx,alpha:true,antialias:true})}catch{}
 if(!renderer)fallback=view.getContext('2d');
 let seed=569;const rnd=()=>((seed=seed*16807%2147483647)/2147483647);
 function skyline(w,h){
  seed=75682;const d=Math.min(devicePixelRatio,1.6);sky.width=w*d;sky.height=h*d;const p=sky.getContext('2d');p.scale(d,d);
  let g=p.createLinearGradient(0,0,0,h);[[0,'#090e32'],[.12,'#243779'],[.23,'#7258ad'],[.335,'#e989a7'],[.41,'#393e84'],[.68,'#121c43'],[1,'#060c20']].forEach(([o,c])=>g.addColorStop(o,c));
  p.fillStyle=g;p.fillRect(0,0,w,h);
  function halo(x,y,s,c){let a=p.createRadialGradient(x,y,0,x,y,s);a.addColorStop(0,c);a.addColorStop(1,'transparent');p.fillStyle=a;p.fillRect(x-s,y-s,s*2,s*2)}
  halo(w*.79,h*.29,h*.26,'#ff989f80');
  for(let i=0;i<450;i++){p.fillStyle='rgba(215,228,255,'+rnd()*.8+')';p.fillRect(rnd()*w,rnd()*h*.31,rnd()*1.75,.9+rnd())}
  for(let i=0;i<36;i++){let x=rnd()*w,y=h*(.14+rnd()*.16);p.fillStyle='rgba(255,173,223,'+.12*rnd()+')';p.beginPath();p.ellipse(x,y,25+rnd()*110,.6+rnd()*2.8,-.04,0,Math.PI*2);p.fill()}
  let mx=w*.745,my=h*.188,rad=h*.025;halo(mx,my,rad*3.6,'#ffcbe852');p.beginPath();p.arc(mx,my,rad,0,6.29);p.fillStyle='#fff0dc';p.fill();
  for(let i=0;i<4;i++){
   let scale=Math.min(h/850,w/780);scale=Math.max(.63,scale);
   for(let x=-10;x<w;){
    let b=(14+rnd()*50)*scale*(.7+i*.25),y=h*(.238+.047*i-rnd()*.079);
    if(i===1&&rnd()<.2)y-=h*.07;
    if(i===2&&(x<w*.17||x>w*.84))y-=h*.115;
    let color=['#56549a','#343e79','#202f5b','#101c3c'][i];p.fillStyle=color;p.fillRect(x,y,b,h*.77);
    if(rnd()<.55){p.fillRect(x+b*.2,y-7,b*.6,7);p.fillRect(x+b*.45,y-24,1,24);p.fillStyle='#ff9ab8';p.fillRect(x+b*.45,y-25,2,2)}
    p.fillStyle='#b3b6ff17';p.fillRect(x,y,b*.23,h*.7);
    if(rnd()<.4){p.fillStyle=rnd()>.5?'#89eafa9c':'#f091f492';p.fillRect(x,y,b,1.8);if(rnd()<.48)p.fillRect(x+1,y,1.5,h*.39)}
    for(let dy=y+6;dy<h*.79;dy+=8*scale)for(let dx=x+3;dx<x+b-3;dx+=6*scale){
      if(rnd()<.52)continue;p.globalAlpha=rnd()*.66+.18;
      p.fillStyle=['#c6e2ff','#6a96ff','#ffbea3','#f7dca9','#b49afb','#66faff'][Math.floor(rnd()*6)];p.fillRect(dx,dy,2.5*scale,(2+rnd()*2)*scale)
    }p.globalAlpha=1;x+=b+2+rnd()*6;
   }
  }
  g=p.createLinearGradient(0,h*.3,0,h*.79);g.addColorStop(0,'#17256310');g.addColorStop(1,'#070f29');p.fillStyle=g;p.fillRect(0,h*.3,w,h*.72)
 }
 const UX=new T.Vector3(0,1,0),root=new T.Group();scene.add(root);
 const cube=new T.BoxGeometry(),faces=[.69,.80,1,.40,.9,.64];
 let vcols=[];
 for(let f=0;f<6;f++)for(let i=0;i<4;i++){let c=faces[f]*(i>1?.88:1);vcols.push(c,c,c)}
 cube.setAttribute('color',new T.Float32BufferAttribute(vcols,3));
 const mats=new Map(),boxShapes=new Map();
 function basic(c,shade=true){const key=c+':'+shade;if(!mats.has(key))mats.set(key,new T.MeshBasicMaterial({color:c,vertexColors:shade}));return mats.get(key)}
 function group(parent,x=0,y=0,z=0){let a=new T.Group();parent.add(a);a.position.set(x,y,z);return a}
 function mesh(parent,geo,mat,x,y,z){let a=new T.Mesh(geo,mat);a.position.set(x,y,z);parent.add(a);return a}
 function box(parent,x,y,z,w,h,d,c,lit=false){
   let b=mesh(parent,cube,basic(c,!lit),x,y,z);b.scale.set(w,h,d);return b
 }
 function cylinder(p,x,y,z,rt,rb,h,c,sides=10){
   let key=[rt,rb,h,sides].join(',');
   if(!boxShapes.has(key)){
     const geo=new T.CylinderGeometry(rt,rb,h,sides,1,false),norm=geo.attributes.normal;let cs=[];
     for(let i=0;i<norm.count;i++){let f=.7+.22*norm.getY(i)+.16*norm.getZ(i)-.12*norm.getX(i);cs.push(f,f,f)}
     geo.setAttribute('color',new T.Float32BufferAttribute(cs,3));boxShapes.set(key,geo)
   }
   return mesh(p,boxShapes.get(key),basic(c),x,y,z)
 }
 function texture(w,h,draw){let a=document.createElement('canvas');a.width=w;a.height=h;draw(a.getContext('2d'),w,h);let t=new T.CanvasTexture(a);t.colorSpace=T.SRGBColorSpace;return t}
 const radial=texture(128,128,p=>{const g=p.createRadialGradient(64,64,0,64,64,64);g.addColorStop(0,'#fff');g.addColorStop(.4,'#ffffff8a');g.addColorStop(1,'#ffffff00');p.fillStyle=g;p.fillRect(0,0,128,128)});
 const quad=new T.PlaneGeometry();
 function patch(parent,x,y,z,w,h,c,a,vertical=false,tex=radial){
  let b=mesh(parent,quad,new T.MeshBasicMaterial({map:tex,color:c,transparent:true,depthWrite:false,opacity:a,side:T.DoubleSide}),x,y,z);b.scale.set(w,h,1);if(!vertical)b.rotation.x=-Math.PI/2;b.renderOrder=c==='#000418'?1:2;return b
 }
 const light=(p,x,y,z,w,h,c,a=.5)=>patch(p,x,y,z,w,h,c,a,true);
 const shade=(p,x,y,z,w,h,a=.86)=>patch(p,x,y,z,w,h,'#000418',a);
 function strip(p,x,y,z,w,h,d,c){
   const b=box(p,x,y,z,w,h,d,c,true);
   if(w>d){light(p,x,y,z+.012,w*1.25,h*8+.26,c,.6);if(y>0)patch(p,x,y-.04,z,w*1.24,.97,c,.22)}
   return b
 }
 const sign=texture(1024,178,(p,w,h)=>{
   p.strokeStyle='#80ffea';p.fillStyle='#ecfffe';p.shadowColor='#36ffd6';p.shadowBlur=16;
   p.lineWidth=10;p.beginPath();p.arc(120,90,52,0,Math.PI*2);p.stroke();p.lineWidth=6;p.beginPath();p.ellipse(120,90,88,24,-.54,0,Math.PI*2);p.stroke();
   p.beginPath();p.arc(176,29,9,0,Math.PI*2);p.fill();p.font='bold 122px Arial, sans-serif';p.textBaseline='middle';p.fillText('O R B I T',265,99,735)
 });
 let room,people=[],compact,W,H,dirty=true,focused=-1,busy=-1;
 const labels=Team.map(t=>{let b=document.createElement('button');b.style.setProperty('--c',t.color);b.className='tag';b.innerHTML='<span class="led"></span>'+t.name+'<em></em>';b.title=t.role;b.onclick=()=>onPick(t.id);document.querySelector('#names').append(b);return b});
 function plant(p,x,y,z,size){
  const a=group(p,x,y,z);a.scale.setScalar(size);shade(a,0,.012,0,1.45,1.18);
  cylinder(a,0,.38,0,.46,.35,.76,'#6679a1',8);cylinder(a,0,.74,0,.47,.47,.12,'#91a7c5',8);
  cylinder(a,0,.81,0,.4,.41,.025,'#1b2439',8);
  for(let i=0;i<13;i++){
    let stem=group(a,0,.8,0);stem.rotation.y=2.4*i;let h=.56+rnd()*.84;
    const l=box(stem,.17,.42*h,0,.24,h,.25,['#4dbc9f','#239681','#66dc9b','#339b9d','#4dcca5'][i%5]);l.rotation.z=-(.24+rnd()*.79);
    if(i%2===0)box(stem,.34,.84*h,0,.21,.22,.215,'#68eab0')
  }
 }
 function rack(x,z){
   let r=group(room,x,0,z);shade(r,0,.012,0,2.3,2);
   box(r,0,1.25,0,1.12,2.5,1.02,'#394873');box(r,0,1.24,.52,.97,2.32,.04,'#101934');
   for(let k=0;k<6;k++){
      let y=.32+k*.36;box(r,0,y,.555,.89,.29,.05,'#273961');
      for(let n=0;n<4;n++)box(r,-.33+n*.1,y,.59,.032,.103,.02,'#0c1a32');
      box(r,.29,y,.59,.14,.045,.025,k%2?'#5ff7c3':'#858aff',true)
   }
   strip(r,0,2.52,0,1.1,.036,.13,'#71efe6')
 }
 function desk(a,t,main){
   const c=t.color,w=main?3.83:3.23;
   shade(a,.05,.014,.55,w*1.58,3.18);patch(a,0,.024,1,w*1.22,1.72,c,.31);
   for(let k of [-1,1]){
    box(a,k*(w*.5-.23),.455,.59,.17,.9,1.12,'#25355a');box(a,k*(w*.5-.23),.07,.59,.28,.13,1.3,'#60729a');
    box(a,k*(w*.5-.23),.455,1.165,.063,.63,.023,c,true);
   }
   box(a,0,.68,.96,w-.53,.45,.13,'#1b2545');box(a,0,.965,.58,w,.16,1.39,'#64739a');
   box(a,0,1.047,.58,w-.035,.025,1.37,'#95a3bf');
   box(a,0,.91,1.284,w-.12,.049,.029,'#283a5a');strip(a,0,.917,1.302,w-.28,.026,.021,c);
   box(a,0,1.065,.33,1.47,.014,.48,'#303a53');
   for(let i=0;i<3;i++)for(let k=0;k<10;k++)box(a,-.53+k*.115,1.083,.178+i*.12,.097,.018,.086,(i+k)%6===0?c:'#b3cbe4');
   const mon=group(a,main?-.54:-.26,1.06,.88);mon.rotation.y=main?-.23:-.17;
   function monitor(p,sz){
     shade(p,0,.011,0,1.6,.58);box(p,0,.04,0,.49,.065,.31,'#202e4c');
     box(p,0,.26,0,.093,.46,.081,'#526380');
     box(p,0,.58,0,1.46*sz,.84*sz,.095,'#0e162d');box(p,0,.59,.063,1.38*sz,.76*sz,.047,'#283b60');
     box(p,0,.575,.094,1.25*sz,.635*sz,.026,'#1c2a48');
     box(p,0,.585,.114,.128,.128,.02,c,true).rotation.z=Math.PI/4;light(p,0,.582,.134,.75,.57,c,.38);
     box(p,0,.58,-.06,1.39*sz,.76*sz,.04,c,true);
     light(p,0,.58,-.09,2.3,1.38,c,.26)
   }
   monitor(mon,1);
   if(main){const b=group(a,.805,1.06,.8);b.rotation.y=.44;monitor(b,.76)}
   const x=main?1.55:1.08;
   shade(a,x,1.071,.75,.65,.5);
   cylinder(a,x,1.231,.75,.14,.116,.33,'#e7edff');cylinder(a,x,1.403,.75,.117,.117,.012,'#4b3033');
   box(a,x+.152,1.244,.75,.08,.148,.05,'#c1d1ee');
   if(t.id%2===0||main)plant(a,-w*.5+.28,1.078,.51,.267);
   else for(let k=0;k<3;k++)box(a,-1.285,1.1+k*.091,.52,.38,.082,.59,['#394666',c,'#e3e9fa'][k]).rotation.y=.13*k;
   box(a,.884,1.1,.29,.17,.067,.23,'#394663');
 }
 function employee(a,t){
   const c=t.color,s=t.skin,h=t.hair,i=t.id;
   const base=group(a,0,0,-.61);
   shade(base,0,.018,0,2.38,2);
   cylinder(base,0,.34,.05,.077,.093,.57,'#1c2841');
   for(let k=0;k<5;k++){let f=group(base);f.rotation.y=k*1.256;box(f,0,.13,.32,.115,.085,.63,'#263458');box(f,0,.078,.57,.128,.134,.155,'#111731')}
   box(base,0,.59,0,1.13,.21,.91,'#26355a');
   box(base,0,1.19,-.43,1.26,1.51,.23,'#202b4e');box(base,0,1.29,-.29,1.04,1.28,.09,'#3f5079');
   for(let k of [-1,1]){
    box(base,.244*k,.717,.31,.36,.33,.88,'#222b4a');box(base,.244*k,.475,.67,.35,.54,.33,'#263652');
    box(base,.244*k,.22,.764,.39,.23,.6,'#7584a1');
    box(base,.62*k,.932,0,.133,.115,.79,'#424e73')
   }
   box(base,0,1.26,0,.954,.911,.67,c);
   box(base,0,1.65,.088,.41,.118,.53,'#ecf2ff');
   box(base,0,1.38,.336,.044,.5,.025,'#f2f4ff');
   const arms=[];
   for(let k of [-1,1]){
    const joint=group(base,.565*k,1.468,.07);
    box(joint,0,-.164,.208,.25,.282,.657,c).rotation.x=.62;
    box(joint,0,-.302,.582,.245,.237,.405,c);
    box(joint,0,-.309,.867,.225,.203,.232,s);arms.push(joint)
   }
   const head=group(base,0,1.722,.068);
   box(head,0,.486,.02,1.065,.988,.954,s);
   box(head,0,1,-.045,1.167,.327,1.081,h);
   box(head,0,.612,-.405,1.137,.713,.334,h);
   for(let k of [-1,1]){
    box(head,k*.52,.735,-.033,.127,.5,.84,h);
    box(head,k*.542,.4,-.027,.164,.256,.25,s);
    box(head,k*.355,.246,.505,.131,.066,.015,'#ed9077')
   }
   box(head,i%2?.302:-.32,.823,.483,.374,.243,.135,h);
   box(head,i%2?.057:-.074,.874,.483,.181,.164,.135,h);
   const eyes=[];
   for(let k of [-1,1]){
      eyes.push(box(head,.231*k,.464,.52,.124,.176,.052,'#15162c'));
      box(head,.23*k,.643,.513,.148,.03,.02,'#4e2d36')
   }
   box(head,0,.213,.507,.133,.028,.024,'#813c42');
   if([0,1,5].includes(i)){
     const band=i===1?'#19172f':'#253555';
     box(head,0,1.194,-.057,1.284,.109,.225,band);
     for(let k of [-1,1]){
       box(head,k*.606,.94,-.057,.075,.538,.207,band);
       box(head,k*.63,.556,-.034,.241,.468,.434,band);
       box(head,k*.698,.558,-.025,.169,.304,.291,c,true)
     }
     if(i===1)for(let k of [-1,1]){box(head,k*.421,1.297,.071,.23,.202,.23,h).rotation.z=.785;box(head,k*.421,1.296,.196,.143,.122,.033,c).rotation.z=.785}
   }
   if(i===3||i===1){box(head,0,.272,-.496,1.23,1.32,.356,h);box(head,-.546,.315,-.105,.122,.84,.34,h)}
   if(i===3){box(head,.37,1.21,-.26,.437,.4,.5,h);box(head,-.422,.802,.564,.166,.166,.041,'#ffefa1').rotation.z=.785}
   if([2,6].includes(i)){
     for(let k of [-1,1]){
       for(let j of [-1,1]){box(head,k*.236,.464+j*.132,.57,.409,.041,.042,'#282334');box(head,k*.236+j*.19,.464,.57,.042,.297,.042,'#282334')}
     }
     box(head,0,.483,.57,.09,.04,.04,'#282334')
   }
   if(i===4||i===5){box(head,0,1.088,-.077,1.216,.304,1.138,c);box(head,0,.975,.561,1.17,.095,.373,c);box(head,0,1.106,.502,.177,.157,.019,'#f6f6ed')}
   if(i===6)for(let k=0;k<3;k++)box(head,.28-k*.202,1.186,-.032,.222,.159,.791,h).rotation.z=-.34;
   if(i===2)box(head,-.392,1.166,-.074,.44,.18,.884,h);
   return {head,eyes,arms}
 }
 function build(){
  if(room){
    const dispose=[];
    room.traverse(o=>{if(o.isInstancedMesh)dispose.push(o);if(o.material?.transparent)dispose.push(o.material)});
    for(const o of dispose)o.dispose();root.remove(room)
  }
  room=group(root);people=[];seed=29;
  const w=compact?12.1:19.45,d=compact?19.18:11.21,back=-d/2;
  box(room,0,-.46,0,w+.19,.75,d+.24,'#172445');
  box(room,0,-.16,0,w+.23,.16,d+.28,'#455f91');
  box(room,0,-.069,0,w,.134,d,'#24365c');
  const n=compact?8:14,m=compact?15:9;
  for(let i=0;i<n;i++)for(let j=0;j<m;j++)box(room,-w/2+(i+.5)*w/n,-.014,back+(j+.5)*d/m,w/n-.024,.029,d/m-.024,(i+j)%2?'#2f4268':'#2d4065');
  strip(room,0,-.26,d/2+.139,w+.19,.069,.02,'#64f4fa');
  strip(room,0,.025,back+.32,w-.32,.045,.097,'#5bfaff');
  patch(room,0,.032,back+.18,w*1.5,3.04,'#44e1ff',.43);
  box(room,0,.32,back,w,.63,.192,'#19294e');
  box(room,0,.667,back,w,.083,.21,'#718bb3');
  for(let k of [-1,1]){
    let X=k*w*.5;
    for(let fraction of [1,.64,.245]){
      let x=X*fraction;
      box(room,x,3.86,back,.127,7.76,.14,'#222e52');
      box(room,x-.044,3.86,back+.08,.023,7.76,.015,'#5f74a3')
    }
    box(room,X,.39,0,.158,.79,d,'#253a65');box(room,X,.82,0,.184,.087,d,'#8a91b6');
    box(room,X,.879,0,.105,.042,d,k<0?'#b69cff':'#7af2ef',true);
    patch(room,X-k*.126,.026,0,2.12,d*1.5,k<0?'#bc68ff':'#3bdafa',.42);
    let l=compact?5.2:8.66;
    rack(k*l,back+1.17);plant(room,k*(l+.11),.015,back+2.71,compact?.81:1.08);
    plant(room,k*(l-.01),.017,d/2-.94,compact?.86:1.21);
    if(!compact){
     box(room,X-k*.81,.43,0,1.14,.84,1.87,'#485783');box(room,X-k*.81,.898,0,1.24,.106,1.96,'#768aac');
     for(let j=0;j<3;j++)box(room,X-k*.81,.24+.24*j,.948,.985,.166,.055,'#203252');
     plant(room,X-k*.81,.965,-.288,.61);for(let j=0;j<3;j++)box(room,X-k*.81,.99+j*.084,.48,.68,.078,.45,['#ffa96f','#303873','#93e3f0'][j])
    }
  }
  if(!compact||H>745){
   box(room,0,3.251,back+.126,4.52,1.025,.124,'#152443');
   box(room,0,3.785,back+.127,4.55,.042,.142,'#75b9cc');
   const board=patch(room,.135,3.255,back+.203,4.18,.812,'#ffffff',1,true,sign);board.renderOrder=5;
   for(let k of [-1,1])strip(room,k*3.59,3.265,back+.06,2.17,.04,.043,'#5df9fc');
  }
  const spots=compact?[[0,4.44],[-2.58,-6.61],[2.58,-6.61],[3.92,-.06],[-3.92,-.06],[0,-.06],[null,0]]:
  [[0,2.94],[-5.89,-2.62],[-1.98,-2.62],[1.98,-2.62],[5.89,-2.62],[-4.77,2.94],[4.77,2.94]];
  if(compact){spots[0]=[-2.43,6.56];spots[6]=[2.48,6.56]}
  for(const t of Team){
    let [x,z]=spots[t.id];const a=group(room,x,.024,z);a.rotation.y=-x*.031;
    const mat=patch(a,0,.017,-.16,4.12,3.61,t.color,.22);
    const ring=patch(a,0,.03,-.17,4.22,3.66,t.color,.46);ring.visible=false;
    desk(a,t,t.id===0);const body=employee(a,t);
    people.push({a,x,z,mat,ring,...body,anchor:group(a,0,3.32,-.51)});
  }
  if(renderer){for(const p of people)batch(p.a);batch(room)}
  dirty=true
 }
 // Instance furniture and fixed ornamentation, leaving the articulating parts separate.
 function batch(container){
  const dynamic=new Set();for(const p of people)for(const item of [p.head,...p.arms])item.traverse(o=>dynamic.add(o));
  const lists=new Map();room.updateMatrixWorld(true);const inv=container.matrixWorld.clone().invert();
  container.traverse(o=>{if(o.isMesh&&!o.isInstancedMesh&&!dynamic.has(o)&&o.geometry===cube&&o.material.vertexColors){
     const k=o.geometry.uuid;if(!lists.has(k))lists.set(k,[]);lists.get(k).push(o)
  }});
  for(const list of lists.values()){
    const inst=new T.InstancedMesh(cube,basic('#ffffff'),list.length);
    list.forEach((m,i)=>{inst.setMatrixAt(i,new T.Matrix4().multiplyMatrices(inv,m.matrixWorld));inst.setColorAt(i,m.material.color);m.parent.remove(m)});container.add(inst);
  }
 }
 let yaw=-.083,tilt=.535,zoom=1,tx=0,ty=1.34,tz=0,scale=1;
 let dyaw=yaw,dtilt=tilt,dzoom=1,px=0,py=0;
 const clamp=(a,l,h)=>Math.max(l,Math.min(a,h));
 const mobilePanel=()=>matchMedia('(max-width:700px) and (orientation:portrait)').matches;
 function resize(){
  W=view.clientWidth;H=view.clientHeight;const mini=W/H<.88;
  const density=Math.min(renderer?1.5:1.12,Math.max(1,devicePixelRatio||1));if(renderer){renderer.setPixelRatio(density);renderer.setSize(W,H,false)}
  else{view.width=W*density;view.height=H*density;fallback.setTransform(density,0,0,density,0,0)}
  skyline(W,H);if(compact!==mini){compact=mini;build();fit()}
  dirty=true
 }
 function fit(){dyaw=compact?-.025:-.083;dtilt=compact?.655:.535;dzoom=1;dirty=true}
 function look(id){
   focused=id;
   if(id<0)fit();else{dyaw=people[id].x>0?-.55:.55;dtilt=.292;dzoom=1}
   dirty=true
 }
 const sample=new T.Vector3();
 const project=(pt)=>{sample.copy(pt).project(cam);return [(sample.x+1)*W/2,(1-sample.y)*H/2,sample.z]};
 const rc=new T.Raycaster();
 function place(){
   cam.left=(-W/2-px)/scale;cam.right=(W/2-px)/scale;cam.top=(H/2+py)/scale;cam.bottom=(-H/2+py)/scale;
   cam.position.set(tx+45*Math.sin(yaw)*Math.cos(tilt),ty+45*Math.sin(tilt),tz+45*Math.cos(yaw)*Math.cos(tilt));cam.lookAt(tx,ty,tz);
   cam.updateMatrixWorld(true);cam.updateProjectionMatrix();
   room.updateMatrixWorld(true);
   for(let i=0;i<people.length;i++){
     let ob=people[i],el=labels[i],f=focused===i;
     const [x,y]=project(ob.anchor.getWorldPosition(new T.Vector3()));
     el.hidden=(!prefs.names&&!f)||(focused>=0&&!f)||x<0||x>W||y<20||y>H;
     el.style.transform='translate('+x.toFixed(1)+'px,'+y.toFixed(1)+'px) translate(-50%,-112%)';
     el.classList.toggle('sel',f);el.classList.toggle('busy',i===busy);
     const state=states[i]||'待命';
     if(el.dataset.state!==state){
       el.dataset.state=state;
       el.querySelector('em').textContent=state;
       el.title=Team[i].role+' · '+state;
     }
     ob.ring.visible=f||busy===i;ob.a.visible=focused<0||f||ob.z<people[focused].z-1;
   }
 }
 let states=[],frames=0;
 view.dataset.renderer=renderer?'WebGL':'Canvas';
 function active(i,next=[]){
   if(i===busy&&next.length===states.length&&next.every((value,n)=>value===states[n]))return;
   busy=i;states=next.slice();dirty=true
 }
 let last=0;
 function tick(t){
   requestAnimationFrame(tick);
   const rate=prefs.motion?(renderer?(busy>=0?24:30):15):1;
   if(document.hidden||(!dirty&&!prefs.motion)||(prefs.motion&&t-last<1000/rate-1))return;
   const dt=Math.min(.1,(t-last)/1000);last=t;
   const close=focused>=0,mp=mobilePanel(),focus=people[focused],speed=prefs.motion?1-Math.exp(-dt*8):1;
   const top=H<=540?48:W<=700?113:W<=850?60:72;
   const bottom=H<=540?65:W<=700?134:100;
   const usable=H-top-bottom;
   const side=close&&!mp?document.getElementById('panel').offsetWidth+20:0;
   let base=compact?Math.min(W/12.85,usable/15.58):Math.min(W/20.78,usable/9.65);
   const ratio=close?Math.min((W-side)/4.74,(mp?(H*.53-top):H-top)/4.65):base;
   let move=false;
   function slide(cur,dest){if(Math.abs(cur-dest)<.001)return dest;move=true;return cur+(dest-cur)*speed}
   yaw=slide(yaw,dyaw);tilt=slide(tilt,dtilt);zoom=slide(zoom,dzoom);
   tx=slide(tx,close?focus.x:0);tz=slide(tz,close?focus.z-.12:0);ty=slide(ty,close?1.77:compact?1.31:1.39);
   px=slide(px,-side/2);py=slide(py,close?mp?(top+H*.53)/2-H/2:top/2:(top-bottom)/2+(compact?0:base*.24));
   scale=slide(scale,Math.max(1,ratio*zoom));
   const time=t*.001;
   for(let i=0;i<people.length;i++){
     const p=people[i],work=i===busy,phase=time*1.48+i*3.99;
     p.head.rotation.y=prefs.motion?Math.sin(phase*.58)*(work?.072:.21):0;
     p.head.rotation.x=.081+(work?.096:0)+(prefs.motion?.046*Math.sin(phase):0);
     p.head.position.y=1.722+(prefs.motion?.018*Math.sin(phase*1.6):0);
     for(let k=0;k<2;k++){
       p.eyes[k].scale.y=prefs.motion&&(time+i*.83)%4.23<.127?.026:.176;
       p.arms[k].rotation.x=prefs.motion?(work?.097:.027)*Math.sin(phase*(work?10:2.1)+k*Math.PI)-.045:0
     }
     if(work)p.ring.material.opacity=.42+.146*Math.sin(phase*2)
   }
   if(dirty||move)place();
   if(renderer)renderer.render(scene,cam);else drawSoftware();
   view.dataset.frames=++frames;
   dirty=move;
 }
 const points=new Map();
 let clickStart=null,drag=null;
 function measure(){const a=[...points.values()];return a.length===2?Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y):0}
 view.onpointerdown=e=>{
  if(e.button!==0)return;view.setPointerCapture(e.pointerId);points.set(e.pointerId,{x:e.clientX,y:e.clientY});
  clickStart=points.size===1?{x:e.clientX,y:e.clientY}:null;drag={x:e.clientX,y:e.clientY,d:measure()}
 };
 view.onpointermove=e=>{
  if(!points.has(e.pointerId))return;
  points.set(e.pointerId,{x:e.clientX,y:e.clientY});const d=measure(),dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(d&&drag.d)enlarge(d/drag.d);
  else if(points.size===1){
    dyaw=clamp(dyaw-dx*.0065,-1.06,1.06);dtilt=clamp(dtilt+dy*.005,.15,1.24);dirty=true
  }
  drag={x:e.clientX,y:e.clientY,d};
  if(clickStart&&Math.hypot(clickStart.x-e.clientX,clickStart.y-e.clientY)>5)clickStart=null;
 };
 function release(e){
  points.delete(e.pointerId);if(points.size){drag={...[...points.values()][0],d:0}}
  if(clickStart&&e.type==='pointerup'){
   rc.setFromCamera({x:e.clientX/W*2-1,y:1-e.clientY/H*2},cam);
   const hits=rc.intersectObjects(people.filter(p=>p.a.visible).map(p=>p.a),true).filter(h=>h.object.geometry!==quad);
   if(hits.length){
     let obj=hits[0].object;while(obj.parent&&obj.parent!==room)obj=obj.parent;
     let i=people.findIndex(p=>p.a===obj);if(i>=0)onPick(i);
   }else{
    let near=people.map((p,id)=>{let [x,y]=project(new T.Vector3(p.x,1.62,p.z));return [id,Math.hypot(x-e.clientX,y-e.clientY)]}).sort((a,b)=>a[1]-b[1])[0];
    if(people[near[0]].a.visible&&near[1]<1.7*scale)onPick(near[0]);else if(focused>=0)onPick(-1)
   }
  }
  clickStart=null
 }
 view.onpointerup=view.onpointercancel=release;
 function enlarge(mult){dzoom=clamp(dzoom*mult,.69,2.45);dirty=true}
 view.onwheel=e=>{e.preventDefault();enlarge(Math.exp(-clamp(e.deltaY,-130,130)*.002))};
 // Depth-tested fallback for browsers that cannot create a WebGL context.
 // Positions, face colors and alpha maps come from the very same Three scene.
 const c3=new T.Vector3(),mvp=new T.Matrix4(),vp=new T.Matrix4();
 let buffer,pixels,depth,sw,sh;
 const texCache=new WeakMap();
 function getTex(tex){
   if(!texCache.has(tex)){const a=tex.image;texCache.set(tex,{w:a.width,h:a.height,data:a.getContext('2d').getImageData(0,0,a.width,a.height).data})}
   return texCache.get(tex);
 }
 function tri(a,b,c,color,opacity,tex){
  const x0=a[0],y0=a[1],x1=b[0],y1=b[1],x2=c[0],y2=c[1];
  const lx=Math.max(0,Math.ceil(Math.min(x0,x1,x2))),rx=Math.min(sw-1,Math.floor(Math.max(x0,x1,x2)));
  const ly=Math.max(0,Math.ceil(Math.min(y0,y1,y2))),ry=Math.min(sh-1,Math.floor(Math.max(y0,y1,y2)));
  if(lx>rx||ly>ry)return;
  const D=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2);
  if((D>=0&&!tex)||Math.abs(D)<.00001)return;
  const u1=(y1-y2)/D,u2=(x2-x1)/D,v1=(y2-y0)/D,v2=(x0-x2)/D;
  const z2=c[2],du=a[2]-z2,dv=b[2]-z2;
  const red=(color>>16)&255,green=(color>>8)&255,blue=color&255,solid=0xff000000|(blue<<16)|(green<<8)|red;
  for(let y=ly;y<=ry;y++){
   let u=u1*(lx-x2)+u2*(y-y2),v=v1*(lx-x2)+v2*(y-y2);
   let k=y*sw+lx;
   for(let x=lx;x<=rx;x++,u+=u1,v+=v1,k++){
     if(u<-.000001||v<-.000001||u+v>1.000001)continue;
     const z=z2+u*du+v*dv;
     if(z>=depth[k]+(tex ? .000003 : 0))continue;
     if(!tex){depth[k]=z;pixels[k]=solid;continue}
     const s=Math.max(0,Math.min(tex.w-1,Math.floor((a[3]*u+b[3]*v+c[3]*(1-u-v))*tex.w)));
     const t=Math.max(0,Math.min(tex.h-1,Math.floor((1-a[4]*u-b[4]*v-c[4]*(1-u-v))*tex.h)));
     const n=4*(t*tex.w+s),src=tex.data,alpha=opacity*src[n+3]/255;
     if(alpha<=.002)continue;
     const old=pixels[k],f=(old>>>24)/255*(1-alpha),total=alpha+f;
     const wt=alpha/(total*255),wo=f/total;
     const r=(src[n]*red*wt+(old&255)*wo+.5)|0,g=(src[n+1]*green*wt+((old>>8)&255)*wo+.5)|0,bv=(src[n+2]*blue*wt+((old>>16)&255)*wo+.5)|0;
     pixels[k]=((total*255+.5)<<24)|(bv<<16)|(g<<8)|r
   }
  }
 }
 
 function drawSoftware(){
  if(sw!==view.width||sh!==view.height){
   sw=view.width;sh=view.height;buffer=fallback.createImageData(sw,sh);pixels=new Uint32Array(buffer.data.buffer);depth=new Float32Array(sw*sh)
  }
  pixels.fill(0);depth.fill(2);room.updateMatrixWorld(true);
  vp.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
  const translucent=[];
  function draw(o){
    const geo=o.geometry,mat=o.material,att=geo.attributes.position,tex=mat.map?getTex(mat.map):null;
    mvp.multiplyMatrices(vp,o.matrixWorld);
    const vecs=o.userData.coords||(o.userData.coords=Array.from({length:att.count},()=>[0,0,0,0,0]));
    let left=sw,right=0,top=sh,bottom=0;
    for(let i=0;i<att.count;i++){
      c3.fromBufferAttribute(att,i).applyMatrix4(mvp);const v=vecs[i];
      v[0]=(c3.x+1)*sw*.5;v[1]=(1-c3.y)*sh*.5;v[2]=c3.z;
      if(tex){v[3]=geo.attributes.uv.getX(i);v[4]=geo.attributes.uv.getY(i)}
      left=Math.min(left,v[0]);right=Math.max(right,v[0]);top=Math.min(top,v[1]);bottom=Math.max(bottom,v[1])
    }
    if(right<=0||left>=sw||bottom<=0||top>=sh)return;
    const idx=geo.index.array;
    let cols=o.userData.shades;
    if(!cols){cols=o.userData.shades=[];for(let i=0;i<idx.length;i+=3)cols.push(mat.vertexColors?mat.color.clone().multiplyScalar(geo===cube?faces[Math.floor(i/6)]*.955:geo.attributes.color.getX(idx[i])).getHex():mat.color.getHex())}
    for(let i=0;i<idx.length;i+=3)tri(vecs[idx[i]],vecs[idx[i+1]],vecs[idx[i+2]],cols[i/3],mat.opacity,tex)
  }
  room.traverseVisible(o=>{if(o.isMesh){if(o.material.transparent)translucent.push(o);else draw(o)}});
  translucent.sort((a,b)=>a.renderOrder-b.renderOrder).forEach(draw);
  fallback.putImageData(buffer,0,0)
 }
 window.addEventListener('resize',resize);resize();scale=compact?W/13:W/21;requestAnimationFrame(tick);
 return {look,fit,active,enlarge,refresh:()=>{dirty=true},renderer:renderer?'WebGL':'Canvas 2D'};
}
