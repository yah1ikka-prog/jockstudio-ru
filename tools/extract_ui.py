"""Извлекает строки интерфейса и данных (всё, кроме сценариев) в work/ui.json.

Запись: {"bundle", "path_id", "obj", "field", "text"} — field это путь к строке внутри ассета.
Печатает сводку по полям: сколько строк и пара примеров.
"""
import json, os, re, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
AA = os.path.join(GAME, "StreamingAssets", "aa", "StandaloneWindows64")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_FIELDS = {"m_Name", "scriptPath", "path", "m_SourceFontFileGUID", "m_SourceFontFilePath", "m_FamilyName", "m_StyleName",
               "characters", "m_MethodName", "m_TargetAssemblyTypeName", "m_StringArgument", "m_Mode"}
WORD = re.compile(r"[A-Za-z]{2,}")


def walk(v, path, out):
    if isinstance(v, dict):
        for k, x in v.items():
            if k in SKIP_FIELDS or k == "references" and False:
                continue
            walk(x, path + [k], out)
    elif isinstance(v, list):
        for x in v:
            walk(x, path + ["[]"], out)
    elif isinstance(v, str):
        if WORD.search(v):
            out.append((".".join(path), v))


def scan(bundle):
    import UnityPy
    res = []
    try:
        env = UnityPy.load(os.path.join(AA, bundle))
        for o in env.objects:
            if o.type.name == "TextAsset":
                d = o.read()
                if not d.m_Name.endswith((".skel", ".atlas")):
                    res.append((bundle, o.path_id, d.m_Name, "TextAsset", d.m_Script if isinstance(d.m_Script, str) else ""))
                continue
            if o.type.name != "MonoBehaviour":
                continue
            try:
                names = [n.m_Name for n in o.serialized_type.node.m_Children]
            except Exception:
                continue
            if "textMap" in names or "m_FaceInfo" in names or "m_GlyphTable" in names:
                continue
            if not any(n.m_Type == "string" or n.m_Children for n in o.serialized_type.node.m_Children[4:]):
                continue
            try:
                t = o.read_typetree()
            except Exception:
                continue
            out = []
            walk({k: v for k, v in t.items() if k not in ("m_GameObject", "m_Script", "m_Enabled")}, [], out)
            for f, s in out:
                res.append((bundle, o.path_id, t.get("m_Name", ""), f, s))
    except Exception as e:
        res.append((bundle, 0, "ERR", "ERR", repr(e)[:200]))
    return res


if __name__ == "__main__":
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8")]
    names = [r["bundle"] for r in rows if r["types"].get("MonoBehaviour") or r["types"].get("TextAsset")]
    allrows = []
    with ProcessPoolExecutor(20) as ex:
        for res in ex.map(scan, names, chunksize=8):
            allrows.extend(res)
    json.dump([dict(bundle=b, path_id=p, obj=n, field=f, text=s) for b, p, n, f, s in allrows],
              open(os.path.join(ROOT, "work", "ui.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    by = defaultdict(list)
    for b, p, n, f, s in allrows:
        by[f].append(s)
    print("всего строк", len(allrows), "полей", len(by))
    for f, v in sorted(by.items(), key=lambda x: -len(x[1])):
        uniq = list(dict.fromkeys(v))
        print(f"{len(v):>5} uniq={len(uniq):<5} chars={sum(len(x) for x in uniq):<7} {f} | " + " ¦ ".join(x[:50].replace("\n", "\\n") for x in uniq[:4]))
