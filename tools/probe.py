"""Разведка: контейнеры без расширения и содержимое data.unity3d."""
import json, os, sys
from collections import Counter
import UnityPy

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8")]

noext = Counter()
samples = {}
for r in rows:
    for c in r["container"]:
        if not os.path.splitext(c)[1]:
            k = "/".join(c.split("/")[:3])
            noext[k] += 1
            samples.setdefault(k, (c, r["bundle"], r["types"]))
print("== containers without extension")
for k, n in noext.most_common(40):
    print(n, k, "|", samples[k])

print("== data.unity3d")
env = UnityPy.load(os.path.join(GAME, "data.unity3d"))
types = Counter(o.type.name for o in env.objects)
print(types.most_common(30))
print("files:", list(env.files.keys())[:5])
cont = sorted(env.container.keys())
print("container", len(cont))
dirs = Counter("/".join(c.split("/")[:3]) for c in cont)
for d, n in dirs.most_common(60):
    print("  ", n, d)
sig = Counter(); ex = {}
for o in env.objects:
    if o.type.name == "MonoBehaviour":
        try:
            f = ",".join(n.m_Name for n in o.serialized_type.node.m_Children[4:12])
        except Exception:
            f = "?"
        sig[f] += 1
        ex.setdefault(f, (o.peek_name(), o.byte_size))
    elif o.type.name == "TextAsset":
        print("  TEXT", o.peek_name(), o.byte_size)
print("mono signatures in data.unity3d:")
for s, n in sig.most_common(80):
    print("  ", n, s, "|", ex[s])
