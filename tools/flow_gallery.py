"""Галерея: какие картинки есть и какие из них открываются сценариями."""
import json, os, re
from catalog import ROOT

g = json.load(open(os.path.join(ROOT, "work", "flow", "data_5.json"), encoding="utf-8"))
for k, v in g.items():
    if isinstance(v, list):
        print(f"{k}: список {len(v)}; пример: {json.dumps(v[0], ensure_ascii=False)[:260] if v else ''}")
    elif not isinstance(v, dict) or k in ("characterLetters",):
        print(f"{k}: {json.dumps(v, ensure_ascii=False)[:300]}")
unl = {}
flow = os.path.join(ROOT, "work", "flow")
for f in os.listdir(flow):
    if f.endswith(".txt"):
        label = ""
        for line in open(os.path.join(flow, f), encoding="utf-8"):
            if line.startswith("# "): label = line[2:].strip()
            m = re.search(r'UnlockImage \{"id": "([^"]+)"', line)
            if m: unl.setdefault(m.group(1), []).append(f[:-4] + ":" + label)
print("\nоткрывается сценариями:", len(unl))
ids = []
def walk(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if isinstance(v, str) and re.fullmatch(r"(cg|fx|sx)-[a-z0-9]+-\d+", v): ids.append((k, v))
            walk(v)
    elif isinstance(x, list):
        for v in x: walk(v)
walk(g)
keys = sorted({k for k, _ in ids}); print("поля с id:", keys, "всего id:", len(ids), "уникальных:", len({v for _, v in ids}))
allids = sorted({v for _, v in ids})
print("в галерее, но не открывается сценариями:", [i for i in allids if i not in unl])
print("открывается, но нет в галерее:", [i for i in sorted(unl) if i not in allids])
for i in sorted(unl):
    print(f"  {i:<10} {'; '.join(sorted(set(unl[i])))[:150]}")
