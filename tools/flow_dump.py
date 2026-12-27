"""Выгрузка «скелета» сценариев: метки, выборы, переходы, условия, симпатия, открытие картинок.
Результат: work\\flow\\<script>.txt (тексты выборов — по-русски из собранного перевода)."""
import json, os, sys
import UnityPy
from catalog import ROOT, original

OUT = os.path.join(ROOT, "work", "flow")
os.makedirs(OUT, exist_ok=True)
manifest = json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8"))
RAW = "--raw" in sys.argv

def ru_map(script):
    """id -> русский текст из translation\\<script>.txt (блоки: #id / EN / RU)."""
    p = os.path.join(ROOT, "translation", script + ".txt")
    m = {}
    if not os.path.exists(p):
        return m
    L = open(p, encoding="utf-8").read().split("\n")
    i = 0
    while i < len(L):
        if L[i].startswith("#") and i + 2 < len(L):
            m[L[i][1:].split()[0]] = (L[i + 2].strip() or L[i + 1].strip()) + (f" [{L[i + 1].strip()}]" if L[i + 2].strip() else "")
            i += 3
        else:
            i += 1
    return m

def val(x):
    """Достаёт значение из обёрток Naninovel {value, hasValue} / {name, value}."""
    if isinstance(x, dict):
        if "hasValue" in x:
            parts = (x.get("raw") or {}).get("parts") or []
            if any(p.get("expression") for p in parts):   # значение вычисляется выражением
                return "".join(p.get("text") or ("{" + p["expression"] + "}") for p in parts)
            return val(x["value"]) if x["hasValue"] else None
        if set(x) >= {"name", "value"} and len(x) == 2:
            n, v = val(x["name"]), val(x["value"])
            return f"{n}.{v}" if n and v else (v or n)
        if "parts" in x:
            return x
        return {k: val(v) for k, v in x.items()}
    if isinstance(x, list):
        return [val(v) for v in x]
    return x

SKIP = {"PrintText", "ModifyCharacter", "PlayVoice", "ModifyBackground", "HideActors", "Wait", "StopBgm", "Skip", "HidePrinter",
        "PlayBgm", "StopSfx", "PlaySfx", "HideAllCharacters", "StopVoice", "Spawn", "Delay", "WaitForInput", "ShowUI",
        "ArrangeCharacters", "HideUI", "SlideActor", "ProcessInput", "ModifyTextPrinter", "RemoveActors", "HideAllActors"}

for m in manifest:
    env = UnityPy.load(original(m["bundle"]))
    for o in env.objects:
        if o.path_id != m["path_id"]:
            continue
        t = o.read_typetree()
        refs = {r["rid"]: r for r in t["references"]["RefIds"]}
        tm = {}
        try:
            for k, v in zip(t["textMap"]["idToText"]["keys"], t["textMap"]["idToText"]["values"]):
                tm[k] = v
        except Exception:
            pass
        ru = ru_map(m["script"])
        if RAW:
            seen = set()
            for ln in t["lines"]:
                r = refs.get(ln["rid"]); c = r["type"]["class"]
                if c == "CommandScriptLine":
                    cr = refs.get(r["data"]["command"]["rid"]) if isinstance(r["data"].get("command"), dict) else None
                    c2 = cr["type"]["class"] if cr else "?"
                    if c2 in SKIP or c2 in seen: continue
                    seen.add(c2); print(m["script"], c2, json.dumps(cr["data"], ensure_ascii=False)[:1500])
                elif c not in seen:
                    seen.add(c); print(m["script"], c, json.dumps(r["data"], ensure_ascii=False)[:600])
            continue
        out = []
        prints = 0
        def flush():
            global prints
            if prints:
                out.append(f"    … {prints} реплик"); prints = 0
        for i, ln in enumerate(t["lines"]):
            r = refs.get(ln["rid"]); c = r["type"]["class"]; d = r.get("data") or {}
            if c == "LabelScriptLine":
                flush(); out.append(f"\n# {d.get('labelText') or d.get('LabelText') or d}")
            elif c == "GenericTextScriptLine":
                prints += 1
            elif c == "CommandScriptLine":
                cr = refs.get(d["command"]["rid"]); c2 = cr["type"]["class"]; cd = cr.get("data") or {}
                if c2 in SKIP:
                    continue
                v = {k: val(x) for k, x in cd.items() if k not in ("playbackSpot", "indent", "Wait", "ConditionalExpression")}
                cond = val(cd.get("ConditionalExpression"))
                if c2 == "SetCustomVariable" and str(v.get("Expression", "")).split("=")[0].strip() in ("loc", "var_name"):
                    continue
                flush()
                ind = "    " * (1 + (cd.get("indent") or 0))
                if c2 == "AddChoice":
                    parts = (v.get("ChoiceSummary") or {}).get("parts", []) if isinstance(v.get("ChoiceSummary"), dict) else []
                    txt = " ".join((ru.get(p.get("id")) or tm.get(p.get("id")) or p.get("text") or "") for p in parts)
                    extra = {k: x for k, x in v.items() if k not in ("ChoiceSummary", "GotoPath") and x not in (None, "", [], 0, False)}
                    out.append(f"{ind}ВЫБОР «{txt}» → {v.get('GotoPath')} {extra or ''}" + (f" ЕСЛИ {cond}" if cond else ""))
                else:
                    v = {k: x for k, x in v.items() if x not in (None, "", [], False) and not (isinstance(x, list) and all(y is None for y in x))}
                    out.append(f"{ind}{c2} {json.dumps(v, ensure_ascii=False)}" + (f" ЕСЛИ {cond}" if cond else ""))
        flush()
        open(os.path.join(OUT, m["script"].replace("/", "_") + ".txt"), "w", encoding="utf-8").write("\n".join(out))
        print(m["script"], len(out))
