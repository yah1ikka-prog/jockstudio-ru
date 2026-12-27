"""Установщик русификатора для игроков.

Находит игру в Steam, сверяет её файлы с версией, для которой сделан перевод, сохраняет оригиналы
в папку игры RU_backup, собирает русские файлы из копии игры на этом компьютере и ставит их.
С ключом --remove возвращает оригиналы.

Запускается из «Установить русификатор.bat» / «Удалить русификатор.bat» переносным Python из архива,
но работает и с обычным:  python tools\\install.py [--remove] [--game "папка игры"] [--yes]
  --yes   не ждать нажатия Enter в конце (для запуска из других программ)

Что считается чьим файлом:
  «оригинал» — совпадает по SHA-256 с work/release.json;
  «наш»      — совпадает с тем, что этот установщик поставил в прошлый раз (RU_backup/installed.json);
  всё прочее — чужое (обновление игры, другой мод): такие файлы установщик не трогает и ничего не ставит.
"""
import hashlib, json, os, re, shutil, subprocess, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)   # переносной Python сам папку скрипта в путь не добавляет

APP_ID = "2452630"
GAME_FOLDER = "Jock Studio Demo"
GAME_EXE = "JockStudio.exe"
DATA_FOLDER = "JockStudio_Data"
BACKUP_FOLDER = "RU_backup"
ISSUES = "https://github.com/yah1ikka-prog/jockstudio-ru/issues"
LOG = []


def say(*a, end="\n"):
    text = " ".join(str(x) for x in a)
    print(text, end=end, flush=True)
    if text.strip():
        LOG.append(text.strip("\r\n"))


def note(*a):
    """Только в журнал."""
    LOG.append(" ".join(str(x) for x in a))


def save_log():
    for folder in (os.path.dirname(ROOT), ROOT):
        try:
            with open(os.path.join(folder, "install.log"), "a", encoding="utf-8") as f:
                f.write(time.strftime("\n===== %Y-%m-%d %H:%M:%S =====\n") + "\n".join(LOG) + "\n")
            return
        except OSError:
            continue


def progress(text, done, total):
    if sys.stdout.isatty():   # в файл или другую программу проценты не пишем
        print(f"\r      {text} {100 * done // max(total, 1):3d}%", end="", flush=True)


def progress_end():
    if sys.stdout.isatty():
        print()


def sha256(path, tick=None):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(4 << 20)
            if not block:
                break
            h.update(block)
            if tick:
                tick(len(block))
    return h.hexdigest()


# ---------- поиск игры ----------

