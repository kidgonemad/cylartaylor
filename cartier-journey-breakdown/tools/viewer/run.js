const { chromium } = require('playwright');const fs=require('fs'),path=require('path');
const V=__dirname, WA=process.argv[2], OUT=process.argv[3];
(async()=>{
 const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const p=await b.newPage({viewport:{width:1200,height:900}}); p.on('console',m=>m.type()==='error'&&console.log('[c]',m.text().slice(0,200))); p.on('pageerror',e=>console.log('[pe]',e.message));
 await p.route('http://local/**',r=>{const u=new URL(r.request().url());let fp=u.pathname.startsWith('/asset/')?path.join(WA,u.pathname.slice(7)):path.join(V,u.pathname==='/'?'index.html':u.pathname);
  const ext=path.extname(fp);const ct={'.js':'text/javascript','.html':'text/html','.wasm':'application/wasm'}[ext]||'application/octet-stream';
  fs.existsSync(fp)?r.fulfill({body:fs.readFileSync(fp),headers:{'content-type':ct}}):(console.log('404',fp),r.fulfill({status:404}));});
 await p.goto('http://local/'); await p.waitForFunction(()=>window.ready);
 const jobs=JSON.parse(fs.readFileSync(V+'/jobs.json'));
 for(const j of jobs){
  const views=j.env?[{az:0,el:0.15,dist:0.55},{az:0.6,el:0.35,dist:0.8},{az:-0.8,el:0.1,dist:0.35}]:[{az:0.6,el:0.25},{az:-2.2,el:0.15},{az:0,el:0.05}];
  try{const res=await p.evaluate(([j,v])=>render(j,v),[j,views]);
   res.shots.forEach((s,i)=>fs.writeFileSync(`${OUT}/models/${j.name}_view${i+1}.png`,Buffer.from(s.split(',')[1],'base64')));
   console.log(j.name,'size',res.size);}catch(e){console.log('ERR',j.name,e.message.slice(0,200))}
 }
 await b.close();
})();
