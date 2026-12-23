import urllib.request,concurrent.futures as c,os,time
# the US survey's 1/3 arc-second heights (3DEP, public domain), in 4 x 4 pieces
W0,W1,S0,N1=-114.40,-113.40,48.38,48.90;K=4;NX,NY=1800,1404
def g(k):
    i,j=k;f=f't{i}{j}.tif'
    if os.path.exists(f) and os.path.getsize(f)>1e6: return f,'have'
    dx,dy=(W1-W0)/K,(N1-S0)/K;b=f'{W0+i*dx},{S0+j*dy},{W0+(i+1)*dx},{S0+(j+1)*dy}'
    u=f'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox={b}&bboxSR=4326&imageSR=4326&size={NX},{NY}&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image'
    e=''
    for n in range(3):
        try:
            d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=50).read()
            if d[:2] in (b'II',b'MM'): open(f,'wb').write(d);return f,len(d)//1000
            e=d[:120]
        except Exception as x: e=repr(x)[:120]
        time.sleep(2+3*n)
    return f,'FAILED',e
for r in c.ThreadPoolExecutor(2).map(g,[(i,j) for j in range(K) for i in range(K)]): print(*r,flush=True)
