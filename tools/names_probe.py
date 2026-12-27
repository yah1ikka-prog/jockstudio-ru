"""Разведка полей-названий (не вошедших в безопасный набор): поле, число строк, уникальных, примеры."""
import json, os, re, sys
from collections import defaultdict
from ui_prepare import is_safe

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
recs = json.load(open(os.path.join(ROOT, "work", "ui.json"), encoding="utf-8"))
by = defaultdict(list)
for r in recs:
    if is_safe(r["field"]):
        continue
    key = re.sub(r"\.\[\]", "[]", r["field"])
    by[key].append(r["text"])
rows = []
for f, vals in by.items():
    u = sorted(set(vals), key=lambda s: -vals.count(s))
    human = sum(1 for v in u if re.search(r"[A-Za-z]{3}", v) and not re.search(r"[/\\_]|^[a-z]+[A-Z]|\.(png|prefab|asset)$", v))
    rows.append((len(vals), len(u), human, f, u))
rows.sort(key=lambda r: -r[2])
for n, nu, human, f, u in rows:
    if human == 0 and "-a" not in sys.argv:
        continue
    print(f"{n:5} {nu:4} {human:4} | {f[-60:]:<60} | " + " ¦ ".join(x[:28].replace("\n", "\\n") for x in u[:5]))
