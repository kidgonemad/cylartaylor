# the moon's near side out of the LRO wide angle mosaic (NASA/GSFC/Arizona State University, public domain), 16 times smaller
import rasterio,os,sys,numpy as np
from rasterio.windows import Window
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",CURL_CA_BUNDLE=os.environ.get("CURL_CA_BUNDLE","/root/.ccr/ca-bundle.crt"),GDAL_HTTP_MULTIPLEX="YES",GDAL_HTTP_VERSION="1.1",CPL_VSIL_CURL_CHUNK_SIZE="1048576",GDAL_HTTP_MAX_RETRY="5",GDAL_HTTP_RETRY_DELAY="1")
U="https://asc-astropedia.s3.us-west-2.amazonaws.com/Moon/LRO/LROC_WAC/ancillary/LRO_WAC_Mosaic_Global_303ppd_v3.tif"
W,H,K,B=109164,54582,16,4096
import threading; loc=threading.local()
def job(q):
    x,y=q
    if not hasattr(loc,"f"): loc.f=rasterio.open(U)
    w=min(B,X1-x); h=min(B,H-y); a=loc.f.read(1,window=Window(x,y,w,h)).astype(np.float32); h-=h%K; w-=w%K
    return x,y,a[:h,:w].reshape(h//K,K,w//K,K).mean((1,3))
X0=(W//4)//B*B; X1=W*3//4+B; out=np.zeros((H//K+1,(X1-X0)//K+1),np.float32)
Q=[(x,y) for y in range(0,H,B) for x in range(X0,X1,B)]; n=0
with ThreadPoolExecutor(12) as p:
    for x,y,a in p.map(job,Q): out[y//K:y//K+a.shape[0],(x-X0)//K:(x-X0)//K+a.shape[1]]=a; n+=1; n%20 or print(n,len(Q),flush=True)
np.save("near.npy",out.astype(np.uint8)); print("DONE",out.shape,X0)
