// the furniture and the clutter (Poly Haven, CC0) -> models/room.bin, room1.bin: parts by finish, standing on their own middle
import { MeshoptSimplifier as S } from "./npm/node_modules/meshoptimizer/meshopt_simplifier.module.js";
import fs from "fs";
await S.ready; S.useExperimentalFeatures = true;
const K="/tmp/claude-0/s/374775380637/scratchpad/kitdl/",W="/home/user/cylartaylor/world/models/";
const NC={SCALAR:1,VEC2:2,VEC3:3,VEC4:4},CT={5126:Float32Array,5125:Uint32Array,5123:Uint16Array,5121:Uint8Array};
// name: [asset, which nodes, triangles on a computer, on a phone]
const L=[["sofa","sofa_03",/./,9000,2600],["table","WoodenTable_01",/./,2000,952],["rocker","Rockingchair_01",/./,11866,3000],["armchair","modern_arm_chair_01",/./,8916,2600],["stool","wooden_stool_01",/./,6000,1400],
["clock","mantel_clock_01",/./,9000,1800],["lantern","wooden_lantern_01",/./,8000,1700],["cases","vintage_suitcase",/./,12000,2600],["axe","wooden_axe",/./,3348,900],["pillows","throw_pillows_01",/./,5200,1200],
["books","book_encyclopedia_set_01",/book(0[1-9]|10)$/,4200,900],["book","book_encyclopedia_set_01",/book01$/,700,160],["lamp","vintage_oil_lamp",/lamp$|glass$/,5200,1300],["basket","wicker_basket_01",/./,9000,1700],
["bucket","wooden_bucket_01",/./,4000,900],["boots","rubber_boots",/dirt/,8000,1500],["hat","fishermans_hat",/./,5000,900],["binocular","vintage_binocular",/./,7000,1200],["bowl","wooden_bowl_01",/./,3000,600],["barrel","wine_barrel_01",/./,8000,1500],
["crate","wooden_crate_01",/./,5000,1000],["brasspot","brass_pot_01",/./,3760,900],["broom","wooden_broom",/./,5000,900],["can","watering_can_metal_01",/./,6000,1000],["teapot","tea_set_01",/teapot/,5200,1000],["cup","tea_set_01",/cup_small_01$/,2400,500],["saucer","tea_set_01",/saucer_circular_03$/,1000,240],["pole","modular_electricity_poles",/^preset_02_(pole|cap|connection_large_01|connection_small_01|ring_.*)$/,5200,1200],["pit","stone_fire_pit",/./,3887,1900],["spade","rusted_spade_01",/./,3600,700],["jerry","metal_jerrycan_green",/./,5200,1100],["tyre","old_tyre",/./,2880,900],["apple","food_apple_01",/./,1600,300],["board","wooden_cutting_board",/./,2400,400],["pan","brass_pan_01",/./,3200,700],["car","covered_car",/./,12000,5000]];
const mul=(a,b)=>{const r=new Float64Array(16);for(let c=0;c<4;c++)for(let i=0;i<4;i++){let s=0;for(let k=0;k<4;k++)s+=a[k*4+i]*b[c*4+k];r[c*4+i]=s}return r};
const mat=(n)=>{if(n.matrix)return n.matrix;const [x,y,z,w]=n.rotation||[0,0,0,1],[a,b,c]=n.scale||[1,1,1],t=n.translation||[0,0,0];return [(1-2*(y*y+z*z))*a,2*(x*y+z*w)*a,2*(x*z-y*w)*a,0,2*(x*y-z*w)*b,(1-2*(x*x+z*z))*b,2*(y*z+x*w)*b,0,2*(x*z+y*w)*c,2*(y*z-x*w)*c,(1-2*(x*x+y*y))*c,0,...t,1]};
const mats=new Set();
for(const [tag,a] of [["",3],["1",4]]){const head={},buf=[];let off=0;const put=(A)=>{const b=Buffer.from(A.buffer,A.byteOffset,A.byteLength),o=off,pad=(4-b.length%4)%4;buf.push(b,Buffer.alloc(pad));off+=b.length+pad;return o};
 for(const l of L){const [name,asset,re]=l,j=JSON.parse(fs.readFileSync(K+asset+"/"+asset+".gltf")),bin=fs.readFileSync(K+asset+"/"+decodeURIComponent(j.buffers[0].uri)),acc=(i)=>{const a=j.accessors[i],v=j.bufferViews[a.bufferView],T=CT[a.componentType],n=NC[a.type],o=bin.byteOffset+(v.byteOffset||0)+(a.byteOffset||0);return new T(bin.buffer.slice(o,o+a.count*n*T.BYTES_PER_ELEMENT))};
  const by=new Map(),walk=(i,M)=>{const n=j.nodes[i],m=mul(M,mat(n));if(n.mesh!==undefined&&re.test(n.name))for(const pr of j.meshes[n.mesh].primitives){const mt=j.materials[pr.material].name;if(/flame/.test(mt))continue;const P=acc(pr.attributes.POSITION),N=acc(pr.attributes.NORMAL),U=acc(pr.attributes.TEXCOORD_0),I=acc(pr.indices);const g=by.get(mt)||by.set(mt,{P:[],N:[],U:[],I:[]}).get(mt),b=g.P.length/3;for(let k=0;k<P.length;k+=3){const [x,y,z]=[P[k],P[k+1],P[k+2]];g.P.push(m[0]*x+m[4]*y+m[8]*z+m[12],m[1]*x+m[5]*y+m[9]*z+m[13],m[2]*x+m[6]*y+m[10]*z+m[14]);const [p,q,r]=[N[k],N[k+1],N[k+2]],v=[m[0]*p+m[4]*q+m[8]*r,m[1]*p+m[5]*q+m[9]*r,m[2]*p+m[6]*q+m[10]*r],e=Math.hypot(...v)||1;g.N.push(v[0]/e,v[1]/e,v[2]/e)}for(const u of U)g.U.push(u);for(const k of I)g.I.push(b+k)}
   for(const c of n.children||[])walk(c,m)};
  for(const r of j.scenes[j.scene||0].nodes)walk(r,[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
  if(!by.size){console.log("NONE",name,j.nodes.map(n=>n.name).join());continue}
  const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];let all=0;for(const g of by.values()){all+=g.I.length/3;for(let i=0;i<g.P.length;i++){lo[i%3]=Math.min(lo[i%3],g.P[i]);hi[i%3]=Math.max(hi[i%3],g.P[i])}}
  const c=[(lo[0]+hi[0])/2,lo[1],(lo[2]+hi[2])/2],s=Math.max(hi[0]-c[0],hi[1]-c[1],hi[2]-c[2]),parts=[];
  for(const [mt,g] of by){mats.add(asset+"/"+mt);const P=Float32Array.from(g.P,(v,i)=>v-c[i%3]),n=P.length/3,at=new Float32Array(n*5);for(let i=0;i<n;i++)at.set([g.N[i*3],g.N[i*3+1],g.N[i*3+2],g.U[i*2],g.U[i*2+1]],i*5);
   let I=Uint32Array.from(g.I);const t=Math.round(l[a]*g.I.length/3/all);if(I.length/3>t){let r=S.simplifyWithAttributes(I,P,3,at,5,[.3,.3,.3,.8,.8],null,t*3,1,[])[0];
     if(r.length/3>t*1.3){const key=new Map(),w=new Uint32Array(n);for(let i=0;i<n;i++){const k=[0,1,2].map(q=>Math.round(P[i*3+q]*20000)).join();if(!key.has(k))key.set(k,i);w[i]=key.get(k)}const q=S.simplify(Uint32Array.from(r,i=>i),P,3,t*3,.02,["Prune"])[0];if(q.length<r.length)r=q}I=r}
   const map=new Map(),ord=[];const J=Uint16Array.from(I,i=>{if(!map.has(i)){map.set(i,ord.length);ord.push(i)}return map.get(i)});if(ord.length>65535)throw name;
   const p=new Int16Array(ord.length*4),q=new Int8Array(ord.length*4),u=new Float32Array(ord.length*2);ord.forEach((i,k)=>{p.set([P[i*3]/s*32767,P[i*3+1]/s*32767,P[i*3+2]/s*32767],k*4);q.set([g.N[i*3]*127,g.N[i*3+1]*127,g.N[i*3+2]*127],k*4);u.set([g.U[i*2],g.U[i*2+1]],k*2)});
   const um=Math.max(...u),un=Math.min(...u),wrap=un<-.001||um>1.001;let uo=u;if(!wrap)uo=Uint16Array.from(u,v=>Math.max(0,Math.min(1,v))*65535);
   parts.push({m:mt,n:ord.length,p:put(p),q:put(q),u:put(uo),i:put(J),c:J.length,...(wrap?{w:1}:{})})}
  head[name]={s:+s.toFixed(5),b:[...lo.map((v,i)=>+(v-c[i]).toFixed(3)),...hi.map((v,i)=>+(v-c[i]).toFixed(3))],parts};console.log(tag||0,name,parts.map(p=>p.m+" "+p.c/3+(p.w?"W":"")).join(", "),"of",all,head[name].b.join(" "))}
 let h=Buffer.from(JSON.stringify(head));h=Buffer.concat([h,Buffer.alloc((4-h.length%4)%4,32)]);const e=Buffer.alloc(4);e.writeUInt32LE(h.length);fs.writeFileSync(W+`room${tag}.bin`,Buffer.concat([e,h,...buf]));console.log("bytes",(4+h.length+off)/1e6)}
fs.writeFileSync("room-mats.json",JSON.stringify([...mats]));
