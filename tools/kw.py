"""kw.py <regex по английскому> [ширина] — показывает, как строки с этим словом переведены во всех сценариях."""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pat = re.compile(sys.argv[1], re.I)
width = int(sys.argv[2]) if len(sys.argv) > 2 else 110
for path in sorted(glob.glob(os.path.join(ROOT, "translation", "*.txt"))):
    name = os.path.basename(path)[:-4]
    if name in ("names", "defaultui", "vars", "ui"):
        continue
    for b in open(path, encoding="utf-8-sig").read().replace("\r\n", "\n").strip().split("\n\n"):
        b = b.split("\n")
        if len(b) < 3:
            continue
        m = pat.search(b[1])
        if m:
            s = max(0, m.start() - 25)
            print(f"{name[:8]} {b[0].split()[0]} | {b[1][s:s + 55]} | {b[2][:width]}")
