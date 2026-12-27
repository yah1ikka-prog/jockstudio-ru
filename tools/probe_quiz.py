"""Разведка: TextAsset Day1Quiz / SkipQuiz — где лежат и как устроены. Сохраняет в work\\quiz."""
import json, os
import UnityPy
from catalog import ROOT, AA

out = os.path.join(ROOT, "work", "quiz"); os.makedirs(out, exist_ok=True)
seen = set()
for line in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8"):
    rec = json.loads(line)
    blob = json.dumps(rec, ensure_ascii=False)
    if "Quiz" not in blob:
        continue
    bundle = rec.get("bundle") or rec.get("file")
    if bundle in seen:
        continue
    seen.add(bundle)
    env = UnityPy.load(os.path.join(AA, bundle))
    for o in env.objects:
        if o.type.name == "TextAsset" and "Quiz" in (o.peek_name() or ""):
            d = o.read(); s = d.m_Script
            open(os.path.join(out, d.m_Name + ".txt"), "w", encoding="utf-8").write(s)
            print("==", bundle, o.path_id, d.m_Name, len(s))
            print(s[:1800])
            try:
                j = json.loads(s)
                print("JSON top:", type(j).__name__, list(j.keys())[:20] if isinstance(j, dict) else len(j))
            except Exception as e:
                print("not json:", e)
