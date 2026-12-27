"""Разведка: где в сценариях задаётся var_name (подпись безымянного говорящего) и другие строковые переменные."""
import json, os, re, sys
from collections import Counter
import UnityPy
from catalog import ROOT, original

manifest = json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8"))
names = Counter(); shapes = Counter(); sample = {}
other = Counter()
for m in manifest:
    env = UnityPy.load(original(m["bundle"]))
    for o in env.objects:
        if o.path_id != m["path_id"]:
            continue
        t = o.read_typetree()
        for r in t["references"]["RefIds"]:
            d = r.get("data")
            if not isinstance(d, dict):
                continue
            cls = r["type"]["class"]
            blob = json.dumps(d, ensure_ascii=False)
            if "var_name" in blob:
                shapes[cls] += 1
                sample.setdefault(cls, d)
                for p in d.values():
                    if isinstance(p, dict) and "raw" in p:
                        for part in p["raw"]["parts"]:
                            for mm in re.finditer(r"var_name\s*=\s*\"([^\"]*)\"", part.get("text", "") + " " + part.get("expression", "")):
                                names[mm.group(1)] += 1
            elif cls in ("SetCustomVariable",):
                for p in d.values():
                    if isinstance(p, dict) and "raw" in p:
                        for part in p["raw"]["parts"]:
                            for mm in re.finditer(r"(\w+)\s*=\s*\"([^\"]*[A-Za-z]{3}[^\"]*)\"", part.get("text", "")):
                                other[(mm.group(1), mm.group(2))] += 1
print("classes with var_name:", shapes.most_common())
for cls, d in sample.items():
    print("SAMPLE", cls, json.dumps(d, ensure_ascii=False)[:900])
print("var_name values:", len(names))
print(" | ".join(f"{k} {n}" for k, n in names.most_common()))
print("other string vars:", len(other))
print(" | ".join(f"{k[0]}={k[1]} {n}" for k, n in other.most_common(80)))
