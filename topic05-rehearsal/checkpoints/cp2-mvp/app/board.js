"use strict";
const by=id=>document.getElementById(id), token=document.querySelector('meta[name=demo-review]').content;
const states=['Queued','In progress','Needs approval','Done','Blocked'];
let busy=false,old='';
const el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x};
async function post(path,data){
  const r=await fetch(path,{method:'POST',body:new URLSearchParams({...data,token})});
  if(!r.ok)throw Error((await r.json()).error);
  return r.json();
}
async function refresh(){
 if(busy)return;busy=true;
 try{
  const d=await (await fetch('/state')).json(), current=JSON.stringify(d);
  if(current!==old){
   old=current;by('report').textContent=states.map(s=>s+': '+d.report[s]).join(' · ');
   by('board').replaceChildren(...states.map(state=>{
    const lane=el('section',undefined,'lane');lane.append(el('h3',state));
    for(const t of d.tasks.filter(x=>x.state===state)){
     const card=el('article',undefined,'task');card.append(el('strong',t.specialist),el('p','Run '+t.run+' · Task '+t.id));
     if(t.output)card.append(el('p',t.output),el('p','Source: '+t.source,'source'));
     if(state==='Needs approval'&&d.tasks.some(x=>x.run===t.run&&x.role==='review'&&x.state==='Done')){
      for(const decision of ['approve','reject']){
       const b=el('button',decision==='approve'?'Approve to mock outbox':'Reject draft');
       b.onclick=async()=>{try{await post('/decision',{task:t.id,decision});by('notice').textContent='Review recorded.';refresh()}catch(e){by('notice').textContent=e.message}};card.append(b);
      }
     }
     lane.append(card);
    }
    return lane;
   }));
   by('outbox').replaceChildren(...d.outbox.map(x=>el('li',x.text)));
   by('audit').replaceChildren(...d.audit.slice(-24).reverse().map(x=>el('li',[x.at+' UTC','Run '+x.run+(x.task?' / Task '+x.task:''),x.actor,x.action,x.result].join(' · '))));
  }
  for(const run of new Set(d.tasks.filter(x=>['Queued','In progress'].includes(x.state)).map(x=>x.run)))await post('/advance',{run});
 }catch(e){by('notice').textContent=e.message}finally{busy=false}
}
by('intake').onsubmit=async e=>{e.preventDefault();try{const r=await post('/requests',{request:by('request').value});by('notice').textContent='Run '+r.run+' queued.';refresh()}catch(e){by('notice').textContent=e.message}};
refresh();setInterval(refresh,700);
