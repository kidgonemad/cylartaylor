const {chromium,devices}=require('playwright');(async()=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage(devices['iPhone 13']);const e=[];p.on('pageerror',x=>e.push(x.message));
await p.goto(`http://127.0.0.1:${process.env.PORT||8134}/world/?dbg=1&quality=low`);await p.waitForFunction(()=>document.getElementById('loader').hidden,null,{timeout:200000,polling:500});
for(const [n,x,z,f] of [['room',.25,-5.4,Math.PI],['porch',0,-1,Math.PI],['meadow',1,5,Math.PI],['house',1,8,0],['fire',1.2,16,Math.PI]]){
await p.evaluate(([x,z,f])=>__SKILLBAY__.study().act({engage:1,place:[x,z],face:f}),[x,z,f]);const l=[];for(let i=0;i<4;i++){await p.waitForTimeout(3000);l.push(await p.evaluate(()=>{const s=__SKILLBAY__.study();return (s.triangles/1e6).toFixed(2)+'/'+s.calls}))}
console.log(n,l.join('  '))}
console.log(e);await b.close()})()
