"""Правки шрифтов перед встраиванием."""


def russian_forms(font):
    """У Sofia Sans кириллица по умолчанию в болгарском начертании (в, д, т, л, и как рукописные),
    а привычные формы включаются языковой подстановкой locl для русского. Игра и PIL её не применяют,
    поэтому переносим подстановку прямо в таблицу символов. Возвращает число заменённых букв."""
    if "GSUB" not in font:
        return 0
    gs = font["GSUB"].table
    feats = gs.FeatureList.FeatureRecord
    idx = set()
    for sr in gs.ScriptList.ScriptRecord:
        if sr.ScriptTag != "cyrl":
            continue
        for l in sr.Script.LangSysRecord:
            if l.LangSysTag.strip() == "RUS":
                idx |= {i for i in l.LangSys.FeatureIndex if feats[i].FeatureTag == "locl"}
    mapping = {}
    for i in idx:
        for li in feats[i].Feature.LookupListIndex:
            for st in gs.LookupList.Lookup[li].SubTable:
                st = getattr(st, "ExtSubTable", st)
                mapping.update(getattr(st, "mapping", None) or {})
    n = 0
    for table in font["cmap"].tables:
        for cp, g in list(table.cmap.items()):
            if g in mapping:
                table.cmap[cp] = mapping[g]; n += 1
    return n
