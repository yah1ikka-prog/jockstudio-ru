"""Разведка структуры сценариев: какие команды управляют ветвлением и открытием сцен."""
import json, os, sys
from collections import Counter
import UnityPy
from catalog import ROOT, original

manifest = json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8"))
cls = Counter(); sample = {}
shown = False
for m in manifest:
    env = UnityPy.load(original(m["bundle"]))
    for o in env.objects:
        if o.path_id != m["path_id"]:
            continue
        t = o.read_typetree()
        if not shown and m["script"] == "d2-day2":
            shown = True
            print("keys:", list(t.keys()))
            print("lines sample:", json.dumps(t["lines"][:6], ensure_ascii=False)[:900])
            print("playlist sample:", json.dumps(t["playlist"], ensure_ascii=False)[:500])
        for r in t["references"]["RefIds"]:
            d = r.get("data")
            c = r["type"]["class"]
            cls[c] += 1
            if isinstance(d, dict) and c not in sample and c not in ("PrintText",):
                vals = {k: (v.get("value") if isinstance(v, dict) and "value" in v else None) for k, v in d.items()}
                sample[c] = {k: v for k, v in vals.items() if v not in (None, "", 0, False)}
for c, n in cls.most_common():
    print(f"{n:6} {c:<28} {json.dumps(sample.get(c, {}), ensure_ascii=False)[:230]}")
