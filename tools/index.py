"""Индекс всех бандлов: какие ассеты где лежат. Пишет work/index.jsonl."""
import json, os, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
AA = os.path.join(GAME, "StreamingAssets", "aa", "StandaloneWindows64")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def scan(name):
    import UnityPy
    out = {"bundle": name, "types": {}, "container": [], "mono": [], "text": [], "font": []}
    try:
        env = UnityPy.load(os.path.join(AA, name))
        out["container"] = sorted(env.container.keys())[:400]
        types = Counter()
        for o in env.objects:
            t = o.type.name
            types[t] += 1
            if t == "MonoBehaviour":
                try:
                    fields = [n.m_Name for n in o.serialized_type.node.m_Children] if o.serialized_type and o.serialized_type.node else []
                except Exception:
                    fields = []
                try:
                    nm = o.peek_name()
                except Exception:
                    nm = None
                out["mono"].append([nm, o.byte_size, fields[4:14]])
            elif t in ("TextAsset", "Font"):
                try:
                    nm = o.peek_name()
                except Exception:
                    nm = None
                out["text" if t == "TextAsset" else "font"].append([nm, o.byte_size])
        out["types"] = dict(types)
        out["mono"] = out["mono"][:300]
    except Exception as e:
        out["error"] = repr(e)[:300]
    return out


if __name__ == "__main__":
    names = sorted(n for n in os.listdir(AA) if n.endswith(".bundle"))
    dst = os.path.join(ROOT, "work", "index.jsonl")
    with ProcessPoolExecutor(20) as ex, open(dst, "w", encoding="utf-8") as f:
        for i, r in enumerate(ex.map(scan, names, chunksize=40)):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("done", len(names))
