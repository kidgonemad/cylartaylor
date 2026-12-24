// One thing from three sides:  node bots/around.cjs name x,y,z distance [heightAbove=0.4] [mood=home] [turn=0]   (same env as shot.cjs)
const {spawnSync}=require('child_process'),[,,n,at,d,h='0.4',m='home',t='0']=process.argv,[x,y,z]=at.split(',').map(Number);
const j=[0,1,2].map(k=>{const a=+t+(k-1)*0.95;return `${k+1}=${m}:${[x+Math.sin(a)*d,y+ +h,z+Math.cos(a)*d,x,y,z].map(v=>+v.toFixed(3)).join(',')}`});
process.exit(spawnSync('node',[__dirname+'/shot.cjs',n,...j],{stdio:'inherit'}).status)
