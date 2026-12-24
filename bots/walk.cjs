const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:320,height:180}});const e=[];p.on('pageerror',x=>e.push(x.message));
await p.goto(`http://127.0.0.1:${process.env.PORT||8134}/world/?dbg=1&quality=low`);await p.waitForFunction(()=>document.getElementById('loader').hidden,null,{timeout:200000,polling:500});
const r=await p.evaluate(async()=>{const S=__SKILLBAY__.study(),c=(x,z)=>S.act({clear:[x,z]});const {PATH}=await import('./scene.js');
const st=.1,k=(i,j)=>i+','+j,seen=new Set(),q=[[0,-55]],cross=new Set();const v0=c(0,-5.5);seen.add(k(0,-55));
const ok=v=>typeof v==='number'?v>=.38:!!v;
while(q.length){const [i,j]=q.pop();for(const [a,d] of [[1,0],[-1,0],[0,1],[0,-1]]){const x=i+a,z=j+d;if(Math.abs(x)>70||z<-120||z>30||seen.has(k(x,z)))continue;if(!ok(c(x*st,z*st)))continue;seen.add(k(x,z));q.push([x,z]);
if(j<-23.6&&z>=-23.6)cross.add('front x='+(x*st).toFixed(1));if(z*st<-9.6&&j*st>=-9.6&&Math.abs(x*st)<4.4)cross.add('back');}}
let inside=0;const map=[];for(let z=-94;z<=-20;z+=4){let s='';for(let x=-46;x<=46;x+=2)s+=seen.has(k(x,z))?'.':'#';map.push(s)}
let path=[];for(let i=0;i<PATH.length-1;i++)for(let f=0;f<1;f+=.1){const x=PATH[i][0]+(PATH[i+1][0]-PATH[i][0])*f,z=PATH[i][1]+(PATH[i+1][1]-PATH[i][1])*f;if(!ok(c(x,z)))path.push([x.toFixed(2),z.toFixed(2)])}
return {v0,outside:seen.has(k(0,10)),cross:[...cross],blockedPath:path,map}});
console.log(r.map.join('\n'));delete r.map;console.log(JSON.stringify(r));
await p.evaluate(()=>__SKILLBAY__.study().act({engage:1,place:[0,-4.6],face:Math.PI}));await p.keyboard.down('w');const tr=[];for(let i=0;i<7;i++){await p.waitForTimeout(4000);tr.push(await p.evaluate(()=>__fv.camera.position.toArray().map(v=>+v.toFixed(2))))}
console.log('W key',JSON.stringify(tr),JSON.stringify(e));await b.close()})()
