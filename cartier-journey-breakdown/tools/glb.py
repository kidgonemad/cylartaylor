import json,struct,sys,collections,re
def load(fp):
    b=open(fp,'rb').read(); l=struct.unpack('<I',b[12:16])[0]; return json.loads(b[20:20+l])
for name,fp in [(a,b) for a,b in (x.split('=') for x in sys.argv[1:])]:
    g=load(fp)
    nodes=g.get('nodes',[]); meshes=g.get('meshes',[]); mats=g.get('materials',[])
    verts=0
    for m in meshes:
        for p in m['primitives']:
            a=p['attributes'].get('POSITION'); verts+=g['accessors'][a]['count'] if a is not None else 0
    groups=collections.Counter(re.sub(r'[._]?\d+$','',n.get('name','?')) for n in nodes)
    print(f"\n### {name}: {len(nodes)} nodes, {len(meshes)} meshes, {len(mats)} materials, ~{verts} verts, anims={len(g.get('animations',[]))}, ext={g.get('extensionsUsed')}")
    print('  materials:',', '.join(m.get('name','?') for m in mats)[:600])
    print('  node groups:',', '.join(f"{k}x{v}" if v>1 else k for k,v in groups.most_common())[:1500])
    if g.get('animations'): print('  animations:',[a.get('name') for a in g['animations']])
