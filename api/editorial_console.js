"use strict";
const $=id=>document.getElementById(id);
let token="", epoch=0;
const status=t=>$("status").textContent=t;
function el(tag,text){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;}
function button(text,fn){const b=el("button",text);b.type="button";b.addEventListener("click",()=>run(b,fn));return b;}
async function api(path,body){
 const generation=epoch;
 const opts={headers:{Authorization:"Bearer "+token},cache:"no-store",credentials:"omit"};
 if(body!==undefined){opts.method="POST";opts.headers["Content-Type"]="application/json";opts.body=JSON.stringify(body);}
 const r=await fetch(path,opts);
 if(generation!==epoch)throw Error("Session verrouillée");
 if(r.status===403){lock();throw Error("Jeton refusé.");}
 if(!r.ok)throw Error("Opération refusée (HTTP "+r.status+").");
 const data=await r.json();
 if(generation!==epoch)throw Error("Session verrouillée");
 return data;
}
function lock(){epoch++;token="";$("token").value="";$("workspace").hidden=true;for(const id of ["drafts","candidates"])$(id).replaceChildren();for(const id of ["facts","body","source","topic"])$(id).value="";$("reviewed").checked=false;status("Console verrouillée.");}
async function run(b,fn){if(b)b.disabled=true;try{await fn();}catch(e){status(e.message);}finally{if(b)b.disabled=false;}}
function safeLink(url){try{const u=new URL(url);return u.protocol==="https:"&&["www.nist.gov","nist.gov","www.ncsc.gov.uk","ncsc.gov.uk"].includes(u.hostname)&&!u.username&&!u.password;}catch{return false;}}
async function refresh(){
 const generation=epoch;
 const [candidates,drafts]=await Promise.all([api("/watch/candidates"),api("/drafts")]);
 if(generation!==epoch)throw Error("Session verrouillée");
 $("candidates").replaceChildren();$("drafts").replaceChildren();
 if(!candidates.length)$("candidates").append(el("p","Aucun sujet prioritaire."));
 for(const c of candidates){
  const a=el("article");a.append(el("strong",c.title),el("p",c.topics.join(" · ")+" | Score "+c.score));
  if(safeLink(c.url)){const link=el("a","Lire la source originale");link.href=c.url;link.target="_blank";link.rel="noopener noreferrer";a.append(link,el("br"),button("Sélectionner",async()=>{$("source").value=c.url;$("topic").value=c.title.slice(0,160);$("reviewed").checked=false;$("facts").value="";$("facts").focus();}));}
  $("candidates").append(a);
 }
 if(!drafts.length)$("drafts").append(el("p","Aucun brouillon enregistré."));
 for(const d of drafts){
  const a=el("article");a.append(el("strong",d.status+" · "+d.id),el("pre",d.body));
  a.append(button("Justificatifs",async()=>{try{const p=await api("/drafts/"+encodeURIComponent(d.id)+"/provenance");a.append(el("pre",JSON.stringify(JSON.parse(p.evidence_json),null,2)));}catch(e){status(e.message);}}));
  if(d.status==="pending")for(const [decision,label] of [["approved","Approuver"],["skipped","Écarter"]])a.append(button(label,async()=>{if(!confirm(label+" ce texte exact ?"))return;await api("/drafts/"+encodeURIComponent(d.id)+"/decision",{digest:d.digest,decision});await refresh();}));
  if(d.status==="approved")a.append(button("Copier le texte approuvé",async()=>{await navigator.clipboard.writeText(d.body);status("Texte copié. Aucune publication effectuée.");}));
  $("drafts").append(a);
 }
 status("Session locale active · "+candidates.length+" sujets · "+drafts.length+" brouillons");
}
$("login").addEventListener("submit",e=>{e.preventDefault();run(e.submitter,async()=>{epoch++;token=$("token").value.trim();$("token").value="";if(!token)throw Error("Jeton requis");await refresh();$("workspace").hidden=false;});});
$("logout").onclick=lock;$("refresh").onclick=()=>run($("refresh"),refresh);
$("clear-source").onclick=()=>{$("source").value="";$("reviewed").checked=false;};
$("compose").addEventListener("submit",e=>{e.preventDefault();run(e.submitter,async()=>{const url=$("source").value,facts=$("facts").value,language=$("lang").value;if(!$("reviewed").checked)throw Error("Vérifiez les notes avant génération.");status("Génération locale en cours…");await api(url?"/drafts/source":"/drafts/local",url?{url,facts,language,reviewed:true}:{topic:$("topic").value,facts,language});$("facts").value="";$("reviewed").checked=false;await refresh();});});
$("manual").addEventListener("submit",e=>{e.preventDefault();run(e.submitter,async()=>{await api("/drafts",{body:$("body").value});$("body").value="";await refresh();});});
window.addEventListener("pagehide",lock);
