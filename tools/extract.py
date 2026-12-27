"""Извлекает текст сценариев Naninovel в work/src/<script>.json.

Каждая запись: {"id", "text", "cmd", "param", "author", "line"} в порядке появления в сценарии.
"""
import json, os, sys
from collections import Counter
import UnityPy

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
AA = os.path.join(GAME, "StreamingAssets", "aa", "StandaloneWindows64")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "src")


def script_bundles():
    for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8"):
        r = json.loads(l)
        if any(m[2][:2] == ["path", "textMap"] for m in r["mono"]):
            yield r["bundle"]


def iter_scripts(bundle):
    env = UnityPy.load(os.path.join(AA, bundle))
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            names = [n.m_Name for n in o.serialized_type.node.m_Children]
        except Exception:
            continue
        if "textMap" in names and "playlist" in names:
            yield env, o


def main():
    os.makedirs(SRC, exist_ok=True)
    manifest = []
    classes = Counter()
    for bundle in script_bundles():
        for env, o in iter_scripts(bundle):
            t = o.read_typetree()
            tm = dict(zip(t["textMap"]["idToText"]["keys"], t["textMap"]["idToText"]["values"]))
            refs = {r["rid"]: r for r in t["references"]["RefIds"]}
            seen = {}
            order = []
            for c in t["playlist"]["commands"]:
                r = refs.get(c["rid"])
                if not r:
                    continue
                cls = r["type"]["class"]
                data = r.get("data")
                if not isinstance(data, dict):
                    continue
                author = ""
                a = data.get("AuthorId")
                if isinstance(a, dict) and a.get("hasValue"):
                    author = a.get("value") or ""
                for pname, p in data.items():
                    if not isinstance(p, dict) or "raw" not in p:
                        continue
                    for part in p["raw"]["parts"]:
                        i = part.get("id")
                        if i and i in tm and i not in seen:
                            seen[i] = 1
                            classes[f"{cls}.{pname}"] += 1
                            order.append({"id": i, "text": tm[i], "cmd": cls, "param": pname, "author": author,
                                          "line": data.get("playbackSpot", {}).get("lineIndex", -1)})
            orphan = [i for i in tm if i not in seen]
            for i in orphan:
                order.append({"id": i, "text": tm[i], "cmd": "?", "param": "?", "author": "", "line": -1})
            name = t["path"].replace("/", "__")
            json.dump(order, open(os.path.join(SRC, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            chars = sum(len(x["text"]) for x in order)
            manifest.append({"script": t["path"], "file": name + ".json", "bundle": bundle, "path_id": o.path_id,
                             "texts": len(order), "chars": chars, "orphans": len(orphan)})
            print(f"{t['path']:<45} texts={len(order):<6} chars={chars:<7} orphans={len(orphan)} {bundle}")
    json.dump(manifest, open(os.path.join(ROOT, "work", "scripts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("TOTAL texts", sum(m["texts"] for m in manifest), "chars", sum(m["chars"] for m in manifest))
    print(classes.most_common(30))


if __name__ == "__main__":
    main()
