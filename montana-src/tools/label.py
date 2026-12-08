import json
from PIL import Image,ImageDraw,ImageFont
d=json.load(open('meshes.json'))
TEX={'scene_1':[('scene_1',m) for m in ['Plane029','Plane037','Plane089','Plane090','Plane116','Plane124','Plane129','Plane130','Plane019','Plane021','Plane035','Plane044','Plane051','Plane067','Plane097','Plane098','Plane099','Plane100','Plane101','Plane102']],
'scene_1_bg':[('scene_1','First_Scene_-_Bg'),('scene_1','First_Scene_-_Bg001')],
'not_waterfall':[('scene_1','not_waterfall'),('scene_1','intro'),('scene_1','about')],
'scene_2':[('scene_2',m['name']) for m in d['scene_2']],'scene_3':[('scene_3',m['name']) for m in d['scene_3']],'scene_4':[('scene_4',m['name']) for m in d['scene_4']],
'Moving_extras':[('Moving_Extras',m['name']) for m in d['Moving_Extras'] if m['name']!='dirt_particle'],
'kpop':[('single_sheet','rumi002'),('single_sheet','rumi003')],'single_sheet':[('single_sheet','Single_Sheet_Baked')]}
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14) if __import__('os').path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') else ImageFont.load_default()
pieces={}
for tex,lst in TEX.items():
  im=Image.open('png/'+tex+'.png').convert('RGBA');W,H=im.size;bg=Image.new('RGBA',im.size,(255,0,255,255));bg.alpha_composite(im);im=bg.convert('RGB').resize((1024,1024));dr=ImageDraw.Draw(im)
  for f,name in lst:
    m=[x for x in d[f] if x['name']==name][0]
    for i,p in enumerate(m['pieces']):
      us=[u for u,v in p['uv']];vs=[v for u,v in p['uv']]
      key=f'{name}#{i}';pieces[key]={'tex':tex,'n':p['n'],'uv':[min(us),min(vs),max(us),max(vs)],'w':p['w'],'uvs':p['uv']}
      if p['n']!=4 and len(m['pieces'])>1: continue
      r=[min(us)*1024,min(vs)*1024,max(us)*1024,max(vs)*1024];dr.rectangle(r,outline=(255,0,0),width=2)
      lab=name.replace('Plane','P')+('#%d'%i if len(m['pieces'])>1 else '');dr.text((r[0]+3,r[1]+2),lab,fill=(0,0,0),font=font,stroke_width=2,stroke_fill=(255,255,0))
  im.save('lab_'+tex+'.jpg',quality=75)
json.dump(pieces,open('pieces.json','w'))
