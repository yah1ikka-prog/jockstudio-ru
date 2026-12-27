"""Собирает архив для игроков — JockStudio_RU_v<версия>.zip: установщик, перевод и переносной Python.

Запускается у автора, когда перевод собран и проверен в игре:
  make_release.py   накладки картинок -> чистая сборка -> work/release.json -> .release/<архив>.zip

Нужно: work/orig с оригиналами игры, work/tutorials/out, fonts/out и .tools/python-embed.zip —
официальный python-3.13.x-embed-amd64.zip с python.org той же версии 3.x, что и .venv.
Файлов игры в архиве нет: только перевод, готовые шрифты, накладки для картинок обучения и списки,
по которым установщик находит нужные места в копии игры у игрока.
"""
import hashlib, json, os, shutil, subprocess, sys, zipfile
from importlib import metadata

import build, catalog, tut_overlay
from catalog import ROOT

VERSION = "1.0"
GAME = "Jock Studio Demo 2.1"
STEAM_BUILD = "18395653"
NAME = f"JockStudio_RU_v{VERSION}"
OUT = os.path.join(ROOT, ".release")
STAGE = os.path.join(OUT, NAME)
EMBED = os.path.join(ROOT, ".tools", "python-embed.zip")
PACKAGES = ["UnityPy", "pillow"]
TOOLS = ["install.py", "build.py", "catalog.py", "quiz.py", "ui_prepare.py"]
FONT_LICENSES = ["Montserrat-OFL.txt", "RobotoSlab-LICENSE.txt", "SofiaSans-OFL.txt"]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(4 << 20), b""):
            h.update(block)
    return h.hexdigest()


def manifest(built):
    files = {}

    def entry(name, role, result=None):
        p = os.path.join(catalog.ORIG, name)
        files[name] = {"role": role, "size": os.path.getsize(p), "sha256": sha(p)}
        if result:
            files[name]["built_sha256"] = sha(result)

    entry("catalog.bin", "catalog")
    entry("data.unity3d", "data", build.DATA_BUILD)
    for b in sorted(built):
        entry(b, "bundle", os.path.join(catalog.BUILD, b))
    if build.FONT_ASSET_SAMPLE not in files:
        entry(build.FONT_ASSET_SAMPLE, "read")   # только читается: из него берётся описание структуры шрифта TMP
    return {"version": VERSION, "game": GAME, "steam_build": STEAM_BUILD, "files": files}


def closure(roots):
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    seen = {}; todo = list(roots)
    while todo:
        name = todo.pop()
        if canonicalize_name(name) in seen:
            continue
        dist = metadata.distribution(name)
        seen[canonicalize_name(name)] = dist
        for r in dist.requires or []:
            req = Requirement(r)
            if req.marker is None or req.marker.evaluate({"extra": ""}):
                todo.append(req.name)
    return seen


def copy(src, *dst):
    dst = os.path.join(STAGE, *dst)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def text_file(src, *dst, bom=False):
    """Текстовый файл для Windows: переводы строк CRLF, UTF-8 (для .bat — без BOM)."""
    text = open(src, encoding="utf-8-sig").read().replace("\r\n", "\n").replace("\n", "\r\n")
    dst = os.path.join(STAGE, *dst)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "wb") as f:
        f.write((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))


def stage(rel):
    shutil.rmtree(STAGE, ignore_errors=True)
    os.makedirs(STAGE)
    inst = os.path.join(ROOT, "installer")
    for n in os.listdir(inst):
        text_file(os.path.join(inst, n), n, bom=n.lower().endswith(".txt"))

    # переносной Python и нужные библиотеки
    py = os.path.join(STAGE, "python")
    with zipfile.ZipFile(EMBED) as z:
        z.extractall(py)
    tag = f"python{sys.version_info.major}{sys.version_info.minor}"
    if not os.path.exists(os.path.join(py, tag + ".zip")):
        raise SystemExit(f"{EMBED}: внутри не {tag} — версия не совпадает с .venv")
    with open(os.path.join(py, tag + "._pth"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(f"{tag}.zip\n.\nLib\\site-packages\n")
    dists = closure(PACKAGES)
    for key, dist in sorted(dists.items()):
        for f in dist.files or []:
            if ".." in f.parts or "__pycache__" in f.parts or f.suffix == ".pyc":
                continue
            src = dist.locate_file(f)
            if os.path.isfile(src):
                copy(src, "python", "Lib", "site-packages", *f.parts)
    print("  библиотеки:", ", ".join(f"{k} {d.version}" for k, d in sorted(dists.items())))

    # установщик и перевод
    for n in TOOLS:
        copy(os.path.join(ROOT, "tools", n), "app", "tools", n)
    tl = os.path.join(ROOT, "translation")
    for n in sorted(os.listdir(tl)):
        if n.endswith(".txt"):
            copy(os.path.join(tl, n), "app", "translation", n)
    for n in build.FONT_PLAN:
        copy(os.path.join(ROOT, "fonts", "out", n + ".ttf"), "app", "fonts", "out", n + ".ttf")
    for n in FONT_LICENSES:
        copy(os.path.join(ROOT, "fonts", "src", n), "app", "fonts", "licenses", n)
    for n in sorted(os.listdir(tut_overlay.DST)):
        copy(os.path.join(tut_overlay.DST, n), "app", "tutorials_overlay", n)
    for parts in (("scripts.json",), ("index.jsonl",), ("ui.json",), ("src", "ui.json"), ("tutorials", "index.json")):
        copy(os.path.join(ROOT, "work", *parts), "app", "work", *parts)
    with open(os.path.join(STAGE, "app", "work", "release.json"), "w", encoding="utf-8") as f:
        json.dump(rel, f, indent=1)

    # библиотеки должны загружаться переносным Python без всего остального
    check = "import UnityPy, PIL, etcpak, texture2ddecoder, lz4; print('  переносной Python: UnityPy', UnityPy.__version__)"
    subprocess.run([os.path.join(py, "python.exe"), "-c", check], check=True)


def pack():
    dst = os.path.join(OUT, NAME + ".zip")
    if os.path.exists(dst):
        os.remove(dst)
    n = 0
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for folder, dirs, files in os.walk(STAGE):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(files):
                p = os.path.join(folder, name)
                z.write(p, NAME + "/" + os.path.relpath(p, STAGE).replace("\\", "/")); n += 1
    print(f"  {dst}: файлов {n}, {os.path.getsize(dst) / 1e6:.1f} МБ")
    print("  sha256", sha(dst))


def main():
    if os.environ.get("JOCKSTUDIO_BACKUP") or os.environ.get("JOCKSTUDIO_BUILD"):
        raise SystemExit("запускать без JOCKSTUDIO_BACKUP / JOCKSTUDIO_BUILD: нужны оригиналы из work/orig")
    print("накладки картинок обучения")
    if not tut_overlay.main():
        raise SystemExit("накладки не собрались")
    print("чистая сборка")
    res = build.run(install=False, print=lambda *a: None)
    if res["warnings"]:
        raise SystemExit("сборка с предупреждениями:\n" + "\n".join(res["warnings"]))
    rel = manifest(res["built"])
    with open(os.path.join(ROOT, "work", "release.json"), "w", encoding="utf-8") as f:
        json.dump(rel, f, indent=1)
    size = sum(x["size"] for x in rel["files"].values())
    print(f"  файлов игры в списке: {len(rel['files'])}, оригиналы {size / 1e6:.0f} МБ")
    print("архив")
    stage(rel)
    pack()


if __name__ == "__main__":
    main()
