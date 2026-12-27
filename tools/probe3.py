"""Разведка 3: структура скриптов Naninovel."""
import json, os, sys
import UnityPy

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
AA = os.path.join(GAME, "StreamingAssets", "aa", "StandaloneWindows64")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8")]


def short(v, depth=0):
    if isinstance(v, dict):
        return {k: short(x, depth + 1) for k, x in list(v.items())[:12]}
    if isinstance(v, list):
        return [short(x, depth + 1) for x in v[:3]] + ([f"... ({len(v)} items)"] if len(v) > 3 else [])
    if isinstance(v, str) and len(v) > 200:
        return v[:200] + "..."
    return v


first = True
for r in rows:
    hit = [m for m in r["mono"] if m[2][:2] == ["path", "textMap"]]
    if not hit:
        continue
    env = UnityPy.load(os.path.join(AA, r["bundle"]))
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            names = [n.m_Name for n in o.serialized_type.node.m_Children]
        except Exception:
            continue
        if "textMap" not in names:
            continue
        t = o.read_typetree()
        tm = t["textMap"]
        keys = list(tm.keys())
        n = len(tm.get("idToText", {}).get("ids", [])) if isinstance(tm.get("idToText"), dict) else "?"
        chars = sum(len(x) for x in tm["idToText"]["values"]) if n != "?" else 0
        print(r["bundle"], t["m_Name"], "path=", t["path"], "size=", o.byte_size, "lines=", len(t["lines"]), "texts=", n, "chars=", chars, "container=", r["container"][:2])
        if first and t["m_Name"].startswith("d1"):
            first = False
            print("TOP KEYS", list(t.keys()), "textMap keys", keys)
            print(json.dumps(short(t), ensure_ascii=False, indent=1)[:6000])
            ids = tm["idToText"]["ids"]; vals = tm["idToText"]["values"]
            for i in range(0, 60):
                print("   ", ids[i], "=>", repr(vals[i])[:220])
            refs = t["references"]
            print("REFS", json.dumps(short(refs), ensure_ascii=False)[:3000])
