# The fallen leaves on the car (yard.js): the loose ones in Afterlight's litter
# picture, cut out one by one, with the teeth and the stalks theirs have lost
# in it -> textures/flora/fallen.ktx2, fallen1.ktx2 (4 by 4).
# python3 fallen.py dir; basisu -ktx2 -mipmap -mip_srgb -comp_level 2 -q 200
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from scipy import ndimage as nd
import sys
S=sys.argv[1]+'/' # (where litter-leaves.webp lies, and the sheets are written)
src=Image.open(S+'litter-leaves.webp').convert('RGBA'); A=np.array(src)
l,n=nd.label(A[...,3]>110)
P1=lambda pts:[(160+x/3,560+y/3) for x,y in pts]; P2=lambda pts:[(660+x/3,60+y/3) for x,y in pts]
box=lambda i:None
def comp(i,keep=None):
    """one island of the picture (keep: only what lies in this outline)"""
    m=(l==i+1); m=nd.binary_dilation(m,iterations=1); a=A[...,3]*m
    if keep: a=a*(poly(keep)>.5)
    return a.astype(np.uint8)
def poly(p):
    k=8; im=Image.new('L',(src.width*2,src.height*2),0); ImageDraw.Draw(im).polygon([(x*2,y*2) for x,y in smooth(p)],fill=255); return np.array(im.resize(src.size,1))/255.
def smooth(p,it=2):
    for _ in range(it):
        q=[]
        for i in range(len(p)):
            a,b=p[i],p[(i+1)%len(p)]; q+= [(.8*a[0]+.2*b[0],.8*a[1]+.2*b[1]),(.2*a[0]+.8*b[0],.2*a[1]+.8*b[1])]
        p=q
    return p
rng=np.random.default_rng(7)
def teeth(p):
    # its edge: walked in small steps, each a tooth out or a nick in
    p=np.array(smooth(p,3)); q=np.vstack([p,p[:1]]); d=np.hypot(*np.diff(q,axis=0).T); c=np.r_[0,np.cumsum(d)]; n=int(c[-1]/1.5)//2*2; t=np.arange(n)*c[-1]/n
    x=np.interp(t,c,q[:,0]); y=np.interp(t,c,q[:,1]); nx=np.roll(y,-1)-np.roll(y,1); ny=np.roll(x,1)-np.roll(x,-1); L=np.hypot(nx,ny)+1e-6
    area=np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y); s=1 if area>0 else -1; big=np.interp(t,np.linspace(0,c[-1],14),np.r_[(r:=rng.normal(0,.9,13)),r[0]])
    o=np.where(np.arange(n)%2==0,.75,-.45)*rng.uniform(.5,1.3,n)+big; return list(zip(x+s*nx/L*o,y+s*ny/L*o))
class Out:
    def __init__(s,p,stalk=None): s.p=teeth(p); s.stalk=stalk
ell=Out
L=[
 ('birch brown',comp(152)), ('yellow',ell(P2([(1440,1755),(1448,1720),(1500,1698),(1560,1700),(1600,1722),(1630,1745),(1605,1790),(1560,1835),(1500,1852),(1462,1830),(1445,1790)]),P2([(1447,1765),(1405,1790),(1330,1850)]))), ('greenish',comp(70)), ('tan point',ell(P1([(1060,1452),(1150,1455),(1200,1485),(1242,1522),(1200,1552),(1110,1612),(1055,1657),(1020,1620),(983,1580),(988,1530),(1015,1490)]),P1([(990,1585),(930,1600),(850,1655)]))),
 ('orange',ell(P2([(560,1128),(640,1128),(680,1160),(690,1210),(710,1240),(700,1300),(640,1347),(570,1320),(530,1270),(505,1210),(530,1150)]),P2([(688,1155),(740,1110),(765,1030)]))), ('orange small',ell(P2([(700,1125),(760,1113),(810,1140),(812,1190),(795,1240),(782,1287),(740,1255),(690,1220),(678,1170)]),P2([(782,1283),(800,1330),(790,1400)]))), ('red point',ell(P2([(1060,110),(1130,60),(1219,36),(1214,120),(1190,180),(1130,196),(1070,212),(1043,160)]),P2([(1062,200),(1030,240),(980,262)]))), ('big brown',ell(P1([(930,865),(1010,853),(1060,890),(1150,910),(1202,960),(1190,1000),(1130,1030),(1100,1060),(1095,1130),(1060,1182),(960,1217),(915,1160),(880,1080),(862,990),(880,900)]),P1([(1075,905),(1100,850),(1105,770)]))),
 ('pink point',ell(P1([(740,1095),(800,1085),(880,1140),(897,1165),(860,1240),(840,1337),(780,1305),(680,1270),(620,1210),(608,1180),(690,1150)]),P1([(800,1090),(815,1030),(870,980)]))), ('tan red',ell(P1([(800,45),(860,25),(912,30),(918,110),(905,160),(840,192),(780,165),(755,110),(765,65)]),P1([(765,150),(725,185),(705,240)]))), ('dark round',ell(P2([(1140,890),(1200,885),(1245,920),(1240,990),(1200,1045),(1150,1040),(1105,990),(1105,930)]),P2([(1240,935),(1290,915),(1330,870)]))), ('brown point',ell(P2([(1060,1640),(1105,1645),(1150,1728),(1225,1738),(1220,1790),(1150,1830),(1128,1887),(1095,1820),(1050,1750),(1040,1690)]),P2([(1070,1645),(1065,1590),(1040,1540)]))),
 ('green heart',ell(P2([(945,375),(1000,360),(1050,373),(1063,410),(1050,450),(1010,480),(988,517),(960,470),(933,420)]),P2([(1000,365),(1003,310),(1040,260)]))), ('curled',comp(388)), ('seed',comp(230)), ('speck',comp(35))]
