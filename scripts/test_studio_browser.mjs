// Browser smoke test of the actual loopback Studio. No editorial writes.
import {spawn} from "node:child_process";
import {mkdtemp,readFile,rm} from "node:fs/promises";
import {tmpdir,homedir} from "node:os";
import {join} from "node:path";
import {once} from "node:events";
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const profile=await mkdtemp(join(tmpdir(),"pefy-studio-"));
let child,socket;
async function waitFor(fn,ms=15000){const end=Date.now()+ms;while(Date.now()<end){try{const result=await fn();if(result)return result;}catch{}await sleep(150);}throw Error("Browser readiness timeout");}
try{
 child=spawn(process.env.STUDIO_BROWSER||"chromium-browser",["--headless","--disable-gpu","--no-first-run","--no-default-browser-check","--remote-debugging-port=0","--remote-debugging-address=127.0.0.1","--user-data-dir="+profile,"http://127.0.0.1:8765/studio"],{stdio:"ignore"});
 child.on("error",()=>{});
 const port=await waitFor(async()=>Number((await readFile(join(profile,"DevToolsActivePort"),"utf8")).split("\n")[0]));
 const target=await waitFor(async()=>{const a=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();return a.find(t=>t.type==="page"&&t.url.includes("/studio"));});
 socket=new WebSocket(target.webSocketDebuggerUrl);
 await new Promise((resolve,reject)=>{socket.addEventListener("open",resolve,{once:true});socket.addEventListener("error",reject,{once:true});});
 let seq=0;
 const pending=new Map();
 socket.addEventListener("message",e=>{const r=JSON.parse(e.data);const fn=pending.get(r.id);if(fn){pending.delete(r.id);fn(r);}});
 async function evaluate(expression){
  const id=++seq;
  const r=await new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>{pending.delete(id);reject(Error("CDP timeout"));},8000);
   pending.set(id,v=>{clearTimeout(timer);resolve(v);});
   socket.send(JSON.stringify({id,method:"Runtime.evaluate",params:{expression,returnByValue:true,awaitPromise:true}}));
  });
  if(r.error||r.result?.exceptionDetails)throw Error("Browser evaluation failed");
  return r.result.result.value;
 }
 await waitFor(()=>evaluate("document.readyState==='complete' && typeof refresh==='function'"));
 const check=(v,name)=>{if(!v)throw Error(name);console.log("PASS",name);};
 check(await evaluate("document.getElementById('workspace').hidden"),"initial lock");
 await evaluate("document.getElementById('token').value='invalid-test-token';document.getElementById('login').requestSubmit()");
 await waitFor(()=>evaluate("document.getElementById('status').textContent.includes('refusé')"));
 check(await evaluate("document.getElementById('workspace').hidden"),"invalid credential rejected");
 const cfg=await readFile(join(homedir(),".config/pefy-linkedin/runtime.env"),"utf8");
 const token=cfg.split("\n").find(x=>x.startsWith("AGENT_RUN_TOKEN="))?.slice(16).trim();
 if(!token||token.length<32)throw Error("Local configuration unavailable");
 await evaluate("document.getElementById('token').value="+JSON.stringify(token)+";document.getElementById('login').requestSubmit()");
 await waitFor(()=>evaluate("!document.getElementById('workspace').hidden"));
 check(await evaluate("document.querySelectorAll('#candidates article').length>0"),"authenticated candidates");
 check(await evaluate("document.getElementById('token').value==='' && !localStorage.length && !sessionStorage.length"),"no browser credential persistence");
 await evaluate("document.querySelector('#candidates article button').click()");
 check(await evaluate("document.getElementById('source').value.startsWith('https://') && !document.getElementById('reviewed').checked"),"explicit source review required");
 await evaluate("document.getElementById('logout').click()");
 check(await evaluate("document.getElementById('workspace').hidden && !document.getElementById('candidates').children.length && !document.getElementById('source').value"),"logout clears private data");
 console.log("BROWSER_SMOKE=6/6");
}catch(e){console.error("Browser smoke failed:",e.message);process.exitCode=1;}
finally{if(socket)socket.close();if(child&&child.exitCode===null){child.kill();await Promise.race([once(child,"exit"),sleep(2000)]);}await rm(profile,{recursive:true,force:true}).catch(()=>{});}
