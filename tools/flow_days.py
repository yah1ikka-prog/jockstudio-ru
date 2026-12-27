"""Расписание свободных дней: где и когда какой персонаж, какие сцены запускаются. → work\\flow_days.txt"""
import json, os, sys
import UnityPy
from catalog import ROOT, AA, original

acts = {}      # path_id -> описание действия
days = []
for f in sorted(os.listdir(AA)):
    if not f.endswith(".bundle"):
        continue
    p = original(f)
    raw = open(p, "rb").read()
    if b"RunNaninovelLabelEffect" not in raw and b"activeBuildings" not in raw and b"actionName" not in raw and b"endingHour" not in raw:
        # typetree-строки могут быть сжаты — на всякий случай читаем бандлы до 40 МБ
        if len(raw) > 40_000_000:
            continue
    try:
        env = UnityPy.load(p)
    except Exception:
        continue
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            rd = o.get_raw_data()
        except Exception:
            continue
        if b"activeBuildings" not in rd and b"Effect" not in rd and b"endingHour" not in rd and len(rd) > 200000:
            continue
        try:
            t = o.read_typetree()
        except Exception:
            continue
        if "activeBuildings" in t:
            days.append(t)
        elif "actionName" in t and "effects" in t:
            refs = {r["rid"]: r for r in (t.get("references") or {}).get("RefIds", [])}
            eff = []
            for e in t["effects"]:
                r = refs.get(e.get("rid"))
                if r:
                    d = {k: v for k, v in (r.get("data") or {}).items() if not isinstance(v, dict)}
                    eff.append(r["type"]["class"].replace("Effect", "") + (":" + json.dumps(d, ensure_ascii=False) if d else ""))
            cond = []
            for e in t.get("conditions", []):
                r = refs.get(e.get("rid")) if isinstance(e, dict) else None
                if r:
                    cond.append(r["type"]["class"] + ":" + json.dumps(r.get("data"), ensure_ascii=False)[:200])
            acts[o.path_id] = f"{t['m_Name']} «{t['actionName']}» E{t.get('energyCost')} T{t.get('timeCost')} ${t.get('moneyCost')} H{t.get('hungerCost')}" \
                              + (" ЕСЛИ " + "; ".join(cond) if cond else "") + (" ⇒ " + "; ".join(eff) if eff else "")

def hh(x): return f"{x['hour']:02d}:{x['minute']:02d}"
def rng(r): return f"{hh(r['startHour'])}-{hh(r['endHour'])}"
def act(pp): return acts.get(pp.get("m_PathID"), f"?{pp.get('m_PathID')}") if pp.get("m_PathID") else None

out = []
for t in sorted(days, key=lambda t: t["m_Name"]):
    refs = {r["rid"]: r for r in t["references"]["RefIds"]}
    out.append(f"\n================ {t['m_Name']} (до {hh(t['endingHour'])}; старт: {t.get('firstDestination')}) ================")
    for k in ("outOfEnergyScript", "outOfTimeScript", "buildingClosedScript"):
        if t[k].get("Label"): out.append(f"  {k}: {t[k]['Label']}")
    for a in t.get("universalActions", []):
        out.append(f"  общее действие: {act(a)}")
    for e in t.get("globalEvents", []):
        out.append(f"  глобальное событие: {json.dumps(e, ensure_ascii=False)[:300]}")
    for b in t["activeBuildings"]:
        out.append(f"  [{b['name']}] открыто {', '.join(rng(r) for r in b['openingHours'])}")
        for d in b["destinations"]:
            dn = (refs.get(d["destination"]["rid"], {}).get("data") or {}).get("destName")
            out.append(f"    • {dn}" + (f" (часы {', '.join(rng(r) for r in d['openingHours'])})" if d.get("openingHours") else "")
                       + (f" одежда: {d['allowedOutfits']}" if d.get("allowedOutfits") else ""))
            for e in d["events"]:
                out.append(f"        событие при входе {rng(e['timeRange'])}: {e['naninovelLabel']}")
            for c in d["charactersAt"]:
                out.append(f"        {c['name']}: {act(c['interactAction'])}" + ("".join(f"\n            + {act(a)}" for a in c.get('otherAvailableActions', []))))
            for a in d["scene"]["availableActions"]:
                out.append(f"        действие: {act(a)}")
open(os.path.join(ROOT, "work", "flow_days.txt"), "w", encoding="utf-8").write("\n".join(out))
print("дней:", len(days), "действий:", len(acts), "строк:", len(out))
