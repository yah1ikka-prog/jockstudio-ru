"""Проверка: все ли строки translation/ui.txt (и других) читаются сборкой."""
import json, os, sys
from build import load_tl, TL
from catalog import ROOT

for name in sys.argv[1:] or ["ui"]:
    src = json.load(open(os.path.join(ROOT, "work", "src", name + ".json"), encoding="utf-8"))
    tl = load_tl(os.path.join(TL, name + ".txt"))
    miss = [x for x in src if x["id"] not in tl]
    print(name, "в исходнике:", len(src), "прочитано:", len(tl), "не прочитано:", len(miss))
    for x in miss[:70]:
        print("  ", x["id"], repr(x["text"][-25:]))
