"""Готовит безопасные строки интерфейса к переводу: work/src/ui.json (тот же формат, что у сценариев).

Берутся только поля, которые игра показывает, но не использует как ключи:
надписи TMP (m_text) и описания / подсказки / сообщения.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAFE = re.compile(r"(^|\.)(m_text|destDesc|description|moveDescription|ioDialogue|tooltipText|confirmationMessage|"
                  r"resetToDefaultConfirmationMessage|clearPersistentDataConfirmationMessage)$|tooltipTexts\.\[\]$")


def is_safe(field):
    return bool(SAFE.search(field))


# поля-названия: переводятся по списку translation/names_data.txt (поле, значение -> перевод)
NAME_FIELDS = ("defaultValue", "actionName", "destName", "firstDestination", "words[]", "moveName", "trainingName", "outfitName",
               "poseName", "propName", "stageName", "rarityNames[]", "headerMonths[]", "contactName", "subtitles[]", "DisplayName")


def name_tail(field):
    """Имя поля-названия, которым заканчивается путь, или None."""
    f = field.replace(".[]", "[]")
    for t in NAME_FIELDS:
        if f == t or f.endswith("." + t):
            return t
    return None


def load_names():
    """{'поле\\tзначение': перевод} из translation/names_data.txt."""
    out = {}
    p = os.path.join(ROOT, "translation", "names_data.txt")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n"):
            f = line.split("\t")
            if len(f) == 3 and not line.startswith("#") and f[0] in NAME_FIELDS:
                out[f[0] + "\t" + f[1]] = f[2]
    return out


if __name__ == "__main__":
    rows = json.load(open(os.path.join(ROOT, "work", "ui.json"), encoding="utf-8"))
    seen = {}
    for r in rows:
        if not is_safe(r["field"]):
            continue
        t = r["text"]
        if not re.search(r"[A-Za-z]{2,}", t) or t.strip() in ("New Text", "Lorem ipsum"):
            continue
        label = r["field"].split(".")[-1].replace("[]", "").strip(".") or r["field"]
        if r["field"].endswith("tooltipTexts.[]"):
            label = "tooltip"
        if t not in seen:
            seen[t] = {"label": label, "obj": r["obj"], "n": 0}
        seen[t]["n"] += 1
    items = sorted(seen.items(), key=lambda x: (x[1]["label"] != "m_text", x[1]["label"], x[1]["obj"]))
    out = [{"id": f"u{i:x}", "text": t, "cmd": "ui", "param": v["label"], "author": (v["label"] + ("@" + v["obj"].replace(" ", "_") if v["obj"] else "")), "line": -1}
           for i, (t, v) in enumerate(items)]
    json.dump(out, open(os.path.join(ROOT, "work", "src", "ui.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("строк:", len(out), "знаков:", sum(len(x["text"]) for x in out))
