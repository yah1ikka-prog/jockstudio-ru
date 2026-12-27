"""merge.py <script> — проверяет части перевода translation/parts/<script>.NN.txt и собирает translation/<script>.txt.

Часть перевода: блоки через пустую строку — «#id» (после id может идти что угодно) и русская строка.
Проверки: все id на месте, теги совпадают, нет переносов, длина, остатки английского.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
src = json.load(open(os.path.join(ROOT, "work", "src", name + ".json"), encoding="utf-8"))
parts_dir = os.path.join(ROOT, "translation", "parts")
TAG = re.compile(r"<[^>]*>|\{[^}]*\}|\[[^\]]*\]")
ru = {}
for fn in sorted(os.listdir(parts_dir)) if os.path.isdir(parts_dir) else []:
    if not fn.startswith(name + ".") or not fn.endswith(".txt"):
        continue
    cur = None
    for line in open(os.path.join(parts_dir, fn), encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n"):
        if line.startswith("#"):
            cur = line[1:].split(" ")[0].strip()
        elif cur and line.strip():
            if cur in ru and ru[cur] is not None and cur + "!" not in ru:
                pass
            ru.setdefault(cur, line.strip())
            cur = None

# уже существующий перевод не теряем
old = {}
dst = os.path.join(ROOT, "translation", name + ".txt")
if os.path.exists(dst):
    for b in open(dst, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n\n"):
        l = [x for x in b.split("\n") if x]
        if len(l) >= 3 and l[0].startswith("#"):
            old[l[0][1:].split(" ")[0]] = l[2]

problems = []
out = []
done = 0
for x in src:
    i, en = x["id"], x["text"]
    t = ru.get(i) or old.get(i)
    who = "choice" if x["cmd"] == "AddChoice" else (x["author"] or "-")
    block = [f"#{i} {who}", en.replace("\r", "").replace("\n", "\\n")]
    if t:
        done += 1
        block.append(t)
        if sorted(TAG.findall(en)) != sorted(TAG.findall(t)):
            problems.append(f"ТЕГИ  #{i}: {en[:70]!r} -> {t[:70]!r}")
        if len(t) > max(30, len(en) * 1.45):
            problems.append(f"ДЛИНА #{i}: {len(en)} -> {len(t)}")
        if re.search(r"[A-Za-z]{4,}", TAG.sub("", t)) and not re.search(r"Jock Studio|Au revoir|[Mm]on |[Oo]ui|[Mm]erci|[Bb]onjour", t):
            problems.append(f"ЛАТИН #{i}: {t[:90]!r}")
        if re.search(r"[А-Яа-яЁё]", en) is None and re.search(r"[A-Za-z]", en) and not re.search(r"[А-Яа-яЁё]", t):
            problems.append(f"НЕ ПЕРЕВЕДЕНО #{i}: {t[:60]!r}")
    out.append("\n".join(block))
open(dst, "w", encoding="utf-8").write("\n\n".join(out) + "\n")
missing = [x["id"] for x in src if not (ru.get(x["id"]) or old.get(x["id"]))]
extra = sorted(set(ru) - {x["id"] for x in src})
print(f"{name}: переведено {done}/{len(src)}; нет перевода: {len(missing)} {missing[:15]}; лишние id: {extra[:10]}")
print(f"замечаний: {len(problems)}")
for p in problems[:60]:
    print("  ", p)
