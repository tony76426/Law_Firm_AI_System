document.addEventListener('DOMContentLoaded',()=>{
  const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
  $('[data-sidebar-toggle]')?.addEventListener('click',()=>$('#sidebar')?.classList.toggle('open'));
  $$('[data-dropdown]').forEach(b=>b.addEventListener('click',e=>{e.stopPropagation();$('#'+b.dataset.dropdown)?.classList.toggle('open')}));
  document.addEventListener('click',()=>$$('.dropdown.open').forEach(x=>x.classList.remove('open')));
  $$('[data-modal-open]').forEach(b=>b.addEventListener('click',()=>$('#'+b.dataset.modalOpen)?.showModal()));
  $$('[data-modal-close]').forEach(b=>b.addEventListener('click',()=>b.closest('dialog')?.close()));
  $$('.flash button').forEach(b=>b.addEventListener('click',()=>b.closest('.flash').remove()));
  $$('[data-table-filter]').forEach(i=>i.addEventListener('input',()=>{const term=i.value.toLowerCase();$$("tbody tr",$(i.dataset.tableFilter)).forEach(r=>r.hidden=!r.innerText.toLowerCase().includes(term))}));
  $$('th[data-sort]').forEach(th=>th.addEventListener('click',()=>{const table=th.closest('table'),idx=[...th.parentNode.children].indexOf(th),rows=$$('tbody tr',table);rows.sort((a,b)=>a.children[idx].innerText.localeCompare(b.children[idx].innerText,'zh-Hant')).forEach(r=>table.tBodies[0].append(r))}));
  const form=$('#assistant-form'); form?.addEventListener('submit',async e=>{e.preventDefault();const input=$('input',form),box=$('#assistant-messages'),q=input.value.trim();if(!q)return;box.insertAdjacentHTML('beforeend',`<p class="user"></p>`);box.lastElementChild.textContent=q;input.value='';const csrf=$('meta[name=csrf-token]')?.content;try{const r=await fetch('/api/assistant',{method:'POST',headers:{'Content-Type':'application/json',...(csrf?{'X-CSRFToken':csrf}:{})},body:JSON.stringify({question:q})});const d=await r.json();box.insertAdjacentHTML('beforeend','<p></p>');box.lastElementChild.textContent=d.answer||'目前無法回答。'}catch(_){box.insertAdjacentHTML('beforeend','<p>連線失敗，請稍後再試。</p>')}box.scrollTop=box.scrollHeight});
  document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();$('#global-q')?.focus()}if(e.key==='Escape')$('#sidebar')?.classList.remove('open')});
});
