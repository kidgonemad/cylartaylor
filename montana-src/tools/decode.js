const fs=require('fs'),path=require('path'),{PNG}=require('pngjs');
const [,,DIR,OUT]=process.argv;
require('./basis_transcoder.cjs')({wasmBinary:fs.readFileSync(process.argv[4])}).then(M=>{
 M.initializeBasis();
 for(const f of fs.readdirSync(DIR).filter(f=>f.endsWith('.ktx2'))){
  const k=new M.KTX2File(new Uint8Array(fs.readFileSync(DIR+'/'+f)));
  const w=k.getWidth(),h=k.getHeight();k.startTranscoding();
  const dst=new Uint8Array(k.getImageTranscodedSizeInBytes(0,0,0,13));k.transcodeImage(dst,0,0,0,13,0,-1,-1);
  const p=new PNG({width:w,height:h});p.data=Buffer.from(dst);fs.writeFileSync(OUT+'/'+f.replace('.ktx2','.png'),PNG.sync.write(p));
  console.log(f,w+'x'+h,'uastc',k.isUASTC());k.close();k.delete();}
});
