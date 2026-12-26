'use strict';
(function(){
 const container=document.getElementById('human-actions');if(!container)return;
 const element=(tag,text)=>{const x=document.createElement(tag);x.textContent=text;return x};
 const button=(label,fn)=>{const b=element('button',label);b.type='button';b.onclick=fn;return b};
 async function call(url,body){const opts=body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{};const r=await fetch(url,opts);const data=await r.json();if(!r.ok)throw Error(data.error||'Request failed');return data}
 const heading=element('h2','Human action items');container.append(heading);
 container.append(element('p','High-value questions and decisions for your attention. Scripts are suggestions. Review them before running.'));
 const status=element('p','');status.setAttribute('role','status');container.append(status);
 const list=element('div','');container.append(list);
 const show=document.createElement('input');show.type='checkbox';show.id='show-all-actions';const label=element('label',' Show completed and dismissed');label.prepend(show);container.append(label);show.onchange=render;
 async function render(){
  try{
   const actions=await call('/api/actions');list.replaceChildren();
   for(const a of actions){
    if(!show.checked&&['done','dismissed'].includes(a.status))continue;
    const card=element('article','');card.className='human-action-card';
    card.append(element('strong','HIGH · '+a.title),element('p',a.why));
    if(a.context)card.append(element('p',a.context));
    if(a.source||a.locator)card.append(element('p',[a.source,a.locator].filter(Boolean).join(' · ')));
    if(a.source && typeof window.openActionSource==='function')card.append(button('Open source',()=>window.openActionSource(a.source,a.locator)));
    if(a.quote)card.append(element('blockquote',a.quote));
    card.append(element('p','Status: '+a.status));
    const choose=document.createElement('select');choose.setAttribute('aria-label','Chosen option for '+a.title);
    choose.append(new Option('No option selected',''));
    for(const o of a.options){
     const block=element('div','');block.className='human-option';
     block.append(element('strong',o.name+(a.recommendation===o.name?' · recommended':'')),element('p',o.consequence));
     choose.append(new Option(o.name,o.name));
     if(o.script){
      const code=element('pre',o.script);block.append(code);
      block.append(button('Copy script',async()=>{try{await navigator.clipboard.writeText(o.script);status.textContent='Script copied. Review it before running.'}catch(e){status.textContent='Clipboard unavailable. Select and copy the displayed script.'}}));
     }
     card.append(block);
    }
    for(const e of a.events)card.append(element('p',e.status+(e.choice?' · '+e.choice:'')+' — '+e.note));
    if(a.options.length)card.append(choose);
    const note=document.createElement('textarea');note.rows=2;note.placeholder='Reason, feedback or next step';note.setAttribute('aria-label','Disposition note for '+a.title);card.append(note);
    for(const [name,state] of [['Record decision','done'],['Defer','deferred'],['Dismiss','dismissed'],['Reopen','open']]){
     card.append(button(name,async()=>{try{await call('/api/actions',{action:'status',id:a.id,status:state,note:note.value,choice:choose.value});status.textContent='Action updated.';await render()}catch(e){status.textContent=e.message}}));
    }
    list.append(card);
   }
   if(!list.children.length)list.append(element('p','No open human action items.'));
  }catch(e){status.textContent='Action items are available in the local server. '+e.message}
 }
 render();
})();
