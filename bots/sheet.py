import sys
from PIL import Image,ImageDraw
out,cols,w,h=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]);n=sys.argv[5:]
W=Image.new('RGB',(cols*w,((len(n)+cols-1)//cols)*h));d=ImageDraw.Draw(W)
import os
n=[f for f in n if os.path.exists(f) or print("missing",f)]
for i,f in enumerate(n): W.paste(Image.open(f).convert('RGB').resize((w,h)),((i%cols)*w,(i//cols)*h));d.text(((i%cols)*w+6,(i//cols)*h+4),f,fill=(255,255,0))
W.save(out,quality=90)
