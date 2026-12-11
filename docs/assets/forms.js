(()=>{
const EP="https://formsubmit.co/ajax/sandovalcarvalho10@gmail.com",CC="leoimpelizieri@gmail.com",KEY="csc_lead",H=document.documentElement;
const okMail=v=>/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v);
const getL=()=>{try{return localStorage.getItem(KEY)}catch(e){return null}},setL=v=>{try{localStorage.setItem(KEY,v)}catch(e){}};
function send(d){
  d._cc=CC;d._template="table";d._captcha="false";d["Página"]=location.href.split("?")[0];
  const q=fetch(EP,{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify(d),keepalive:true})
    .then(r=>r.json()).then(j=>j&&(j.success===true||j.success==="true")).catch(()=>false);
  return Promise.race([q,new Promise(r=>setTimeout(()=>r(false),5000))]);
}
function busy(b,on){if(!b)return;if(on){b.dataset.t=b.innerHTML;b.disabled=true;b.textContent=b.dataset.busy||"…";}else{b.disabled=false;if(b.dataset.t)b.innerHTML=b.dataset.t;}}
const dlg=document.getElementById("lead");
document.querySelectorAll("[data-dossier]").forEach(a=>a.addEventListener("click",e=>{
  if(getL()||!dlg||typeof dlg.showModal!=="function")return;
  e.preventDefault();dlg.dataset.go=a.getAttribute("href");dlg.showModal();
  const i=dlg.querySelector("input[type=email]");if(i)i.focus();
}));
if(dlg){dlg.addEventListener("click",e=>{if(e.target===dlg||e.target.closest("[data-close]"))dlg.close();});}
document.querySelectorAll("form.lf").forEach(f=>f.addEventListener("submit",async e=>{
  e.preventDefault();const em=f.email.value.trim(),err=f.querySelector(".err"),ck=f.ok;
  const be=!okMail(em),bc=ck&&!ck.checked;f.email.classList.toggle("bad",be);if(err)err.hidden=!be;
  if(ck)ck.closest("label").classList.toggle("bad",bc);if(be||bc)return;
  if(f._honey&&f._honey.value)return;
  const b=f.querySelector("[type=submit]");busy(b,true);
  await send({_subject:"CSC site: dossiê aberto, "+f.dataset.asset,"Tipo":"Abriu o dossiê","Ativo":f.dataset.asset,email:em,"Idioma":f.dataset.lang});
  setL(em);busy(b,false);
  const go=dlg&&dlg.contains(f)?dlg.dataset.go:"";
  if(go){location.href=go;}else{H.classList.remove("csc-locked");window.scrollTo(0,0);}
}));
document.querySelectorAll("form.nf").forEach(f=>{
  const sv=getL();if(sv&&!f.email.value)f.email.value=sv;
  f.addEventListener("submit",async e=>{
    e.preventDefault();const st=f.querySelector(".st"),err=f.querySelector(".err"),em=f.email.value.trim();
    let bad=false;["nome","mensagem"].forEach(n=>{const x=f[n],v=!x.value.trim();x.classList.toggle("bad",v);bad=bad||v;});
    const be=!okMail(em);f.email.classList.toggle("bad",be);if(err)err.hidden=!be;if(bad||be)return;
    if(f._honey&&f._honey.value)return;
    const b=f.querySelector("[type=submit]");busy(b,true);
    const ok=await send({_subject:"CSC site: negociação, "+f.dataset.asset,"Tipo":"Quer avançar na negociação","Ativo":f.dataset.asset,
      "Nome":f.nome.value.trim(),email:em,"Telefone":f.telefone.value.trim(),"Empresa":f.empresa.value.trim(),"Mensagem":f.mensagem.value.trim(),"Idioma":f.dataset.lang});
    busy(b,false);st.textContent=ok?f.dataset.ok:f.dataset.err;st.className="st "+(ok?"ok":"no");
    if(ok){f.reset();f.email.value=em;setL(em);}
  });
});
const back=document.querySelector(".csc-back");
if(back){const l=new URLSearchParams(location.search).get("l");if(l&&/^(pt|en|es|de|ar|zh|ja)$/.test(l))back.href=back.dataset.base+l+"/"+back.dataset.slug+"/"+back.dataset.sfx;}
})();
