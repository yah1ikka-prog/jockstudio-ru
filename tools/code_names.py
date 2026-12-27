"""code_names.py <regex> — типы, методы и поля кода игры, чьи имена подходят под выражение."""
import os, re, sys
import dnfile
import catalog

pe = dnfile.dnPE(os.path.join(catalog.GAME, "Managed", "JockStudio.Scripts.dll"))
md = pe.net.mdtables
pat = re.compile(sys.argv[1], re.I)
types = list(md.TypeDef.rows)
for ti, t in enumerate(types):
    tn = str(t.TypeName)
    ms = [str(m.row.Name) for m in t.MethodList]
    fs = [str(f.row.Name) for f in t.FieldList]
    hit_m = [m for m in ms if pat.search(m)]; hit_f = [f for f in fs if pat.search(f)]
    if pat.search(tn):
        print(f"ТИП {tn}: методы {ms[:40]} поля {fs[:40]}")
    elif hit_m or hit_f:
        print(f"{tn}: методы {hit_m} поля {hit_f}")
