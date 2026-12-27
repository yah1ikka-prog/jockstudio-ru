"""Сводит части перевода всех сценариев, выравнивает повторы и термины. Печатает краткую сводку."""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "tools")
names = [m["file"][:-5] for m in json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8")) if m["texts"]]
if os.path.exists(os.path.join(ROOT, "work", "src", "ui.json")):
    names.append("ui")
verbose = "-v" in sys.argv
for name in names:
    out = subprocess.run([sys.executable, os.path.join(T, "merge.py"), name], capture_output=True, text=True, encoding="utf-8").stdout
    lines = out.strip().split("\n")
    print(lines[0])
    probs = [l for l in lines[2:] if "ТЕГИ" in l or "НЕ ПЕРЕВЕДЕНО" in l]
    for l in (lines[1:] if verbose else probs[:12]):
        print("   ", l)
    # термины и точечные правки из fixes.txt нужны и интерфейсу: без них merge откатывает их к черновику
    d = "-"
    if name != "ui":
        d = subprocess.run([sys.executable, os.path.join(T, "dupes.py"), name, "--fix"], capture_output=True, text=True, encoding="utf-8").stdout
    f = subprocess.run([sys.executable, os.path.join(T, "termfix.py"), name], capture_output=True, text=True, encoding="utf-8").stdout
    print("    повторы:", d.strip().split("\n")[-1], "| термины:", f.strip().split("\n")[-1])
