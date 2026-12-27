"""Достаёт картинки обучения (Assets/Images/Tutorials/*.png) в work\\tutorials\\orig и пишет список work\\tutorials\\index.json."""
import json, os
import UnityPy
from catalog import ROOT, original

out = os.path.join(ROOT, "work", "tutorials", "orig"); os.makedirs(out, exist_ok=True)
bundles = []
for line in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8"):
    if "Images/Tutorials/" in line:
        bundles.append(json.loads(line)["bundle"])
print("бандлов:", len(bundles))
idx = []
for b in sorted(set(bundles)):
    env = UnityPy.load(original(b))
    for o in env.objects:
        if o.type.name == "Texture2D":
            d = o.read()
            img = d.image
            img.save(os.path.join(out, d.m_Name + ".png"))
            idx.append({"bundle": b, "path_id": o.path_id, "name": d.m_Name, "w": d.m_Width, "h": d.m_Height, "format": str(d.m_TextureFormat), "mips": getattr(d, "m_MipCount", None)})
            print(f"{d.m_Name:<28} {d.m_Width}x{d.m_Height} {d.m_TextureFormat} mips={getattr(d, 'm_MipCount', None)} {b[:12]}")
json.dump(idx, open(os.path.join(ROOT, "work", "tutorials", "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("картинок:", len(idx))
