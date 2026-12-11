(()=>{
const chips=[...document.querySelectorAll('.chips button')],cards=[...document.querySelectorAll('.card')],count=document.getElementById('count');
chips.forEach(b=>b.addEventListener('click',()=>{chips.forEach(c=>c.setAttribute('aria-pressed',c===b?'true':'false'));
const k=b.dataset.k;let n=0;cards.forEach(c=>{const s=k==='all'||c.dataset.k===k;c.hidden=!s;if(s)n++;});
if(count)count.textContent=n===1?count.dataset.one:count.dataset.many.replace('{n}',n);}));
document.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',async()=>{const o=b.textContent;
try{await navigator.clipboard.writeText(b.dataset.copy);b.textContent=b.dataset.done;}catch(e){}setTimeout(()=>{b.textContent=o;},1800);}));
document.addEventListener('click',e=>{document.querySelectorAll('details.lang[open]').forEach(d=>{if(!d.contains(e.target))d.removeAttribute('open');});});
})();
