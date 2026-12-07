import sys
from PIL import Image, ImageFilter, ImageEnhance
G,BR,SIZE=sys.argv[1],sys.argv[2],int(sys.argv[3])
hashes=['0T2D-MmKqUQF','42RfTrpp_pzM','aKECxI6qYu4z','JgmT2vmIysk5','9JLqo09ytONN','RcR5K2nCPb39']
order=sys.argv[4].split(',')
for i,(h,n) in enumerate(zip(hashes,order),1):
    bg=Image.open(f'{BR}/originals/achievement-{i}.png').convert('RGB').resize((1000,1000))
    bg=ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(28))).enhance(0.9).convert('RGBA')
    s=Image.open(f'{BR}/seals/seal_{n}.png').convert('RGBA')
    f=SIZE/max(s.size); s=s.resize((round(s.width*f),round(s.height*f)),Image.LANCZOS)
    sh=Image.new('RGBA',s.size,(0,0,0,0)); sh.putalpha(s.split()[3].point(lambda v:int(v*0.45))); sh=sh.filter(ImageFilter.GaussianBlur(14))
    x,y=(1000-s.width)//2,(1000-s.height)//2
    bg.alpha_composite(sh,(x+6,y+12)); bg.alpha_composite(s,(x,y)); out=bg.convert('RGB')
    out.save(f'{G}/b/{h}.png',optimize=True); out.save(f'{G}/b/{h}.webp',quality=90); out.save(f'{G}/b/{h}.avif',quality=80)
    print(i,n)
