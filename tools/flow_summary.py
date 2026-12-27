"""Сжатая сводка по work\\flow: выборы с эффектом на симпатию, условия, открытие картинок."""
import json, os, re, sys
from catalog import ROOT

FLOW = os.path.join(ROOT, "work", "flow")
names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(FLOW) if f.endswith(".txt") and not f.startswith("Showcases"))
res = []
for n in names:
    blocks = []; cur = None
    for line in open(os.path.join(FLOW, n + ".txt"), encoding="utf-8").read().split("\n"):
        if line.startswith("# "):
            cur = [line[2:].strip(), []]; blocks.append(cur)
        elif cur and line.strip():
            cur[1].append(line)
    by = {b[0]: b[1] for b in blocks}
    targets = set()
    def effect(label):
        label = (label or "").split(".")[-1]
        body = by.get(label, [])
        eff = []
        for l in body:
            m = re.search(r'AddAffectionPoints (\{.*\})', l)
            if m:
                d = json.loads(m.group(1)); eff.append(f"{d.get('target')} {d.get('points', 1):+d}")
            m = re.search(r'UnlockImage \{"id": "([^"]+)"', l)
            if m: eff.append("картинка " + m.group(1))
            m = re.search(r'SetCustomVariable (\{.*\})', l)
            if m: eff.append(json.loads(m.group(1)).get("Expression", ""))
        return ", ".join(eff) or "—"
    res.append(f"\n================ {n} ================")
    for label, body in blocks:
        keep = []
        for l in body:
            s = l.strip()
            if s.startswith("…"): continue
            m = re.match(r'ВЫБОР «(.*)» → (\S+)(.*)', s)
            if m:
                targets.add(m.group(2).split(".")[-1])
                extra = re.sub(r"\{'AutoPlay': 1, 'ShowHandler': 1\}", "", m.group(3)).strip()
                keep.append(f"    ? {m.group(1)}  ⇒ {effect(m.group(2))}  (→{m.group(2)}) {extra}")
            elif s.startswith("AddAffectionPoints") and label in targets:
                continue
            elif s == "Stop {}" or s.startswith("Goto") and label in targets:
                continue
            else:
                keep.append("    " + l.rstrip())
        if keep:
            res.append(f"[{label}]"); res += keep
open(os.path.join(ROOT, "work", "flow_summary.txt"), "w", encoding="utf-8").write("\n".join(res))
print(len(res), "строк")
