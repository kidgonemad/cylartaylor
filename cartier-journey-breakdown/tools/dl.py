import json,sys
m=json.load(open(sys.argv[1]))
urls=set()
for g,v in m.items():
  t=v.get('type')
  for name,e in v['files'].items():
    if isinstance(e,str): urls.add(e); continue
    if t in('img','texturePacker'):
      for x in e[3]: urls.add(f"{e[0]}.{x}")
      if t=='texturePacker': urls.add(e[0]+'.json')
    elif t=='gltf': urls.update(e)
    else: urls.add(e[0])
print('\n'.join(sorted(urls)))
