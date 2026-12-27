"""termfix.py <script> — единые термины: правит русские строки в translation/<script>.txt.

FIXES — замены по регулярным выражениям (None — во всех сценариях, иначе только в перечисленных).
translation/fixes.txt — точечные правки строк: сценарий <TAB> #id <TAB> новый перевод.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D2 = ("d2-day1", "d2-day2", "d2-day3", "d2-day4", "d2-day5")
FIXES = [
    (None, r"зал для занятий тоже полностью готов", "клубная комната тоже полностью готова"),
    (None, r"комната для занятий", "клубная комната"),
    (None, r"комнату для занятий", "клубную комнату"),
    (None, r"комнате для занятий", "клубной комнате"),
    (None, r"зал для занятий", "клубная комната"),
    (None, r"в комнату для съёмок", "в съёмочную"),
    (None, r"комната для съёмок", "съёмочная"),
    (None, r"комнате для съёмок", "съёмочной"),
    # club activity — «занятие в клубе»
    (D2, r"сегодняшн(юю|яя) встреч[уа] клуба", "сегодняшнее занятие в клубе"),
    (D2, r"([Вв])стреча клуба (никак )?не шла", lambda m: ("З" if m.group(1) == "В" else "з") + "анятие в клубе " + (m.group(2) or "") + "не шло"),
    (D2, r"Встреча клуба", "Занятие в клубе"),
    (D2, r"встреч[ау] клуба", "занятие в клубе"),
    (D2, r"встречи клуба", "занятия в клубе"),
    (D2, r"клубной встречи", "занятия в клубе"),
    (D2, r"перед сегодняшней встречей", "перед сегодняшним занятием"),
    (D2, r"к завтрашней встрече( клуба)?", "к завтрашнему занятию"),
    (D2, r"клубного мероприятия", "занятия в клубе"),
    (D2, r"клубном мероприятии", "занятии в клубе"),
    (D2, r"клубное мероприятие", "занятие в клубе"),
    (D2, r"клубные мероприятия", "занятия в клубе"),
    (D2, r"к клубным мероприятиям", "к занятиям в клубе"),
    (D2, r"таинственного мероприятия", "таинственного занятия"),
    (D2, r"таинственное мероприятие", "таинственное занятие"),
    (D2, r"\bIO\b", "Ио"),
    (D2, r"телефон(у|а|е|ом)? Oracle", "Оракул-фон\\1"),
    # closet — «кладовка», lounge — «лаунж»
    (D2, r"подсобк", "кладовк"),
    (D2, r"Подсобк", "Кладовк"),
    (("d2-day5",), r"в гостиной", "в лаунже"),
    (("Unique Actions",), r"в комнате отдыха", "в лаунже"),
    (D2, r"университетск(ий|ого|ом|ому) центр", lambda m: "Университетск" + m.group(1) + " центр"),
]
name = sys.argv[1]
path = os.path.join(ROOT, "translation", name + ".txt")
lines = {}
fp = os.path.join(ROOT, "translation", "fixes.txt")
if os.path.exists(fp):
    for line in open(fp, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n"):
        f = line.split("\t")
        if len(f) == 3 and f[0] == name:
            lines[f[1]] = f[2]
blocks = [b.split("\n") for b in open(path, encoding="utf-8-sig").read().replace("\r\n", "\n").strip().split("\n\n")]
n = 0
seen = set()
for b in blocks:
    if len(b) < 3:
        continue
    bid = b[0].split()[0]
    new = b[2]
    if bid in lines:
        new = lines[bid]; seen.add(bid)
    for scope, pat, rep in FIXES:
        if scope is None or name in scope:
            new = re.sub(pat, rep, new)
    if new != b[2]:
        print(" ", b[0], "|", b[2][:90], "->", new[:90])
        b[2] = new; n += 1
for bid in set(lines) - seen:
    print("  ! нет такой строки:", bid)
open(path, "w", encoding="utf-8").write("\n\n".join("\n".join(b) for b in blocks) + "\n")
print("исправлено строк:", n)
