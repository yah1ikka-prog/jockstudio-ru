"""Проверка собранного data.unity3d: все объекты на месте, нетронутые совпадают побайтно, правки видны."""
import hashlib, os, sys
import UnityPy
from build import DATA_BUILD, DATA_ORIG

a = UnityPy.load(DATA_ORIG); b = UnityPy.load(DATA_BUILD)
oa = {(o.assets_file.name, o.path_id): o for o in a.objects}
ob = {(o.assets_file.name, o.path_id): o for o in b.objects}
print("объектов:", len(oa), len(ob), "| файлов:", len(a.file.files), len(b.file.files))
diff = []
for k, o in oa.items():
    if k not in ob:
        diff.append((k, "ПРОПАЛ")); continue
    if bytes(o.get_raw_data()) != bytes(ob[k].get_raw_data()):
        diff.append((k, o.type.name + " " + (o.peek_name() or "")))
print("изменённых объектов:", len(diff))
for k, d in diff:
    print("  ", k, d)
for name in a.file.files:
    fa, fb = a.file.files[name], b.file.files[name]
    if not hasattr(fa, "objects"):
        ra = bytes(fa.view if hasattr(fa, "view") else fa.bytes); rb = bytes(fb.view if hasattr(fb, "view") else fb.bytes)
        print("  ресурс", name, len(ra), "совпадает" if hashlib.md5(ra).digest() == hashlib.md5(rb).digest() else "ОТЛИЧАЕТСЯ")
for o in b.objects:
    if o.type.name == "TextAsset" and o.peek_name() in ("CharacterNames", "DefaultUI"):
        print("---", o.peek_name()); print(o.read().m_Script[:260])
