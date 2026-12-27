"""Разведка 2: самые тяжёлые типы MonoBehaviour по суммарному размеру + ресурсы Naninovel в data.unity3d."""
import json, os, re, sys
from collections import Counter, defaultdict
import UnityPy

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8")]

size = Counter(); cnt = Counter(); ex = {}
for r in rows:
    for nm, sz, fields in r["mono"]:
        k = ",".join(fields[:6])
        size[k] += sz; cnt[k] += 1
        if k not in ex or sz > ex[k][1]:
            ex[k] = (nm, sz, r["bundle"])
print("== mono by total bytes")
for k, s in size.most_common(45):
    print(f"{s:>10} n={cnt[k]:<5} {k} | {ex[k]}")

print("== data.unity3d raw scan")
env = UnityPy.load(os.path.join(GAME, "data.unity3d"))
big = []
for o in env.objects:
    if o.type.name in ("MonoBehaviour", "TextAsset"):
        big.append((o.byte_size, o.type.name, o.peek_name(), o.path_id, o.assets_file.name))
big.sort(reverse=True)
for b in big[:60]:
    print("  ", b)
for o in env.objects:
    if o.type.name == "TextAsset" and o.peek_name() in ("Locales", "CharacterNames", "DefaultUI"):
        d = o.read()
        print("---", d.m_Name); print(d.m_Script[:1500])
