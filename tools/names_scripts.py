"""Где значения полей-названий встречаются в параметрах команд сценариев (кроме loc= и var_name=)."""
import json, os, re, sys
from collections import defaultdict
import UnityPy
from catalog import ROOT, original

FIELDS = set(sys.argv[1:]) or {"destName", "buildingName", "actionName", "firstDestination", "outfitName", "trainingName", "moveName",
                               "stageName", "poseName", "propName", "likes[]._name", "subtitles[]", "DisplayName", "contactName"}
chk = json.load(open(os.path.join(ROOT, "work", "names_check.json"), encoding="utf-8"))
vals = [v for v, o in chk.items() if FIELDS & set(o["fields"])]
manifest = json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8"))
hits = defaultdict(lambda: defaultdict(int))
for m in manifest:
    env = UnityPy.load(original(m["bundle"]))
    for o in env.objects:
        if o.path_id != m["path_id"]:
            continue
        for r in o.read_typetree()["references"]["RefIds"]:
            d = r.get("data")
            if not isinstance(d, dict):
                continue
            cls = r["type"]["class"]
            for k, p in d.items():
                if not isinstance(p, dict):
                    continue
                texts = [p["value"]] if isinstance(p.get("value"), str) and p["value"] else []
                texts += [part["text"] for part in p.get("raw", {}).get("parts", []) if not part.get("id") and part.get("text")]
                for s in set(texts):
                    if s.startswith(("loc=", "var_name=")):
                        continue
                    for v in vals:
                        if v in s and re.search(r"(?<![\w-])" + re.escape(v) + r"(?![\w-])", s):
                            hits[v][f"{cls}.{k}: {s[:70]}"] += 1
for v in vals:
    if v in hits:
        tops = sorted(hits[v].items(), key=lambda x: -x[1])[:3]
        print(f"{v!r} ({sum(hits[v].values())}): " + " || ".join(f"{k} x{n}" for k, n in tops))
print("без упоминаний в сценариях:", len([v for v in vals if v not in hits]), "из", len(vals))
