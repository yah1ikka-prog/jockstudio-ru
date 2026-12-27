"""Разведка шрифтов TMP: режим атласа, исходный шрифт, кириллица, fallback, кто чем пользуется."""
import json, os, sys
from collections import Counter, defaultdict
import UnityPy

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
AA = os.path.join(GAME, "StreamingAssets", "aa", "StandaloneWindows64")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8")]

fonts = {}   # (bundle, path_id) -> info
users = Counter()
bundle_ext = {}
for r in rows:
    has_font = any(m[2][:2] == ["m_Version", "m_FaceInfo"] for m in r["mono"])
    has_text = any("m_fontAsset" in m[2] for m in r["mono"])
    if not (has_font or has_text):
        continue
    env = UnityPy.load(os.path.join(AA, r["bundle"]))
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            names = [n.m_Name for n in o.serialized_type.node.m_Children]
        except Exception:
            continue
        if "m_FaceInfo" in names and "m_GlyphTable" in names:
            t = o.read_typetree()
            chars = [c["m_Unicode"] for c in t["m_CharacterTable"]]
            ext = [e.path for e in o.assets_file.externals]
            sf = t.get("m_SourceFontFile", {})
            fonts[(r["bundle"], o.path_id)] = dict(
                name=t["m_Name"], mode=t.get("m_AtlasPopulationMode"), src=(sf.get("m_FileID"), sf.get("m_PathID")),
                src_ext=ext[sf["m_FileID"] - 1] if sf.get("m_FileID", 0) > 0 and sf["m_FileID"] - 1 < len(ext) else "",
                chars=len(chars), cyr=sum(1 for c in chars if 0x400 <= c <= 0x4FF),
                fallback=[(f["m_FileID"], f["m_PathID"]) for f in t.get("m_FallbackFontAssetTable", [])],
                atlas=(t.get("m_AtlasWidth"), t.get("m_AtlasHeight")), pt=t["m_FaceInfo"].get("m_PointSize"),
                family=t["m_FaceInfo"].get("m_FamilyName"), style=t["m_FaceInfo"].get("m_StyleName"), size=o.byte_size,
                container=r["container"][:1])
        elif "m_fontAsset" in names and "m_text" in names:
            t = o.read_typetree()
            fa = t["m_fontAsset"]
            ext = [e.path for e in o.assets_file.externals]
            key = ext[fa["m_FileID"] - 1] if fa["m_FileID"] > 0 and fa["m_FileID"] - 1 < len(ext) else "local"
            users[(key, fa["m_PathID"])] += 1

print("== TMP font assets in bundles")
for (b, pid), f in sorted(fonts.items(), key=lambda x: x[1]["name"]):
    print(f"{f['name']:<38} mode={f['mode']} chars={f['chars']:<5} cyr={f['cyr']:<4} atlas={f['atlas']} pt={f['pt']} fam={f['family']}/{f['style']} "
          f"src={f['src']} {f['src_ext']} fb={f['fallback']} | {b} pid={pid} {f['container']}")
print("== users of font assets (external path, path_id) -> count")
for k, n in users.most_common(60):
    print(n, k)
