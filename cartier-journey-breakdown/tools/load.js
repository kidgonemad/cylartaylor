const { chromium } = require('playwright');
const fs=require('fs'),path=require('path');
const ROOT=process.argv[2], OUT=process.argv[3];
const mime={'.js':'text/javascript','.css':'text/css','.html':'text/html','.json':'application/json','.wasm':'application/wasm','.woff2':'font/woff2','.png':'image/png','.webp':'image/webp','.avif':'image/avif','.jpg':'image/jpeg','.glb':'model/gltf-binary','.ktx2':'image/ktx2','.m4a':'audio/mp4'};
(async()=>{
 const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']});
 const p=await b.newPage({viewport:{width:1440,height:900}});
 const missing=new Set(), served=new Set();
 p.on('console',m=>{ if(m.type()==='error'||m.type()==='warning') console.log('[console]',m.type(),m.text().slice(0,200))});
 p.on('pageerror',e=>console.log('[pageerror]',e.message.slice(0,300)));
 await p.route('**/*',async r=>{
  const u=new URL(r.request().url());
  if(u.protocol==='data:'||u.protocol==='blob:') return r.continue();
  let fp=path.join(ROOT,u.host,decodeURIComponent(u.pathname));
  if(u.search) fp+='__q_'+encodeURIComponent(u.search.slice(1)).slice(0,80);
  if(fs.existsSync(fp)&&fs.statSync(fp).isFile()){served.add(u.host);return r.fulfill({status:200,body:fs.readFileSync(fp),headers:{'content-type':mime[path.extname(u.pathname)]||(r.request().resourceType()==='script'?'text/javascript':'application/octet-stream'),'access-control-allow-origin':'*'}});}
  missing.add(u.href.slice(0,150)); return r.abort();
 });
 await p.goto('https://www.cartier.com/en-ca/thefabulouscartierjourney.html',{waitUntil:'domcontentloaded',timeout:60000});
 for(const t of [5,15,30]){ await p.waitForTimeout(t===5?5000:10000+ (t===30?5000:0)); await p.screenshot({path:`${OUT}/shot_${t}s.png`}); }
 fs.writeFileSync(`${OUT}/missing.txt`,[...missing].join('\n'));
 console.log('served hosts',[...served]); console.log('missing',missing.size);
 await b.close();
})();
