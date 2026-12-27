"""Разведка data.unity3d: шрифты, управляемые тексты Naninovel, конфигурация персонажей."""
import os, re, sys
import UnityPy

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
env = UnityPy.load(os.path.join(GAME, "data.unity3d"))
f = env.file
print("bundle:", type(f).__name__, "files:", [(k, type(v).__name__) for k, v in f.files.items()][:12])
try:
    print("flags:", f.dataflags, "version:", f.version, f.version_engine)
except Exception as e:
    print("flags err", e)
for o in env.objects:
    if o.type.name == "Font":
        t = o.read_typetree()
        print("FONT", t["m_Name"], len(t["m_FontData"]), o.assets_file.name, o.path_id)
    elif o.type.name == "TextAsset":
        d = o.read()
        if d.m_Name in ("CharacterNames", "DefaultUI"):
            print("=== TEXT", d.m_Name, o.assets_file.name, o.path_id)
            print(d.m_Script)
    elif o.type.name == "MonoBehaviour":
        nm = o.peek_name()
        if nm in ("CharactersConfiguration", "LocalizationConfiguration", "UIConfiguration", "TextPrintersConfiguration"):
            raw = bytes(o.get_raw_data())
            strs = [s.decode("utf-8", "replace") for s in re.findall(rb"[\x20-\x7e]{3,}", raw)]
            print("=== MONO", nm, len(raw)); print("   ", strs[:120])
try:
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    g = TypeTreeGenerator("6000.0.34f1")
    g.load_local_game(os.path.dirname(GAME))
    env.typetree_generator = g
    for o in env.objects:
        if o.type.name == "MonoBehaviour" and o.peek_name() == "CharactersConfiguration":
            t = o.read_typetree()
            print("TYPETREE OK", list(t.keys()))
except Exception as e:
    print("typetree generator:", repr(e)[:300])
