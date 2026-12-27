"""Отключает в translation/names_data.txt поля, которые оказались ключами (строки помечаются «#! »).

Проверено по коду игры (tools/code_il.py):
  outfitName — фон и скин фотосессии подбираются по имени наряда (PhotoshootGame.RunGame);
  propName   — анимация выбирается сравнением с 'bare' / 'couch' / 'high stool';
  destName, firstDestination, actionName, contactName — по ним ищутся объекты при загрузке сохранения
  (FreeTimeState, FindActionByName, ContactInfosObservableList), старые сохранения ломаются.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFF = ("outfitName", "propName", "destName", "firstDestination", "actionName", "contactName")
p = os.path.join(ROOT, "translation", "names_data.txt")
lines = open(p, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n")
n = 0
for i, l in enumerate(lines):
    if l.split("\t")[0] in OFF:
        lines[i] = "#! " + l; n += 1
open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
print("отключено строк:", n)
