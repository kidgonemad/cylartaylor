import json,sys,os
from PIL import Image
B,OUT=sys.argv[1],sys.argv[2]
m=json.load(open(sys.argv[3]))
for g,v in m.items():
  if v['type']!='texturePacker': continue
  h=v['files']['TP'][0]
  meta=json.load(open(f"{B}/{h.split('/')[1]}.json")); img=Image.open(f"{B}/{h.split('/')[1]}.png").convert('RGBA')
  frames=meta['frames']; frames=frames.items() if isinstance(frames,dict) else [(f['filename'],f) for f in frames]
  od=os.path.join(OUT,g.replace('sprites-','')); os.makedirs(od,exist_ok=True)
  img.save(os.path.join(od,'_sheet.png')); names=[]
  for n,f in frames:
    r=f['frame']; c=img.crop((r['x'],r['y'],r['x']+(r['h'] if f.get('rotated') else r['w']),r['y']+(r['w'] if f.get('rotated') else r['h'])))
    if f.get('rotated'): c=c.rotate(90,expand=True)
    fn=n.replace('/','_'); fn=fn if fn.endswith('.png') else fn+'.png'; c.save(os.path.join(od,fn)); names.append(n)
  print(g,len(names),names[:12])
