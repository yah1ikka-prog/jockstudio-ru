"""dupes.py <script> [--fix] — одинаковые английские реплики с разным переводом (параллельные ветки).

Без --fix печатает группы. С --fix подставляет всем самый частый вариант (при равенстве — первый)
для реплик длиннее 25 знаков; короткие междометия не трогает (они зависят от контекста).
"""
import os, re, sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
fix = "--fix" in sys.argv
path = os.path.join(ROOT, "translation", name + ".txt")
blocks = [b.split("\n") for b in open(path, encoding="utf-8-sig").read().replace("\r\n", "\n").strip().split("\n\n")]
groups = defaultdict(list)
for b in blocks:
    if len(b) >= 3:
        groups[(b[0].split(" ", 1)[1] if " " in b[0] else "", b[1])].append(b)
n = changed = 0
for (who, en), bs in groups.items():
    variants = Counter(b[2] for b in bs)
    if len(variants) < 2 or len(en) <= 25:
        continue
    n += 1
    best = variants.most_common(1)[0][0]
    if fix:
        for b in bs:
            if b[2] != best:
                b[2] = best; changed += 1
    else:
        print(f"[{who}] {en[:110]}")
        for v, c in variants.most_common():
            print(f"    {c}x {v[:130]}")
print(f"групп с расхождениями: {n}; исправлено строк: {changed}")
if fix:
    open(path, "w", encoding="utf-8").write("\n\n".join("\n".join(b) for b in blocks) + "\n")
