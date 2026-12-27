"""Сводка по work/index.jsonl."""
import json, os, re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8")]
print("bundles", len(rows), "errors", sum(1 for r in rows if "error" in r))
for r in rows:
    if "error" in r:
        print("  ERR", r["bundle"], r["error"][:120]); break
types = Counter()
for r in rows:
    types.update(r["types"])
print("types", types.most_common(25))
ext = Counter(); dirs = Counter()
for r in rows:
    for c in r["container"]:
        ext[os.path.splitext(c)[1].lower()] += 1
        dirs["/".join(c.split("/")[:4])] += 1
print("ext", ext.most_common(30))
print("dirs:")
for d, n in dirs.most_common(70):
    print("  ", n, d)
sig = Counter()
for r in rows:
    for nm, size, fields in r["mono"]:
        sig[",".join(fields)] += 1
print("mono signatures:")
for s, n in sig.most_common(40):
    print("  ", n, s)
print("text assets:", sum(len(r["text"]) for r in rows))
for r in rows:
    for t in r["text"][:3]:
        print("  ", r["bundle"], t)
    if r["text"]:
        pass
print("fonts:")
for r in rows:
    for t in r["font"]:
        print("  ", r["bundle"], t)
