import plistlib,sys,os,urllib.parse,json
d=plistlib.load(open(sys.argv[1],'rb')); out=sys.argv[2]
idx=[]
def save(r):
    u=r.get('WebResourceURL','')
    if u.startswith('data:'): return
    p=urllib.parse.urlsplit(u)
    path=p.path
    if path.endswith('/') or path=='': path+='index.html'
    if p.query: path+='__q_'+urllib.parse.quote(p.query,safe='')[:80]
    fp=os.path.join(out,p.netloc+path)
    os.makedirs(os.path.dirname(fp),exist_ok=True)
    open(fp,'wb').write(r.get('WebResourceData',b''))
    idx.append((u,fp,r.get('WebResourceMIMEType')))
save(d['WebMainResource'])
for r in d.get('WebSubresources',[]): save(r)
for i,sf in enumerate(d.get('WebSubframeArchives',[])):
    m=sf['WebMainResource']; print('subframe',i,m.get('WebResourceURL'),len(m.get('WebResourceData',b'')), len(sf.get('WebSubresources',[])))
    save(m)
    for r in sf.get('WebSubresources',[]): print('   ',r.get('WebResourceURL')[:120]); save(r)
json.dump(idx,open(os.path.join(out,'index.json'),'w'),indent=1)
