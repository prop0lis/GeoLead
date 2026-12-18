const api = typeof browser !== 'undefined' ? browser : chrome;
const status=document.querySelector('#status'), code=document.querySelector('#code'), button=document.querySelector('#direct');
async function readReport(){
 const [tab]=await api.tabs.query({active:true,currentWindow:true});
 const [entry]=await api.scripting.executeScript({target:{tabId:tab.id},func:()=>{
 const host=document.querySelector('#orm-profile-score');
 const r=host?.shadowRoot || (host && (host.openOrClosedShadowRoot || (typeof chrome!=='undefined' && chrome.dom?.openOrClosedShadowRoot?.(host))));
 if(!r) return {error:'Панель анализа не найдена или недоступна. Откройте карточку и вкладку Оценка.'};
 const t=s=>r.querySelector(s)?.textContent.trim()||'';
 const items=k=>[...r.querySelectorAll(`details[data-key="${k}"] .row .t`)].map(e=>({title:e.childNodes[0]?.textContent.trim()||'',detail:e.querySelector('small')?.textContent.trim()||''}));
 const name=t('.org');
 const norm=v=>String(v||'').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
 const categories=[];
 const add=v=>{if(typeof v==='string' && v.trim().length>=2 && v.trim().length<=150 && !categories.includes(v.trim()))categories.push(v.trim());};
 // Only read categories from the organization card, not search results.
 const card=document.querySelector('.business-card-view');
 if(card){
  const heading=card.querySelector('.orgpage-header-view__header, .orgpage-header-view__title, h1');
  if(heading && norm(heading.textContent)===norm(name)){
   card.querySelectorAll('.business-categories-view__category, .orgpage-header-view__category').forEach(e=>add(e.textContent));
  }
 }
 // Structured metadata is accepted only for an exact matching organization.
 const visit=o=>{if(!o||typeof o!=='object')return;if(Array.isArray(o)){o.forEach(visit);return;}
  if(norm(o.name)===norm(name) && name){const c=o.category; (Array.isArray(c)?c:[c]).forEach(add);}
  if(o['@graph'])visit(o['@graph']);
 };
 if(!categories.length)document.querySelectorAll('script[type="application/ld+json"]').forEach(e=>{try{visit(JSON.parse(e.textContent));}catch(_){}});
 const data={categories,url:location.href,name:t('.org'),address:t('.addr'),score:t('.ring span'),grade:t('.grade'),fails:items('fails'),passes:items('passes'),positions:t('.positions')};
 if(!data.name || !data.score || !(data.fails.length+data.passes.length))return {error:'Отчёт ещё не готов или структура панели изменилась.'};return data;
 }});
 if(!entry?.result || entry.result.error)throw Error(entry?.result?.error || 'Нет данных анализа');return entry.result;
}
async function send(){
 button.disabled=true;try{
 const token=code.value.trim();if(!token)throw Error('Введите код подключения из GeoLead один раз.');
 status.textContent='Считываем анализ…';const data=await readReport();
 const response=await fetch('http://127.0.0.1:18765/report',{method:'POST',headers:{'Content-Type':'application/json','X-GeoLead-Code':token},body:JSON.stringify(data)});
 const result=await response.json();if(!response.ok||!result.ok)throw Error(result.error||'Ошибка передачи');
 await api.storage.local.set({pairingCode:token});status.textContent='Отчёт принят программой: '+data.name+'. Если открыт черновик, отчёт отложен.';
 }catch(e){status.textContent='Ошибка: '+e.message;}finally{button.disabled=false;}
}
button.onclick=send;
(async()=>{try{const saved=await api.storage.local.get('pairingCode');code.value=saved.pairingCode||'';if(code.value)await send();else status.textContent='Первое подключение: вставьте код и нажмите Передать.';}catch(e){status.textContent=e.message;}})();