def steam_libraries():
    roots = []
    try:
        import winreg
        for hive, key, val in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                               (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
                               (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath")):
            try:
                with winreg.OpenKey(hive, key) as k:
                    roots.append(winreg.QueryValueEx(k, val)[0])
            except OSError:
                pass
    except ImportError:
        pass
    for env in ("ProgramFiles(x86)", "ProgramFiles"):
        if os.environ.get(env):
            roots.append(os.path.join(os.environ[env], "Steam"))
    libs = []
    for root in roots:
        libs.append(root)
        vdf = os.path.join(root, "steamapps", "libraryfolders.vdf")
        if os.path.exists(vdf):
            text = open(vdf, encoding="utf-8", errors="replace").read()
            libs += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', text)]
    for drive in "CDEFGHIJKLMNOPQRSTUVWXYZ":   # запасной вариант: обычные имена библиотек на всех дисках
        for p in ("SteamLibrary", "Steam", r"Games\Steam", r"Games\SteamLibrary", r"Program Files (x86)\Steam"):
            libs.append(f"{drive}:\\{p}")
    seen = set(); out = []
    for p in libs:
        k = os.path.normcase(os.path.normpath(p))
        if k not in seen:
            seen.add(k); out.append(os.path.normpath(p))
    return out


def find_game():
    for lib in steam_libraries():
        folder = GAME_FOLDER
        acf = os.path.join(lib, "steamapps", f"appmanifest_{APP_ID}.acf")
        try:
            if os.path.exists(acf):
                m = re.search(r'"installdir"\s+"([^"]+)"', open(acf, encoding="utf-8", errors="replace").read())
                if m:
                    folder = m.group(1)
            p = os.path.join(lib, "steamapps", "common", folder)
            if os.path.isdir(os.path.join(p, DATA_FOLDER)):
                return p
        except OSError:
            continue
    return None


def game_from_text(text):
    """Папка игры из того, что ввёл или перетащил человек: сама папка, JockStudio_Data или JockStudio.exe."""
    p = text.strip().strip('"').strip("'").strip()
    if not p:
        return None
    p = os.path.normpath(p)
    if os.path.isfile(p):
        p = os.path.dirname(p)
    for c in (p, os.path.dirname(p), os.path.join(p, GAME_FOLDER)):
        if os.path.isdir(os.path.join(c, DATA_FOLDER)):
            return c
    return None


def ask_game(interactive):
    if not interactive:
        return None
    say("Игра в Steam не нашлась.")
    say("Откройте в Steam: правый клик по Jock Studio Demo -> Управление -> Просмотреть локальные файлы.")
    say("Перетащите открывшуюся папку в это окно и нажмите Enter (пустая строка — выход).")
    while True:
        try:
            text = input("> ")
        except EOFError:
            return None
        if not text.strip():
            return None
        game = game_from_text(text)
        if game:
            return game
        say(f"В этой папке нет {DATA_FOLDER}. Нужна папка, где лежит {GAME_EXE}.")


def game_running():
    try:
        out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {GAME_EXE}", "/FO", "CSV", "/NH"],
                             capture_output=True, timeout=30, creationflags=0x08000000).stdout
        return GAME_EXE.lower().encode() in out.lower()
    except Exception:
        return False


# ---------- файлы ----------

def game_path(data_dir, name):
    if name == "catalog.bin":
        return os.path.join(data_dir, "StreamingAssets", "aa", "catalog.bin")
    if name == "data.unity3d":
        return os.path.join(data_dir, "data.unity3d")
    return os.path.join(data_dir, "StreamingAssets", "aa", "StandaloneWindows64", name)


def load_json(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def copy_checked(src, dst, size):
    tmp = dst + ".tmp"
    shutil.copy2(src, tmp)
    if os.path.getsize(tmp) != size:
        os.remove(tmp)
        raise OSError(f"файл скопировался не полностью: {os.path.basename(dst)}")
    os.replace(tmp, dst)


def inspect(data_dir, backup, files, installed):
    """Для каждого файла: состояние в игре ('orig' | 'ours' | 'other' | 'missing') и годна ли резервная копия."""
    todo = []
    for name, info in files.items():
        g = game_path(data_dir, name); b = os.path.join(backup, name)
        todo.append((name, info, g, b))
    total = sum(os.path.getsize(p) for _, _, g, b in todo for p in (g, b) if os.path.exists(p))
    seen = [0]

    def tick(n):
        seen[0] += n
        progress("проверено", seen[0], total)

    state = {}; backup_ok = {}
    for name, info, g, b in todo:
        if not os.path.exists(g):
            state[name] = "missing"
        else:
            h = sha256(g, tick)
            mine = installed.get(name, {})
            state[name] = "orig" if h == info["sha256"] else "ours" if h == mine.get("sha256") else "other"
        backup_ok[name] = os.path.exists(b) and os.path.getsize(b) == info["size"] and sha256(b, tick) == info["sha256"]
    progress_end()
    return state, backup_ok


def rollback(data_dir, backup, files):
    n = 0
    for name in files:
        b = os.path.join(backup, name)
        if os.path.exists(b):
            try:
                shutil.copy2(b, game_path(data_dir, name)); n += 1
            except OSError as e:
                note("откат не удался:", name, repr(e))
    return n


# ---------- установка ----------

def install(game, rel):
    data_dir = os.path.join(game, DATA_FOLDER)
    backup = os.path.join(game, BACKUP_FOLDER)
    files = rel["files"]
    installed = load_json(os.path.join(backup, "installed.json"), {}).get("files", {})

    say("\n[1/4] Проверяю файлы игры...")
    state, backup_ok = inspect(data_dir, backup, files, installed)
    bad = [n for n in files if state[n] in ("other", "missing") or (state[n] == "ours" and not backup_ok[n])]
    for n in files:
        note(f"  {state[n]:<7} копия {'есть' if backup_ok[n] else 'нет '}  {n}")
    if bad:
        say(f"\nФайлы игры отличаются от версии, для которой сделан перевод ({rel['game']}, сборка Steam {rel['steam_build']}).")
        say(f"Не совпало файлов: {len(bad)} из {len(files)}. Ничего не изменено.")
        say("\nЧто можно сделать:")
        say(" 1. Если на игре стоял другой перевод или мод, либо установка раньше оборвалась:")
        say("    Steam -> правый клик по игре -> Свойства -> Установленные файлы ->")
        say("    «Проверить целостность файлов игры», потом запустите установку ещё раз.")
        say(" 2. Если игра обновилась — русификатору нужно обновление. Напишите об этом:")
        say("    " + ISSUES)
        return 2

    to_backup = [n for n in files if not backup_ok[n]]
    patch = [n for n in files if files[n]["role"] in ("bundle", "data")]
    need = sum(files[n]["size"] for n in to_backup) + int(sum(files[n]["size"] for n in patch) * 1.15) + (200 << 20)
    try:
        os.makedirs(backup, exist_ok=True)
        free = shutil.disk_usage(backup).free
    except OSError as e:
        say(f"\nНе получается создать папку {backup}: {e}")
        say("Проверьте, что у вас есть права на запись в папку игры.")
        return 1
    if free < need:
        say(f"\nНа диске с игрой мало места: нужно около {need / 2**30:.1f} ГБ, свободно {free / 2**30:.1f} ГБ. Ничего не изменено.")
        return 1

    say(f"[2/4] Сохраняю оригиналы в папку игры {BACKUP_FOLDER}...")
    total = sum(files[n]["size"] for n in to_backup); done = 0
    for n in to_backup:
        copy_checked(game_path(data_dir, n), os.path.join(backup, n), files[n]["size"])
        done += files[n]["size"]; progress("сохранено", done, total)
    if to_backup:
        progress_end()

    say("[3/4] Собираю русские файлы. Это самый долгий шаг: от полминуты до нескольких минут...")
    build_dir = os.path.join(backup, "_build")
    shutil.rmtree(build_dir, ignore_errors=True)
    os.environ["JOCKSTUDIO_DATA"] = data_dir
    os.environ["JOCKSTUDIO_BACKUP"] = backup
    os.environ["JOCKSTUDIO_BUILD"] = build_dir
    import build, catalog
    bundles = sorted(n for n in files if files[n]["role"] == "bundle")
    t0 = time.time()
    res = build.run(install=False, only=set(bundles), print=note, progress=lambda a, b: progress("собрано", a, b))
    progress_end()
    note(f"сборка заняла {time.time() - t0:.0f} с")
    if res["warnings"] or sorted(res["built"]) != bundles:
        say("\nСборка прошла не так, как ожидалось. Ничего не установлено.")
        say("Пришлите, пожалуйста, файл install.log из папки русификатора: " + ISSUES)
        note("собрано:", len(res["built"]), "ожидалось:", len(bundles), "предупреждений:", len(res["warnings"]))
        shutil.rmtree(build_dir, ignore_errors=True)
        return 1

    say("[4/4] Устанавливаю...")
    built = {n: os.path.join(catalog.BUILD, n) for n in bundles}
    built["data.unity3d"] = build.DATA_BUILD
    new = {}; differ = 0
    for n, p in built.items():
        new[n] = {"size": os.path.getsize(p), "sha256": sha256(p)}
        differ += new[n]["sha256"] != files[n].get("built_sha256")
    note(f"файлов, отличающихся от эталонной сборки: {differ} из {len(built)}")
    record = {"version": rel["version"], "files": new}
    json.dump(record, open(os.path.join(backup, "installed.json"), "w", encoding="utf-8"), indent=1)
    try:
        catalog.install(bundles)
        shutil.copy2(build.DATA_BUILD, build.GAME_DATA)
        for n, p in built.items():
            if os.path.getsize(game_path(data_dir, n)) != new[n]["size"]:
                raise OSError(f"файл установился не полностью: {n}")
    except Exception:
        note(traceback.format_exc())
        n = rollback(data_dir, backup, files)
        say(f"\nУстановка оборвалась, оригиналы возвращены ({n} файлов). Игра осталась на английском.")
        say("Закройте игру, если она запущена, и попробуйте ещё раз.")
        shutil.rmtree(build_dir, ignore_errors=True)
        return 1
    cat = game_path(data_dir, "catalog.bin")
    new["catalog.bin"] = {"size": os.path.getsize(cat), "sha256": sha256(cat)}
    json.dump(record, open(os.path.join(backup, "installed.json"), "w", encoding="utf-8"), indent=1)
    shutil.rmtree(build_dir, ignore_errors=True)

    say("\nГотово! Запускайте игру — она уже на русском, в настройках ничего выбирать не нужно.")
    say(f"Оригиналы лежат в папке игры {BACKUP_FOLDER}. Чтобы убрать перевод — «Удалить русификатор.bat».")
    return 0


# ---------- удаление ----------

def remove(game, rel):
    data_dir = os.path.join(game, DATA_FOLDER)
    backup = os.path.join(game, BACKUP_FOLDER)
    if not os.path.isdir(backup):
        say(f"\nВ этой копии игры русификатор не установлен: папки {BACKUP_FOLDER} нет.")
        say("Если игра всё равно на русском: Steam -> правый клик по игре -> Свойства -> Установленные файлы ->")
        say("«Проверить целостность файлов игры».")
        return 0
    installed = load_json(os.path.join(backup, "installed.json"), {}).get("files", {})
    names = sorted(set(rel["files"]) | set(installed))
    say("\nВозвращаю оригинальные файлы...")
    back = same = foreign = 0
    for i, name in enumerate(names, 1):
        b = os.path.join(backup, name); g = game_path(data_dir, name)
        progress("проверено", i, len(names))
        if not os.path.exists(b) or not os.path.exists(g):
            continue
        hb = sha256(b); hg = sha256(g)
        if hg == hb:
            same += 1; continue
        ours = hg == installed.get(name, {}).get("sha256")
        if not ours and name == "catalog.bin" and installed and os.path.getsize(g) == os.path.getsize(b):
            ours = True   # установка оборвалась между записью каталога и отметкой о ней
        if ours:
            copy_checked(b, g, os.path.getsize(b)); back += 1
        else:
            foreign += 1; note("  не тронут (изменён не русификатором):", name)
    progress_end()
    shutil.rmtree(backup, ignore_errors=True)
    say(f"\nГотово: возвращено файлов — {back}. Папка {BACKUP_FOLDER} удалена, игра снова на английском.")
    if foreign:
        say(f"Не тронуто файлов: {foreign} — их изменил не русификатор (похоже, игра обновилась).")
        say("Если игра ведёт себя странно: Steam -> Свойства игры -> Установленные файлы -> «Проверить целостность файлов игры».")
    return 0


def main():
    args = sys.argv[1:]
    interactive = "--yes" not in args
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty():
            stream.reconfigure(encoding="utf-8", errors="replace")
    code = 1
    try:
        rel = json.load(open(os.path.join(ROOT, "work", "release.json"), encoding="utf-8"))
        say(f"Русификатор Jock Studio Demo, версия {rel['version']}")
        say(f"Для игры: {rel['game']} (Steam, сборка {rel['steam_build']})")
        game = game_from_text(args[args.index("--game") + 1]) if "--game" in args else find_game()
        if not game:
            game = ask_game(interactive)
        if not game:
            say("\nПапка игры не указана. Ничего не изменено.")
        else:
            say("Игра:", game)
            if game_running():
                say("\nИгра сейчас запущена. Закройте её полностью и запустите этот файл ещё раз. Ничего не изменено.")
            else:
                code = remove(game, rel) if "--remove" in args else install(game, rel)
    except KeyboardInterrupt:
        say("\nПрервано.")
    except PermissionError as e:
        note(traceback.format_exc())
        say(f"\nНет доступа к файлу: {e.filename or e}")
        say("Закройте игру и проверьте, что папку игры не держит антивирус или другая программа, затем запустите ещё раз.")
    except Exception:
        note(traceback.format_exc())
        say("\nЧто-то пошло не так. Подробности — в файле install.log в папке русификатора.")
        say("Пришлите его, пожалуйста: " + ISSUES)
    save_log()
    if interactive:
        try:
            input("\nНажмите Enter, чтобы закрыть окно.")
        except EOFError:
            pass
    sys.exit(code)


if __name__ == "__main__":
    main()
