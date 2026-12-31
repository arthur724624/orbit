// Run with node tests/engine.cjs (Node 18+). No browser, network, or model.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const store=new Map();
const sandbox={localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},matchMedia:()=>({matches:false}),location:{hostname:''},AbortController,clearTimeout,setTimeout,window:{dispatchEvent(){}},CustomEvent:class{}};
function init(){
 const ctx=vm.createContext({...sandbox});
 vm.runInContext(fs.readFileSync(__dirname+'/../web/engine.js','utf8')+'\nthis.test={Engine,plan,Providers,examples,demo};',ctx);
 return ctx.test;
}
async function suite(){
 const {Engine:E,Providers:P,examples,demo,plan}=init();
 assert.equal(plan(examples[0],-1).map(s=>s.who).join(','),'0,5,3,6,0');
 assert.equal(plan('debug this code',1).length,1);
 assert.equal(plan('计算开支 RM 100',-1)[1].who,4);
 P.demo=async(...args)=>demo(...args);
 let id=E.add(examples[0]);await new Promise(setImmediate);
 assert.equal(E.jobs[0].status,'done');assert.ok(E.jobs[0].steps.at(-1).out.includes('300 秒'));
 assert.equal((E.jobs[0].steps.at(-1).out.match(/逐项检查/g)||[]).length,1);
 assert.equal(init().Engine.jobs[0].id,id);
 let order=[];P.demo=async j=>{order.push(j.text);return j.text};
 E.add('A',1);E.add('B',2);E.add('C',3);
 await new Promise(setImmediate);assert.equal(order.join(''),'ABC');
 P.demo=async()=>{throw Error('test error')};let bad=E.add('F',2);await new Promise(setImmediate);
 assert.equal(E.jobs[0].status,'failed');P.demo=async()=> 'recovered';E.resume(bad);await new Promise(setImmediate);
 assert.equal(E.jobs[0].status,'done');
 let resolve;P.demo=()=>new Promise(ok=>{resolve=ok});const active=E.add('D',4);
 assert.equal(init().Engine.jobs[0].status,'paused');
 E.stop(active);resolve('discard this late output');await new Promise(setImmediate);
 assert.equal(E.jobs[0].status,'cancelled');assert.equal(E.jobs[0].steps[0].out,undefined);
 E.remove(active);assert.ok(!E.jobs.some(j=>j.id===active));
 console.log('PASS routing, example, persistence, FIFO, retry, interrupted reload, cancellation, deletion');
}
suite().catch(e=>{console.error(e);process.exitCode=1});
