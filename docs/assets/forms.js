(()=>{
const KEY="csc_lead";
const okMail=v=>/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v);
const getL=()=>{try{return localStorage.getItem(KEY)}catch(e){return null}},setL=v=>{try{localStorage.setItem(KEY,v)}catch(e){}};
function busy(b){if(!b)return;b.disabled=true;b.textContent=b.dataset.busy||"…";}
const dlg=document.getElementById("lead");
document.querySelectorAll("[data-dossier]").forEach(a=>a.addEventListener("click",e=>{
  if(getL()||!dlg||typeof dlg.showModal!=="function")return;
  e.preventDefault();dlg.showModal();
  const i=dlg.querySelector("input[type=email]");if(i)i.focus();
}));
if(dlg){dlg.addEventListener("click",e=>{if(e.target===dlg||e.target.closest("[data-close]"))dlg.close();});}
document.querySelectorAll("form.lf").forEach(f=>f.addEventListener("submit",e=>{
  const em=f.email.value.trim(),err=f.querySelector(".err"),ck=f.elements["Consentimento"];
  const be=!okMail(em),bc=ck&&!ck.checked;f.email.classList.toggle("bad",be);if(err)err.hidden=!be;
  if(ck)ck.closest("label").classList.toggle("bad",bc);
  if(be||bc){e.preventDefault();return;}
  f.email.value=em;busy(f.querySelector("[type=submit]"));
}));
const q=new URLSearchParams(location.search);
document.querySelectorAll("form.nf").forEach(f=>{
  const sv=getL();if(sv&&sv.indexOf("@")>0&&!f.email.value)f.email.value=sv;
  if(q.get("enviado")==="1"){const st=f.querySelector(".st");if(st){st.textContent=f.dataset.ok;st.className="st ok";}}
  f.addEventListener("submit",e=>{
    const err=f.querySelector(".err"),em=f.email.value.trim();let bad=false;
    ["Nome","Mensagem"].forEach(n=>{const x=f.elements[n],v=!x.value.trim();x.classList.toggle("bad",v);bad=bad||v;});
    const be=!okMail(em);f.email.classList.toggle("bad",be);if(err)err.hidden=!be;
    if(bad||be){e.preventDefault();return;}
    f.email.value=em;setL(em);busy(f.querySelector("[type=submit]"));
  });
});
const back=document.querySelector(".csc-back");
if(back){const l=q.get("l");if(l&&/^(pt|en|es|de|ar|zh|ja)$/.test(l))back.href=back.dataset.base+l+"/"+back.dataset.slug+"/"+back.dataset.sfx;}
})();
