"""Скачивает открытые шрифты с кириллицей (Google Fonts, лицензии OFL / Apache) в fonts/src
и вытаскивает оригинальные шрифты игры в work/fonts_orig для сравнения метрик."""
import json, os, sys, urllib.request
import UnityPy
from fontTools.ttLib import TTFont

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
AA = os.path.join(GAME, "StreamingAssets", "aa", "StandaloneWindows64")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://raw.githubusercontent.com/google/fonts/main/"
FILES = {
    "SofiaSans.ttf": "ofl/sofiasans/SofiaSans%5Bwght%5D.ttf",
    "SofiaSans-OFL.txt": "ofl/sofiasans/OFL.txt",
    "SofiaSansSemiCondensed.ttf": "ofl/sofiasanssemicondensed/SofiaSansSemiCondensed%5Bwght%5D.ttf",
    "Montserrat.ttf": "ofl/montserrat/Montserrat%5Bwght%5D.ttf",
    "Montserrat-OFL.txt": "ofl/montserrat/OFL.txt",
    "RobotoSlab.ttf": "apache/robotoslab/RobotoSlab%5Bwght%5D.ttf",
    "RobotoSlab-LICENSE.txt": "apache/robotoslab/LICENSE.txt",
    "RussoOne.ttf": "ofl/russoone/RussoOne-Regular.ttf",
    "RussoOne-OFL.txt": "ofl/russoone/OFL.txt",
}
src = os.path.join(ROOT, "fonts", "src")
os.makedirs(src, exist_ok=True)
for name, path in FILES.items():
    dst = os.path.join(src, name)
    if not os.path.exists(dst):
        urllib.request.urlretrieve(BASE + path, dst)
    print("ok", name, os.path.getsize(dst))


def metrics(font):
    os2 = font["OS/2"]; hhea = font["hhea"]; upm = font["head"].unitsPerEm
    cmap = font.getBestCmap(); hmtx = font["hmtx"]
    adv = [hmtx[cmap[ord(c)]][0] for c in "abcdefghijklmnopqrstuvwxyz" if ord(c) in cmap]
    cap = [hmtx[cmap[ord(c)]][0] for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if ord(c) in cmap]
    cyr = sum(1 for c in cmap if 0x410 <= c <= 0x44F)
    return dict(upm=upm, asc=round(hhea.ascent / upm, 3), desc=round(hhea.descent / upm, 3), gap=round(hhea.lineGap / upm, 3),
                xh=round(getattr(os2, "sxHeight", 0) / upm, 3), caph=round(getattr(os2, "sCapHeight", 0) / upm, 3),
                lower=round(sum(adv) / max(len(adv), 1) / upm, 3), upper=round(sum(cap) / max(len(cap), 1) / upm, 3),
                weight=os2.usWeightClass, glyphs=len(cmap), cyr=cyr)


orig = os.path.join(ROOT, "work", "fonts_orig")
os.makedirs(orig, exist_ok=True)
print("== оригинальные шрифты игры")
for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8"):
    r = json.loads(l)
    if not r["font"]:
        continue
    env = UnityPy.load(os.path.join(AA, r["bundle"]))
    for o in env.objects:
        if o.type.name != "Font":
            continue
        t = o.read_typetree()
        data = bytes(t["m_FontData"]) if not isinstance(t["m_FontData"], (bytes, bytearray)) else bytes(t["m_FontData"])
        info = {"bundle": r["bundle"], "path_id": o.path_id, "cab": list(env.cabs.keys())[:1] if hasattr(env, "cabs") else "", "bytes": len(data)}
        if len(data) > 1000:
            p = os.path.join(orig, t["m_Name"] + (".otf" if data[:4] == b"OTTO" else ".ttf"))
            open(p, "wb").write(data)
            try:
                info.update(metrics(TTFont(p)))
            except Exception as e:
                info["err"] = repr(e)[:80]
        print(f"{t['m_Name']:<24}", {k: v for k, v in info.items() if k != "bundle"}, r["bundle"][:8], [k for k in t.keys()][:0])
print("== кандидаты (вариативные, по умолчанию)")
for name in FILES:
    if name.endswith(".ttf"):
        f = TTFont(os.path.join(src, name))
        axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes] if "fvar" in f else []
        print(f"{name:<28}", metrics(f), axes)
