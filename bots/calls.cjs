// every bed and call in the live page, by name; and what each spot of the walk sounds like
const {chromium,devices}=require('playwright');(async()=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']});
const p=await b.newPage({...devices['iPhone 13'],viewport:{width:200,height:300}});const e=[];p.on('pageerror',x=>e.push(x.message));p.on('console',m=>m.type()==='error'&&!/404/.test(m.text())&&e.push(m.text().slice(0,300)));
await p.goto(`http://127.0.0.1:${process.env.PORT||8134}/world/?dbg=1&quality=low`);await p.waitForFunction(()=>window.__fv&&document.getElementById('loader').hidden,null,{timeout:80000,polling:300});
await p.waitForTimeout(3000);console.log('tap ms',await p.evaluate(()=>{const t=performance.now();__fv.world.sound.start();return +(performance.now()-t).toFixed(0)}));
await p.waitForTimeout(1500);
for(const [n,x,z] of [['room',0,-5],['meadow',1,3],['shore',1.2,17]]){await p.evaluate(([x,z])=>__SKILLBAY__.study().act({engage:1,place:[x,z],face:Math.PI}),[x,z]);await p.waitForTimeout(2200);console.log(n,await p.evaluate(()=>__fv.world.sound.heard.beds.map(b=>b.name+(b.playing?'':'(NOT PLAYING)')+' '+b.drive).join(', ')))}
console.log('calls',await p.evaluate(()=>['horn','loon','dog','owl','second owl','logs','beam','shutter','hiss'].map(n=>n+':'+__fv.world.sound.call(n)).join(' ')));
console.log(await p.evaluate(()=>__fv.world.sound.heard.calls.map(c=>c.name+'@'+c.d).join(' ')),JSON.stringify(e));
await p.keyboard.down('w');await p.waitForTimeout(6000);console.log(JSON.stringify(await p.evaluate(()=>__fv.world.sound.footsteps)));await b.close()})()
