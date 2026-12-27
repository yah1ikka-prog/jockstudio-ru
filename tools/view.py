"""view.py <script> [start] [count] — показать строки из work/src."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
count = int(sys.argv[3]) if len(sys.argv) > 3 else 40
d = json.load(open(os.path.join(ROOT, "work", "src", name + ".json"), encoding="utf-8"))
for x in d[start:start + count]:
    print(x["id"], x["cmd"], x["param"], x["author"], "|", x["text"][:260].replace("\n", "\\n"))
