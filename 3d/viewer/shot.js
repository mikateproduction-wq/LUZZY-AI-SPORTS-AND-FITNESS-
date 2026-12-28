const {chromium}=require('playwright');const fs=require('fs');
const D=__dirname+'/../app3d/data/';const b=f=>fs.readFileSync(D+f+'.bin').toString('base64');
(async()=>{const [,,out,...specs]=process.argv;const br=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await br.newPage({viewport:{width:360,height:320},deviceScaleFactor:1});pg.on('pageerror',e=>console.log('ERR',e.message));pg.on('console',m=>{if(m.type()==='error')console.log('LOG',m.text())});
await pg.addInitScript(()=>{window.ReactNativeWebView={postMessage:s=>(window.__m=window.__m||[]).push(s)}});await pg.setContent(fs.readFileSync('viewer.html','utf8').replace('background:transparent','background:#F8F9FA'));await pg.waitForFunction('window.luzzy');
for(const n of ['homme','femme'])await pg.evaluate(([n,d])=>window.luzzy.body(n,d),[n,b(n)]);const {execSync}=require('child_process');const files=[];
for(const s of specs){const [id,who,...ts]=s.split(':');await pg.evaluate(d=>window.luzzy.clip(d),b(id));await pg.evaluate(w=>window.luzzy.who(w),who);for(const t of ts){await pg.evaluate(t=>window.luzzy.seek(t),+t);await pg.waitForTimeout(700);const f=`/tmp/v_${files.length}.png`;await pg.screenshot({path:f});files.push(f)}}
console.log(await pg.evaluate('window.__m'));await br.close();
fs.writeFileSync('/tmp/v.json',JSON.stringify(files));})();
