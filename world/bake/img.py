import urllib.request,concurrent.futures as c,os,time,math
# the US survey's own aerial photographs (USGS National Map, public domain) over the same ground
Z=13;n=2**Z
X=lambda lo:(lo+180)/360*n
Y=lambda la:(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n
x0,x1,y0,y1=int(X(-114.40)),int(X(-113.40)),int(Y(48.90)),int(Y(48.38))
os.makedirs('im',exist_ok=True)
def g(k):
    x,y=k;f=f'im/{y}_{x}.jpg'
    if os.path.exists(f) and os.path.getsize(f)>200: return 0
    for t in range(3):
        try:
            d=urllib.request.urlopen(urllib.request.Request(f'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{Z}/{y}/{x}',headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()
            open(f,'wb').write(d);return len(d)
        except Exception as e: err=e;time.sleep(1+t*2)
    print('FAILED',k,repr(err)[:90],flush=True);return 0
L=[(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]
with c.ThreadPoolExecutor(6) as e: s=list(e.map(g,L))
print(x0,x1,y0,y1,len(L),'tiles',sum(s)//1000,'kB',sum(1 for x,y in L if os.path.exists(f'im/{y}_{x}.jpg')))
