"""Таблица «какой ответ опроса из демо 1 кому даёт очко» → «Опрос демо 1 — ответы.md» в корне проекта."""
import json, os, re
from catalog import ROOT

q = json.load(open(os.path.join(ROOT, "work", "quiz", "Day1Quiz.txt"), encoding="utf-8"))
ru = {}
L = open(os.path.join(ROOT, "translation", "quiz.txt"), encoding="utf-8").read().split("\n")
i = 0
while i + 2 < len(L):
    if L[i].startswith("#"):
        ru.setdefault(L[i + 1].strip(), L[i + 2].strip()); i += 3
    else:
        i += 1
NAMES = {"Leo": "Лео", "Avan": "Аван", "Bryce": "Брайс", "Yuuto": "Юто", "Zayne": "Зейн", "Derek": "Дерек"}
SETS = {"Trivial": "Простые", "Complex": "Серьёзные", "Suggestive": "С намёком", "Jokes": "Шуточные"}
out = ["# Опрос из демо 1: какой ответ кому даёт очко", "",
       "В опросе 16 вопросов: по 4 случайных из каждого блока. Каждый ответ даёт +1 одному парню.",
       "Сцены будут с тем, у кого очков строго больше, чем у каждого из остальных; при ничьей — с Брайсом.", ""]
order = set(); odd = 0
for s in q["questionSets"]:
    out += [f"## {SETS.get(s['name'], s['name'])} (задают {s['numberOfQuestionsToAsk']} из {len(s['questions'])})", "",
            "| Вопрос | " + " | ".join(NAMES.values()) + " |", "|---|" + "---|" * 6]
    for qu in s["questions"]:
        cell = {}
        seq = []
        for c in qu["choices"]:
            m = re.findall(r"@set (\w+)\+\+", c.get("addScores", ""))
            seq.append(",".join(m))
            for who in m:
                cell.setdefault(who, []).append(ru.get(c["name"].strip(), c["name"]))
            if len(m) != 1: odd += 1
        order.add(tuple(seq))
        out.append("| " + ru.get(qu["question"].strip(), qu["question"]).replace("|", "/") + " | " + " | ".join("; ".join(cell.get(k, ["—"])).replace("|", "/") for k in NAMES) + " |")
    out.append("")
open(os.path.join(ROOT, "Опрос демо 1 — ответы.md"), "w", encoding="utf-8").write("\n".join(out))
print("вопросов:", sum(len(s["questions"]) for s in q["questionSets"]), "нестандартных ответов:", odd, "порядков ответов:", len(order))
for o in list(order)[:4]: print("  порядок:", o)
print({k: q[k] for k in q if k != "questionSets"})
