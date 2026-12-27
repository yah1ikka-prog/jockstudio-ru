"""Ищет в данных игры (не в сценариях) объекты, которые ссылаются на метки сценариев и id картинок галереи:
расписание свободных дней, галерея. Печатает найденные объекты в work\\flow\\data_<n>.json."""
import json, os, re, sys
import UnityPy
from catalog import ROOT, AA, ORIG, original

NEEDLES = [x.encode() for x in sys.argv[1:]] or [b"d2-day3-spr4a", b"sx-l2-1", b"day3-intro", b"day1-jocks"]
TAG = "var" if sys.argv[1:] else "data"
out_dir = os.path.join(ROOT, "work", "flow"); os.makedirs(out_dir, exist_ok=True)
files = [original(f) for f in sorted(os.listdir(AA)) if f.endswith(".bundle")]
data = os.path.join(ORIG, "data.unity3d")
if os.path.exists(data):
    files.append(data)
n = 0
for path in files:
    try:
        raw = open(path, "rb").read()
    except OSError:
        continue
    env = None
    try:
        env = UnityPy.load(path)
    except Exception as e:
        continue
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            rd = o.get_raw_data()
        except Exception:
            continue
        hit = [x.decode() for x in NEEDLES if x in rd]
        if not hit:
            continue
        try:
            t = o.read_typetree()
        except Exception as e:
            print("  не читается:", os.path.basename(path), o.path_id, hit); continue
        if "playlist" in t and "textMap" in t:
            continue   # это сам сценарий
        n += 1
        p = os.path.join(out_dir, f"{TAG}_{n}.json")
        json.dump(t, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"data_{n}.json  {os.path.basename(path)}  id={o.path_id}  name={t.get('m_Name')!r}  hit={hit}  size={os.path.getsize(p)}  keys={list(t.keys())[4:14]}")
print("найдено:", n)
