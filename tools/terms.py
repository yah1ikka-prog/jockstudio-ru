"""Частотный список имён/терминов и образцы речи персонажей — для словаря."""
import json, os, re, sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "src")
caps = Counter(); authors = Counter(); samples = defaultdict(list); tags = Counter(); multi = Counter()
for fn in sorted(os.listdir(SRC)):
    for x in json.load(open(os.path.join(SRC, fn), encoding="utf-8")):
        t = x["text"]
        authors[x["author"]] += 1
        for m in re.finditer(r"(?<![.!?…\"“] )(?<!^)\b([A-Z][a-z]+(?: [A-Z][a-z]+)*)\b", t):
            caps[m.group(1)] += 1
        for m in re.finditer(r"<[^>]+>|\{[^}]+\}|\[[^\]]+\]|\\[a-z]", t):
            tags[m.group(0)] += 1
        if len(t) > 60 and len(samples[x["author"]]) < 400:
            samples[x["author"]].append(t)
print("AUTHORS", authors.most_common())
print("TAGS", tags.most_common(60))
print("CAPS")
print(" | ".join(f"{k} {n}" for k, n in caps.most_common(330)))
import random
random.seed(1)
for a in authors:
    if a in ("ace", "var", ""):
        continue
    print("==", a)
    for s in random.sample(samples[a], min(7, len(samples[a]))):
        print("   ", s[:240])