N=4; T=192; out=Image.new('RGBA',(N*T,N*T),(0,0,0,0)); C=src.convert('RGB')
Q=4
def fill(c,w):
    acc=c*w[...,None]; f=c.copy(); done=w>0
    for r in (1,2,4,8,16):
        g=np.stack([nd.gaussian_filter(acc[...,i],r) for i in range(3)],-1); h=nd.gaussian_filter(w,r); ok=(~done)&(h>.02); f[ok]=(g/np.maximum(h,1e-6)[...,None])[ok]; done|=ok
    return f
for k,(name,a) in enumerate(L):
    o=a if isinstance(a,Out) else None
    if o:
        pts=o.p+(o.stalk or []); xs=[p[0] for p in pts]; ys=[p[1] for p in pts]; x0,x1,y0,y1=int(min(xs))-2,int(max(xs))+3,int(min(ys))-2,int(max(ys))+3; m=(poly(o.p)>.6)*(A[...,3]>200); m=m[y0:y1,x0:x1].astype(np.float32); m=nd.binary_erosion(m,iterations=1).astype(np.float32)
    else:
        ys,xs=np.where(a>40); x0,x1,y0,y1=xs.min()-1,xs.max()+2,ys.min()-1,ys.max()+2; m=a[y0:y1,x0:x1].astype(np.float32)/255
    c=np.array(C)[y0:y1,x0:x1].astype(np.float32); f=fill(c,(m>.85).astype(np.float32))
    im=Image.fromarray(np.clip(f,0,255).astype(np.uint8)); s=(T-12)/max(im.size); z=(max(1,round(im.width*s)),max(1,round(im.height*s))); im=im.resize(z,1).filter(ImageFilter.UnsharpMask(1.2,60,2))
    if o:
        al=Image.new('L',(z[0]*Q,z[1]*Q),0); d=ImageDraw.Draw(al); at=lambda p:((p[0]-x0)*s*Q,(p[1]-y0)*s*Q); d.polygon([at(p) for p in o.p],fill=255); al=al.resize(z,1)
        if o.stalk:
            sk=Image.new('L',(z[0]*Q,z[1]*Q),0); d=ImageDraw.Draw(sk); (ax,ay),(bx,by),(cx,cy)=map(at,o.stalk)
            for i in range(200):
                t=i/199; x=(1-t)**2*ax+2*t*(1-t)*bx+t*t*cx; y=(1-t)**2*ay+2*t*(1-t)*by+t*t*cy; r=Q*(1.5-.5*t+(.7 if t>.94 else 0)); d.ellipse((x-r,y-r,x+r,y+r),fill=255)
            sk=sk.resize(z,1); mean=f[m>.85].mean(0); im.paste(Image.new('RGB',z,tuple(int(v) for v in np.clip(mean*[1.05,.98,.8]+[14,10,4],0,255))),(0,0),sk.point(lambda v:int(v*(1.)))) ; al=Image.fromarray(np.maximum(np.array(al),np.array(sk)))
    else: al=Image.fromarray((m*255).astype(np.uint8)).resize(z,3).point(lambda v:max(0,min(255,int((v-90)*2.2))))
    p=((k%N)*T+(T-z[0])//2,(k//N)*T+(T-z[1])//2); t=im.convert('RGBA'); t.putalpha(al); out.paste(t,p); L[k]=(name,z,(x1-x0,y1-y0))
out.save(S+'fallen.png')
# no dark seam in its smaller sizes: round each leaf goes on in the colour of its nearest edge
a=np.array(out).astype(np.float32); d,ix=nd.distance_transform_edt(a[...,3]<200,return_indices=True); rgb=a[...,:3][ix[0],ix[1]]; rgb=np.where((d>0)[...,None],np.stack([nd.gaussian_filter(rgb[...,i],2) for i in range(3)],-1),rgb)
c=Image.fromarray(np.clip(rgb,0,255).astype(np.uint8)); al=out.getchannel('A')
for n,f in ((768,'fallen'),(512,'fallen1')):
    s=c.resize((n,n),1); s.putalpha(al.resize((n,n),1)); s.save(S+f'{f}.png')
