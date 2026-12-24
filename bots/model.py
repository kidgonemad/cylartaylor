"""Free scanned models (Poly Haven, CC0) with their pictures: python3 -I bots/model.py 1k|2k|4k name [name ...] -> bots/dl/models/<name>/<name>.gltf"""
import json, os, sys, urllib.request
o = urllib.request.build_opener(); o.addheaders = [("User-Agent", "asset-fetch/1.0")]; urllib.request.install_opener(o)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dl/models")
for n in sys.argv[2:]:
    g = json.load(urllib.request.urlopen(f"https://api.polyhaven.com/files/{n}"))["gltf"][sys.argv[1]]["gltf"]; b = os.path.join(out, n)
    for rel, url in [(f"{n}.gltf", g["url"])] + [(k, v["url"]) for k, v in g["include"].items()]:
        p = os.path.join(b, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p): urllib.request.urlretrieve(url, p)
    print("got", n, flush=True)
