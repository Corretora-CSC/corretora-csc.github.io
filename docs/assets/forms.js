(()=>{
const EP="https://script.google.com/macros/s/AKfycbyhC8woJn_dhgdVONSdJQI5GfD-Tk-L9-mIa_cj1PfOiiFPogEDmlAoWNAMKF2hL1G-/exec",KEY="csc_lead",H=document.documentElement;
const okMail=v=>/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v);
const getL=()=>{try{return localStorage.getItem(KEY)}catch(e){return null}},setL=v=>{try{localStorage.setItem(KEY,v)}catch(e){}};
function send(d){
  if(!EP)return false;d.pagina=location.href.split("?")[0].split("#")[0];
  const body=new URLSearchParams(d);
  try{if(navigator.sendBeacon&&navigator.sendBeacon(EP,body))return true;}catch(e){}
  try{fetch(EP,{method:"POST",mode:"no-cors",keepalive:true,body});return true;}catch(e){return false;}
}
const val=(f,n)=>{const x=f.elements[n];return x?x.value.trim():"";};
const dlg=document.getElementById("lead");
document.querySelectorAll("[data-dossier]").forEach(a=>a.addEventListener("click",e=>{
  if(getL()||!dlg||typeof dlg.showModal!=="function")return;
  e.preventDefault();dlg.dataset.go=a.getAttribute("href");dlg.showModal();
  const i=dlg.querySelector("input[type=email]");if(i)i.focus();
}));
if(dlg){dlg.addEventListener("click",e=>{if(e.target===dlg||e.target.closest("[data-close]"))dlg.close();});}
document.querySelectorAll("form.lf").forEach(f=>f.addEventListener("submit",e=>{
  e.preventDefault();
  const em=val(f,"email"),err=f.querySelector(".err"),ck=f.elements["Consentimento"];
  const be=!okMail(em),bc=ck&&!ck.checked;f.email.classList.toggle("bad",be);if(err)err.hidden=!be;
  if(ck)ck.closest("label").classList.toggle("bad",bc);if(be||bc)return;
  if(!val(f,"_honey"))send({tipo:"dossie",slug:f.dataset.slug,email:em,idioma:f.dataset.lang});
  setL(em);
  const go=dlg&&dlg.contains(f)?dlg.dataset.go:"";
  if(go){setTimeout(()=>{location.href=go;},150);}else{H.classList.remove("csc-locked");window.scrollTo(0,0);}
}));
const q=new URLSearchParams(location.search);
document.querySelectorAll("form.nf").forEach(f=>{
  const sv=getL();if(sv&&sv.indexOf("@")>0&&!f.email.value)f.email.value=sv;
  f.addEventListener("submit",e=>{
    e.preventDefault();
    const st=f.querySelector(".st"),err=f.querySelector(".err"),em=val(f,"email");let bad=false;
    ["Nome","Mensagem"].forEach(n=>{const x=f.elements[n],v=!x.value.trim();x.classList.toggle("bad",v);bad=bad||v;});
    const be=!okMail(em);f.email.classList.toggle("bad",be);if(err)err.hidden=!be;if(bad||be)return;
    let ok=true;
    if(!val(f,"_honey"))ok=send({tipo:"negociacao",slug:f.dataset.slug,email:em,nome:val(f,"Nome"),telefone:val(f,"Telefone"),
      empresa:val(f,"Empresa"),mensagem:val(f,"Mensagem"),idioma:f.dataset.lang});
    st.textContent=ok?f.dataset.ok:f.dataset.err;st.className="st "+(ok?"ok":"no");
    if(ok){f.reset();f.email.value=em;setL(em);}
  });
});
const back=document.querySelector(".csc-back");
if(back){const l=q.get("l");if(l&&/^(pt|en|es|de|ar|zh|ja)$/.test(l))back.href=back.dataset.base+l+"/"+back.dataset.slug+"/"+back.dataset.sfx;}
})();
