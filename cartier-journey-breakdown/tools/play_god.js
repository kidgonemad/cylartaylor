const { chromium } = require('playwright');
const fs=require('fs'),path=require('path');
const ROOT=process.argv[2], OUT=process.argv[3], DUR=+process.argv[4]||300;
const mime={'.js':'text/javascript','.css':'text/css','.html':'text/html','.json':'application/json','.wasm':'application/wasm','.woff2':'font/woff2','.png':'image/png','.webp':'image/webp','.avif':'image/avif','.jpg':'image/jpeg','.glb':'model/gltf-binary','.ktx2':'image/ktx2','.m4a':'audio/mp4'};
(async()=>{
 const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']});
 const p=await b.newPage({viewport:{width:1280,height:720}});
 p.on('pageerror',e=>console.log('[pageerror]',e.message.slice(0,200)));
 await p.route('**/*',async r=>{
  const u=new URL(r.request().url());
  let fp=path.join(ROOT,u.host,decodeURIComponent(u.pathname));
  if(u.search) fp+='__q_'+encodeURIComponent(u.search.slice(1)).slice(0,80);
  if(fs.existsSync(fp)&&fs.statSync(fp).isFile()){ let body=fs.readFileSync(fp); if(u.pathname.includes('app.818fe28c.js')) body=Buffer.from(body.toString().replace('n.events.lose.watch(async()=>{','n.events.lose.watch(async()=>{return;')); return r.fulfill({status:200,body,headers:{'content-type':mime[path.extname(u.pathname)]||(r.request().resourceType()==='script'?'text/javascript':'application/octet-stream'),'access-control-allow-origin':'*'}});}
  return r.abort();
 });
 await p.goto('https://www.cartier.com/en-ca/thefabulouscartierjourney.html',{waitUntil:'domcontentloaded'});
 await p.waitForTimeout(12000);
 // dismiss cookie banners if any
 for(const t of ['Accept','Accept All','I agree']) { const el=p.getByRole('button',{name:t}); if(await el.count()) await el.first().click().catch(()=>{}); }
 await p.getByText('Start your journey',{exact:false}).first().click({timeout:10000}).catch(e=>console.log('start click',e.message.slice(0,100)));
 const t0=Date.now(); let n=0, lastShot=0;
 while((Date.now()-t0)/1000<DUR){
   const s=(Date.now()-t0)/1000;
   if(s-lastShot>=5){ lastShot=s; await p.screenshot({path:`${OUT}/f${String(n++).padStart(3,'0')}_${Math.round(s)}s.png`});
     const txt=(await p.evaluate(()=>document.body.innerText).catch(()=>'')).replace(/\s+/g,' ');
     const m=txt.match(/(Continue|Try again|Congratulations|Play again|Score)/g); if(m) console.log(Math.round(s),'ui:',[...new Set(m)].join(','));
     for(const t of ['Continue']) { const el=p.getByRole('button',{name:t,exact:true}); if(await el.count() && await el.first().isVisible().catch(()=>false)) { console.log('click',t); await el.first().click().catch(()=>{}); } }
   }
   await p.mouse.click(640,360).catch(()=>{});
   await p.keyboard.down('Space'); await p.waitForTimeout(350); await p.keyboard.up('Space'); await p.waitForTimeout(450);
 }
 await b.close();
})();
