import sys
from PIL import Image,ImageDraw,ImageFont
# ba.py out w h  label:file ...  (rows of two)
out,w,h=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); it=[a.split(':',1) for a in sys.argv[4:]]
rows=(len(it)+1)//2; S=Image.new('RGB',(w*2+12,rows*(h+12)-12),(18,16,14))
try: f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',26)
except: f=ImageFont.load_default()
for i,(l,p) in enumerate(it):
  im=Image.open(p).convert('RGB'); k=max(w/im.width,h/im.height); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); x=(im.width-w)//2;y=(im.height-h)//2; im=im.crop((x,y,x+w,y+h))
  d=ImageDraw.Draw(im); tw=d.textlength(l,font=f); d.rectangle((14,h-52,14+tw+24,h-14),fill=(18,16,14)); d.text((26,h-48),l,font=f,fill=(240,230,210))
  S.paste(im,((i%2)*(w+12),(i//2)*(h+12)))
S.save(out,quality=92)
