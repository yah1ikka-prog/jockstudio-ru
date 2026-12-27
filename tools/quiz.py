"""Викторина первого дня (TextAsset Day1Quiz / SkipQuiz, JSON со вставками naniScript).

quiz.py            — вытащить строки в work\\src\\quiz.json и части для перевода в work\\chunks\\quiz.NN.txt
translate(text, tl) — подставить перевод в текст ассета (используется в build.py)
Идентификаторы: <ассет>.<номер по порядку обхода>.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE = "644efd015e204c766e5bcfb513f8a503.bundle"
ASSETS = ("Day1Quiz", "SkipQuiz")
PRINT = re.compile(r'(@print\s+text:")((?:[^"\\]|\\.)*)(")([^;]*)')


def walk(doc, name, fn):
    """Обходит документ; fn(id, kind, author, text) возвращает новый текст или None."""
    n = 0

    def nid():
        nonlocal n
        n += 1
        return f"{name}.{n:x}"

    def nani(s):
        def sub(m):
            a = re.search(r"author:(\w+)", m.group(4))
            new = fn(nid(), "print", a.group(1) if a else "", m.group(2))
            return m.group(1) + (m.group(2) if new is None else new.replace('"', "”")) + m.group(3) + m.group(4)
        return PRINT.sub(sub, s)

    def rec(v):
        if isinstance(v, list):
            for x in v:
                rec(x)
        elif isinstance(v, dict):
            for k in list(v):
                x = v[k]
                if isinstance(x, str):
                    if "@print" in x:
                        v[k] = nani(x)
                    elif k == "question" or (k == "name" and "addScores" in v):
                        new = fn(nid(), "question" if k == "question" else "choice", "", x)
                        if new is not None:
                            v[k] = new
                else:
                    rec(x)
    rec(doc)
    return doc


def translate(name, text, tl):
    doc = json.loads(text)
    hits = 0

    def fn(i, kind, author, s):
        nonlocal hits
        if i in tl:
            hits += 1
            return tl[i]
    walk(doc, name, fn)
    return json.dumps(doc, ensure_ascii=False, indent=4), hits


def main():
    import UnityPy
    from catalog import original
    items = []
    env = UnityPy.load(original(BUNDLE))
    for o in env.objects:
        if o.type.name == "TextAsset" and o.peek_name() in ASSETS:
            d = o.read()
            walk(json.loads(d.m_Script), d.m_Name, lambda i, kind, author, s: items.append({"id": i, "kind": kind, "author": author, "text": s, "cmd": "AddChoice" if kind == "choice" else "PrintText"}) and None)
    json.dump(items, open(os.path.join(ROOT, "work", "src", "quiz.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 260
    parts = max(1, round(len(items) / size))
    per = -(-len(items) // parts)
    for p in range(parts):
        chunk = items[p * per:(p + 1) * per]
        with open(os.path.join(ROOT, "work", "chunks", f"quiz.{p:02d}.txt"), "w", encoding="utf-8") as f:
            f.write(f"=== ЧАСТЬ quiz.{p:02d}: {len(chunk)} блоков ===\n\n")
            for it in chunk:
                who = it["author"] or {"question": "ВОПРОС", "choice": "вариант ответа"}[it["kind"]]
                f.write(f"#{it['id']} {who}\n{it['text']}\n\n")
    from collections import Counter
    print("строк:", len(items), "знаков:", sum(len(i["text"]) for i in items), "частей:", parts)
    print(Counter(i["kind"] for i in items), Counter(i["author"] for i in items))
    print("с точкой с запятой:", sum(";" in i["text"] for i in items), "| с \\:", sum("\\" in i["text"] for i in items),
          "| с тегами:", sum("<" in i["text"] for i in items), "| с {:", sum("{" in i["text"] or "[" in i["text"] for i in items))
    for it in items[:6] + items[60:66]:
        print(" ", it["id"], it["kind"], it["author"], "|", it["text"][:110])


if __name__ == "__main__":
    main()
