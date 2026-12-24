// Pictures of the world, many from ONE load:
//   node bots/shot.cjs prefix name=mood:view [name=mood:view ...]     -> bots/out/prefix-name.png
//   mood: home | alone (storm) | must | blue | knock      view: 1..11, or x,y,z,lx,ly,lz (eye, what it looks at)
// env: SHAPE=phone (393x669, touch, small files) or desk (960x540, default); FINE=1 with SHAPE=phone: the phone's shape with the computer's files;
//      W,H sizes; DPR; Q extra address (&fov=30 zooms in); T0 seconds on the place's clock (the train passes: see train.js TRAIN.pass/period);
//      PORT; EV=file.js run once loaded; LT load limit ms; ST picture limit ms
const {chromium}=require('playwright'),fs=require('fs');(async()=>{const [,,pre,...jobs]=process.argv,t0=Date.now(),E=process.env,ph=E.SHAPE==='phone';
const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:+(E.W||(ph?393:960)),height:+(E.H||(ph?669:540))},...(ph&&!E.FINE?{hasTouch:true,isMobile:true,deviceScaleFactor:+(E.DPR||3)}:{deviceScaleFactor:+(E.DPR||1)})});const e=[];
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>m.type()==='error'&&e.push(m.text().slice(0,400)));p.on('response',r=>r.status()>=400&&e.push(r.status()+' '+r.url()));
const P=[['main.js','const shotParam = params','let shotParam = params'],['main.js','if (DEBUG) window.__fv = {','window.__set = (v, m, f) => { if (typeof v === "number") { shotParam = v - 1; w.player.setShot(shotParam); } else w.player.setShot({ pos: v.slice(0, 3), look: v.slice(3), roll: 0 }); followSong(m); MOOD.flash = f; frame = 0; stage.render(); }; if (DEBUG) window.__fv = {']];
await p.route('**/world/main.js*',async r=>{const x=await r.fetch();let t=await x.text();for(const [,s,d] of P){if(!t.includes(s))e.push('no match '+s.slice(0,50));t=t.replace(s,()=>d)}await r.fulfill({response:x,body:t})});
if(E.SUB){const [f,...q]=require(E.SUB);await p.route('**/world/'+f+'*',async r=>{const x=await r.fetch();let t=await x.text();for(const [a,b] of q){if(!t.includes(a))e.push('no match '+a.slice(0,50));t=t.replace(a,()=>b)}await r.fulfill({response:x,body:t})})}
await p.goto(`http://127.0.0.1:${E.PORT||8134}/world/?shot=1&still=1&dbg=1&quality=${E.QL||(ph&&!E.FINE?'low':'high')}`+(E.T0?'&t0='+E.T0:'')+(E.Q||''));
for(;;){if(e.some(x=>!/404|Failed to load/.test(x))||Date.now()-t0>+(E.LT||150000)){console.log('LOAD FAILED',JSON.stringify(e).slice(0,1500));await b.close();process.exit(1)}if(await p.evaluate(()=>!!(window.__set&&document.getElementById('loader').hidden)))break;await p.waitForTimeout(300)}console.log('loaded',((Date.now()-t0)/1000).toFixed(0)+'s');
if(E.EV)console.log(JSON.stringify(await p.evaluate(fs.readFileSync(E.EV,'utf8'))));
const M={home:"Love Doesn't Leave",alone:'Alone',must:'Must We',blue:'Blue Mountain',knock:"Somebody's Knockin'"};
const take=async(name,spec)=>{const [m,v,f]=spec.split(':');await p.evaluate(([v,m,f])=>window.__set(v,m,f),[v.includes(',')?v.split(',').map(Number):+v,M[m]||null,f===undefined?null:+f]);await p.waitForTimeout(300);await p.screenshot({path:`${__dirname}/out/${pre}-${name}.png`,timeout:300000})};
// a bench: the page stays open; each file put down as $LAB/<pre>.todo.js is run: (page, take) => ...
const todo=`${E.LAB}/${pre}.todo.cjs`,log=`${E.LAB}/${pre}.log`;fs.appendFileSync(log,'READY\n');const born=Date.now();
while(Date.now()-born<+(E.LIFE||5400000)){if(!fs.existsSync(todo)){await new Promise(r=>setTimeout(r,250));continue}
const f=`${E.LAB}/run${Date.now()}.cjs`;fs.renameSync(todo,f);const t=Date.now(),n0=e.length;let x='';try{x=await require(f)(p,take)}catch(q){x='FAILED '+q.message.slice(0,900)}
fs.appendFileSync(log,`DONE ${((Date.now()-t)/1000).toFixed(0)}s ${JSON.stringify(x??'')} ${JSON.stringify(e.slice(n0)).slice(0,1500)}\n`)}
await b.close()})()
