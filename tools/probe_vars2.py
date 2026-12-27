"""Разведка: используются ли переменные loc / var_name где-то кроме присваивания (сравнения, условия)."""
import json, os, re
from collections import Counter
import UnityPy
from catalog import ROOT, original

manifest = json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8"))
uses = Counter(); samples = {}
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
            for key, p in d.items():
                if not isinstance(p, dict):
                    continue
                blob = json.dumps(p, ensure_ascii=False)
                for mm in re.finditer(r"\b(loc|var_name)\b(\s*[=!<>]=?)?", blob):
                    kind = (cls, key, mm.group(1), (mm.group(2) or "").strip())
                    uses[kind] += 1
                    samples.setdefault(kind, (p.get("value") or blob)[:160])
for k, n in uses.most_common():
    print(n, k, "|", samples[k])
