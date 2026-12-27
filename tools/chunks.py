"""chunks.py <script> [размер] — режет work/src/<script>.json на части work/chunks/<script>.NN.txt.

Формат части: блоки через пустую строку — «#id говорящий» и английская строка.
В начале файла — контекст (конец предыдущей части), его переводить не нужно.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
size = int(sys.argv[2]) if len(sys.argv) > 2 else 300
CTX = 20
d = json.load(open(os.path.join(ROOT, "work", "src", name + ".json"), encoding="utf-8"))
out = os.path.join(ROOT, "work", "chunks")
os.makedirs(out, exist_ok=True)
if d:
    parts = -(-len(d) // size)
    size = -(-len(d) // parts)   # ровные части


def who(x):
    return "choice" if x["cmd"] == "AddChoice" else (x["author"] or "-")


n = 0
for k in range(0, len(d), size):
    part = d[k:k + size]
    lines = []
    if k:
        lines.append("=== КОНТЕКСТ (предыдущие реплики, НЕ переводить) ===")
        for x in d[max(0, k - CTX):k]:
            lines.append(f"{who(x)}: " + x["text"].replace("\n", "\\n"))
        lines.append("")
    lines.append("=== ПЕРЕВЕСТИ ===")
    lines.append("")
    for x in part:
        lines.append(f"#{x['id']} {who(x)}")
        lines.append(x["text"].replace("\n", "\\n"))
        lines.append("")
    fn = os.path.join(out, f"{name}.{n:02d}.txt")
    open(fn, "w", encoding="utf-8").write("\n".join(lines))
    print(os.path.basename(fn), len(part), sum(len(x["text"]) for x in part))
    n += 1
