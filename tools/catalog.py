"""Общие функции установки: резервные копии, реестр изменённых бандлов, отключение CRC в каталоге.

Запись бандла в catalog.bin: [u32 смещение хеша][u32 смещение имени][u32 CRC][u32 размер].
Хеш — 16 байт, совпадающих с именем файла бандла. CRC = 0 означает «не проверять».
"""
import json, os, shutil, struct

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
AA = os.path.join(GAME, "StreamingAssets", "aa", "StandaloneWindows64")
CATALOG = os.path.join(GAME, "StreamingAssets", "aa", "catalog.bin")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Установщик задаёт JOCKSTUDIO_BACKUP (резервные копии рядом с игрой) и JOCKSTUDIO_BUILD (временная сборка);
# без них всё лежит в папке проекта, как при разработке.
ORIG = os.environ.get("JOCKSTUDIO_BACKUP") or os.path.join(ROOT, "work", "orig")
BUILD_ROOT = os.environ.get("JOCKSTUDIO_BUILD") or os.path.join(ROOT, "build")
BUILD = os.path.join(BUILD_ROOT, "StreamingAssets", "aa", "StandaloneWindows64")
CATALOG_ORIG = os.path.join(ORIG, "catalog.bin")
REGISTRY = os.path.join(ORIG, "patched.json") if os.environ.get("JOCKSTUDIO_BACKUP") else os.path.join(ROOT, "work", "patched.json")


def original(bundle):
    """Путь к нетронутому оригиналу бандла (копируется из игры при первом обращении)."""
    os.makedirs(ORIG, exist_ok=True)
    dst = os.path.join(ORIG, bundle)
    if not os.path.exists(dst):
        shutil.copy2(os.path.join(AA, bundle), dst)
    return dst


def registry():
    return json.load(open(REGISTRY, encoding="utf-8")) if os.path.exists(REGISTRY) else {}


def crc_offsets(cat, bundle, orig_size):
    h = bytes.fromhex(bundle.split(".")[0])
    out = []
    i = cat.find(h)
    while i >= 0:
        ptr = struct.pack("<I", i)
        j = cat.find(ptr)
        while j >= 0:
            if j + 16 <= len(cat) and struct.unpack_from("<I", cat, j + 12)[0] == orig_size:
                out.append(j + 8)
            j = cat.find(ptr, j + 1)
        i = cat.find(h, i + 1)
    return sorted(set(out))


def install(bundles):
    """Кладёт собранные бандлы из build/ в игру и отключает для них проверку CRC.
    bundles — имена файлов. Каталог всегда правится от чистого оригинала по общему реестру."""
    os.makedirs(ORIG, exist_ok=True)
    if not os.path.exists(CATALOG_ORIG):
        shutil.copy2(CATALOG, CATALOG_ORIG)
    reg = registry()
    # бандлы, которые в этой сборке больше не меняются, возвращаем к оригиналу
    for b in sorted(set(reg) - set(bundles)):
        src = os.path.join(ORIG, b)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(AA, b))
        del reg[b]
        print("  возвращён оригинал:", b)
    for b in bundles:
        reg[b] = os.path.getsize(original(b))
    cat = bytearray(open(CATALOG_ORIG, "rb").read())
    for b, size in reg.items():
        offs = crc_offsets(bytes(cat), b, size)
        if len(offs) != 1:
            raise SystemExit(f"catalog: для {b} найдено {len(offs)} записей CRC, ожидалась одна — ничего не установлено")
        struct.pack_into("<I", cat, offs[0], 0)
    for b in bundles:
        shutil.copy2(os.path.join(BUILD, b), os.path.join(AA, b))
    with open(CATALOG, "wb") as f:
        f.write(cat)
    json.dump(reg, open(REGISTRY, "w", encoding="utf-8"), indent=1)
    return len(reg)


def restore():
    """Возвращает в игру все оригиналы из work/orig."""
    n = 0
    for b in registry():
        src = os.path.join(ORIG, b)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(AA, b)); n += 1
    if os.path.exists(CATALOG_ORIG):
        shutil.copy2(CATALOG_ORIG, CATALOG)
    if os.path.exists(REGISTRY):
        os.remove(REGISTRY)
    return n
