"""Сводка work/ui.json без заведомо служебных полей."""
import json, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = json.load(open(os.path.join(ROOT, "work", "ui.json"), encoding="utf-8"))
TECH = re.compile(r"Trigger|TypeName|type\.(class|asm|ns)|\.id$|(^|\.)ID$|Path$|[Aa]nimation|[Ss]fx|SFX|bgm|BGM|Face$|Eyes$|scriptName|"
                  r"labelName|ScriptName|Label$|backgroundID|CrowdID|appearanceString|pageName|SlotNames|outfit$|SceneNames|"
                  r"variableName|Template$|Offset$|m_Calls|skin|Skin|bone|Bone|slot|Slot|shader|Shader|^m_Text$|guid|GUID|"
                  r"placeholder\b|spriteName|atlas|Key$|key$|eventName|EventName|stateName|parameter|Parameter")
by = defaultdict(list)
for r in rows:
    if not TECH.search(r["field"]):
        by[r["field"]].append(r["text"])
n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
for f, v in sorted(by.items(), key=lambda x: -len(x[1])):
    uniq = list(dict.fromkeys(v))
    print(f"{len(v):>5} uniq={len(uniq):<4} chars={sum(len(x) for x in uniq):<6} {f} | " + " ¦ ".join(x[:45].replace("\n", "\\n") for x in uniq[:n]))
