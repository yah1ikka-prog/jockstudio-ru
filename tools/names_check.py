"""Проверка полей-названий: не служат ли значения ключами.

Для каждого значения из выбранных полей смотрит:
  D — есть точной строкой в коде игры (строковые константы .NET в Managed\\*.dll, кроме библиотек Unity/System)
  S — встречается в параметрах команд сценариев Naninovel (не в тексте реплик)
  C — встречается в каталоге Addressables (адрес ресурса)
  X — то же значение стоит в других полях данных (перечень полей)
Пишет work\\names_check.json и печатает сводку.
"""
import glob, json, os, re, sys
from collections import defaultdict
import UnityPy
import catalog
from catalog import ROOT, original
from ui_prepare import is_safe

FIELDS = ["actionName", "DisplayName", "sectionName", "categoryName", "tutorialName", "Subtopics[]", "TopicName", "EntryName",
          "tutorialCategory", "destName", "buildingName", "firstDestination", "words[]", "likes[]._name", "dislikes[]._name",
          "moveName", "trainingName", "outfitName", "poseName", "propName", "stageName", "itemName", "rarityNames[]",
          "headerMonths[]", "contactName", "firstName", "lastName", "subtitles[]", "effectName", "removesStatus", "defaultValue",
          "scriptText", "startNaniScript"]


def tail(field):
    f = re.sub(r"\.\[\]", "[]", field)
    for t in FIELDS:
        if f.endswith(t):
            return t


recs = json.load(open(os.path.join(ROOT, "work", "ui.json"), encoding="utf-8"))
vals = defaultdict(lambda: defaultdict(int))      # value -> field tail -> count
other = defaultdict(set)                           # value -> other fields
for r in recs:
    t = tail(r["field"])
    if t:
        vals[r["text"]][t] += 1
for r in recs:
    if r["text"] in vals and not tail(r["field"]):
        other[r["text"]].add(re.sub(r"\.\[\]", "[]", r["field"])[-40:] + ("*" if is_safe(r["field"]) else ""))

# код игры
dlls = {}
for p in glob.glob(os.path.join(catalog.GAME, "Managed", "*.dll")):
    n = os.path.basename(p)
    if re.match(r"(Unity|System|mscorlib|Mono\.|netstandard|Newtonsoft|spine|DOTween|Microsoft)", n, re.I):
        continue
    dlls[n] = open(p, "rb").read()
print("библиотеки с кодом:", ", ".join(sorted(dlls)))


def in_code(v):
    b = v.encode("utf-16-le")
    n = len(b) + 1
    pre = bytes([n]) if n < 0x80 else bytes([0x80 | (n >> 8), n & 0xFF])
    return [d for d, data in dlls.items() if pre + b + b"\x00" in data or pre + b + b"\x01" in data]


# параметры команд сценариев
manifest = json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8"))
params = []
for m in manifest:
    env = UnityPy.load(original(m["bundle"]))
    for o in env.objects:
        if o.path_id != m["path_id"]:
            continue
        for r in o.read_typetree()["references"]["RefIds"]:
            d = r.get("data")
            if isinstance(d, dict):
                for k, p in d.items():
                    if isinstance(p, dict) and isinstance(p.get("value"), str) and p["value"]:
                        params.append(p["value"])
                    if isinstance(p, dict):
                        for part in p.get("raw", {}).get("parts", []):
                            if not part.get("id") and part.get("text"):
                                params.append(part["text"])
pblob = "\n".join(set(params))
cat = open(catalog.CATALOG_ORIG, "rb").read()

out = {}
for v, fields in vals.items():
    if not re.search(r"[A-Za-z]{2}", v):
        continue
    flags = {"D": in_code(v), "S": v in pblob if len(v) > 3 else bool(re.search(r"(?<![\w-])" + re.escape(v) + r"(?![\w-])", pblob)),
             "C": v.encode("utf-8") in cat, "X": sorted(other.get(v, []))}
    out[v] = {"fields": dict(fields), **flags}
json.dump(out, open(os.path.join(ROOT, "work", "names_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

per = defaultdict(lambda: [0, 0, 0, 0, 0])
for v, o in out.items():
    for f in o["fields"]:
        p = per[f]; p[0] += 1; p[1] += bool(o["D"]); p[2] += bool(o["S"]); p[3] += bool(o["C"]); p[4] += bool(o["X"])
print(f"{'поле':<22} всего  код  сцен  кат  др.поля")
for f in FIELDS:
    if f in per:
        p = per[f]
        print(f"{f:<22} {p[0]:5} {p[1]:4} {p[2]:5} {p[3]:4} {p[4]:6}")
if "-v" in sys.argv:
    for v, o in out.items():
        if o["D"] or o["S"] or o["C"] or o["X"]:
            print(f"  {v[:34]!r:<38} {'/'.join(o['fields'])[:30]:<30} D={','.join(o['D'])[:30]} S={int(o['S'])} C={int(o['C'])} X={';'.join(o['X'])[:70]}")
