"""Разведка: какие подстановки GSUB в шрифте переключают кириллицу между болгарским и обычным начертанием."""
import os, sys
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in sys.argv[1:] or ["SofiaSans.ttf"]:
    f = TTFont(os.path.join(ROOT, "fonts", "src", fn))
    cmap = f.getBestCmap()
    gs = f["GSUB"].table
    print("==", fn)
    for sr in gs.ScriptList.ScriptRecord:
        langs = [l.LangSysTag for l in sr.Script.LangSysRecord]
        print(" script", sr.ScriptTag, "langs", langs)
    feats = gs.FeatureList.FeatureRecord
    cyr = {cmap[c]: chr(c) for c in range(0x400, 0x530) if c in cmap}
    for i, fr in enumerate(feats):
        if fr.FeatureTag not in ("locl",) and not fr.FeatureTag.startswith(("ss", "cv")):
            continue
        hits = {}
        for li in fr.Feature.LookupListIndex:
            lk = gs.LookupList.Lookup[li]
            for st in lk.SubTable:
                st = getattr(st, "ExtSubTable", st)
                m = getattr(st, "mapping", None)
                if m:
                    for a, b in m.items():
                        if a in cyr:
                            hits[cyr[a]] = b
        if hits:
            print(f"  feature #{i} {fr.FeatureTag}: " + " ".join(f"{k}>{v}" for k, v in sorted(hits.items()))[:700])
    # к каким языкам привязаны locl
    for sr in gs.ScriptList.ScriptRecord:
        if sr.ScriptTag != "cyrl":
            continue
        d = sr.Script.DefaultLangSys
        print("  cyrl default features:", sorted({feats[i].FeatureTag + "#" + str(i) for i in d.FeatureIndex if feats[i].FeatureTag == "locl"}))
        for l in sr.Script.LangSysRecord:
            print("  cyrl", l.LangSysTag, sorted({feats[i].FeatureTag + "#" + str(i) for i in l.LangSys.FeatureIndex if feats[i].FeatureTag == "locl"}))
    print("  glyph for в, д, т:", cmap.get(0x432), cmap.get(0x434), cmap.get(0x442))
