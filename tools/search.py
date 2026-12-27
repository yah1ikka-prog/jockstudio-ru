"""search.py <строка> — где в бандлах и data.unity3d встречается строка (в MonoBehaviour / TextAsset)."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
AA = os.path.join(GAME, "StreamingAssets", "aa", "StandaloneWindows64")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def scan(args):
    path, needles = args
    import UnityPy
    out = []
    try:
        env = UnityPy.load(path)
        for o in env.objects:
            if o.type.name not in ("MonoBehaviour", "TextAsset"):
                continue
            raw = bytes(o.get_raw_data())
            for n in needles:
                i = raw.find(n)
                if i >= 0:
                    try:
                        nm = o.peek_name()
                    except Exception:
                        nm = "?"
                    try:
                        fields = [c.m_Name for c in o.serialized_type.node.m_Children][4:10]
                    except Exception:
                        fields = []
                    out.append((os.path.basename(path), o.type.name, nm, o.path_id, len(raw), fields,
                                raw[max(0, i - 60):i + 200].decode("utf-8", "replace")))
                    break
    except Exception as e:
        out.append((os.path.basename(path), "ERR", repr(e)[:100]))
    return out


if __name__ == "__main__":
    s = sys.argv[1]
    needles = [s.encode("utf-8"), s.encode("utf-16-le")]
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8")]
    paths = [os.path.join(AA, r["bundle"]) for r in rows if r["types"].get("MonoBehaviour") or r["types"].get("TextAsset")]
    paths.append(os.path.join(GAME, "data.unity3d"))
    with ProcessPoolExecutor(20) as ex:
        for res in ex.map(scan, [(p, needles) for p in paths], chunksize=20):
            for r in res:
                print(r)
    print("scanned", len(paths))
