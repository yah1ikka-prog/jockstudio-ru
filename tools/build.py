"""Единая сборка русификатора: сценарии + интерфейс + шрифты.

  build.py            собрать в build/ (игру не трогает)
  build.py --install  собрать и положить в папку игры (оригиналы сохраняются в work/orig)
  build.py --restore  вернуть в игру ВСЕ оригиналы

Каждый бандл всегда собирается из нетронутого оригинала, и к нему применяются все правки сразу:
1. сценарии Naninovel — перевод из translation/<script>.txt;
2. интерфейс — перевод из translation/ui.txt (только безопасные поля, см. ui_prepare.py);
3. шрифты — данные шрифта заменяются на открытые шрифты с кириллицей (fonts/src),
   у динамических шрифтов TMP включается мультиатлас.

Формат translation/*.txt — блоки через пустую строку:
  #<id> <говорящий или поле>
  <английская строка>
  <русская строка>        (если нет — строка остаётся английской)
"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import catalog
import quiz
from catalog import ROOT, BUILD

TL = os.path.join(ROOT, "translation")
SRC = os.path.join(ROOT, "fonts", "src")
OUT = os.path.join(ROOT, "fonts", "out")
ORIG_FONTS = os.path.join(ROOT, "work", "fonts_orig")

# имя объекта Font в игре -> (исходник, жирность)
FONT_PLAN = {
    "DIN-Black": ("SofiaSans.ttf", 900),
    "DIN Medium Regular": ("SofiaSans.ttf", 600),
    "SoccerLeague": ("RobotoSlab.ttf", 800),
    "SoccerLeague-Italic": ("RobotoSlab.ttf", 800),
    "BRONSON-Black": ("Montserrat.ttf", 900),
    "Heavitas": ("Montserrat.ttf", 900),
    # запасной шрифт TMP: им рисуется кириллица во всех статических шрифтах (Collegiate и др.)
    "LiberationSans": ("RobotoSlab.ttf", 800),
}
GAME_DATA = os.path.join(catalog.GAME, "data.unity3d")
DATA_ORIG = os.path.join(catalog.ORIG, "data.unity3d")
DATA_BUILD = os.path.join(catalog.BUILD_ROOT, "data.unity3d")
# бандл, из которого берётся описание структуры TMP_FontAsset (в data.unity3d его нет)
FONT_ASSET_SAMPLE = "f6dce504ac4b15f5a61d9d1fb59ca603.bundle"


def managed_text(orig, path):
    """Подставляет значения из файла «ключ: значение» в документ управляемого текста Naninovel."""
    tl = {}
    for line in open(path, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n"):
        if ": " in line or line.endswith(":"):
            k, _, v = line.partition(":")
            tl[k.strip()] = v.strip()
    out = []
    for line in orig.replace("\r\n", "\n").split("\n"):
        k = line.partition(":")[0].strip()
        out.append(f"{k}: {tl[k]}" if k in tl and ":" in line else line)
    return "\n".join(out)


def build_data():
    """Правит data.unity3d: имена персонажей, встроенные надписи Naninovel, шрифты. Возвращает статистику."""
    import shutil
    import UnityPy
    os.makedirs(catalog.ORIG, exist_ok=True)
    os.makedirs(catalog.BUILD_ROOT, exist_ok=True)
    if not os.path.exists(DATA_ORIG):
        shutil.copy2(GAME_DATA, DATA_ORIG)
    nodes = None
    for o in UnityPy.load(catalog.original(FONT_ASSET_SAMPLE)).objects:
        if o.type.name == "MonoBehaviour" and o.serialized_type.node and any(n.m_Name == "m_GlyphTable" for n in o.serialized_type.node.m_Children):
            nodes = o.serialized_type.node
    env = UnityPy.load(DATA_ORIG)
    stat = {"text": 0, "font": 0, "atlas": 0}
    docs = {"CharacterNames": os.path.join(TL, "names.txt"), "DefaultUI": os.path.join(TL, "defaultui.txt")}
    for o in env.objects:
        tname = o.type.name
        if tname == "TextAsset":
            d = o.read()
            if d.m_Name in docs and os.path.exists(docs[d.m_Name]):
                new = managed_text(d.m_Script, docs[d.m_Name])
                if new != d.m_Script:
                    d.m_Script = new; d.save(); stat["text"] += 1
        elif tname == "Font":
            t = o.read_typetree()
            if t["m_Name"] in FONT_PLAN and len(t["m_FontData"]) > 1000:
                data = make_font(t["m_Name"])
                t["m_FontData"] = data if isinstance(t["m_FontData"], (bytes, bytearray)) else list(data)
                o.save_typetree(t); stat["font"] += 1
        elif tname == "MonoBehaviour" and nodes is not None and o.peek_name().endswith(("SDF", "SDF Dialog Author", "SDF - Fallback")):
            raw = bytes(o.get_raw_data())
            try:
                t = o.read_typetree(nodes=nodes)
                o.save_typetree(t, nodes=nodes)
                ok = bytes(o.get_raw_data()) == raw
            except Exception:
                ok = False
            if not ok:
                o.set_raw_data(raw); print("  ! шрифт TMP в data.unity3d не разобран:", o.peek_name()); continue
            if t.get("m_AtlasPopulationMode") == 1 and t["m_SourceFontFile"]["m_PathID"] != 0 and not t["m_IsMultiAtlasTexturesEnabled"]:
                t["m_IsMultiAtlasTexturesEnabled"] = 1
                o.save_typetree(t, nodes=nodes); stat["atlas"] += 1
    with open(DATA_BUILD, "wb") as f:
        f.write(env.file.save(packer="original"))
    return stat


def load_tl(path):
    """id -> русская строка."""
    out = {}
    if not os.path.exists(path):
        return out
    for b in open(path, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n\n"):
        lines = [l for l in b.split("\n") if l != ""]
        if len(lines) < 3 or not lines[0].startswith("#"):
            continue
        ru = lines[2].replace("\\n", "\n")
        if ru.strip():
            out[lines[0][1:].split(" ")[0]] = ru
    return out


def make_font(target):
    """Статический шрифт нужной жирности, подогнанный по высоте прописных к оригиналу."""
    dst = os.path.join(OUT, target + ".ttf")
    if os.path.exists(dst):   # готовый шрифт (в установщике лежат только готовые, fontTools там нет)
        return open(dst, "rb").read()
    from fontTools.ttLib import TTFont
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.varLib import instancer

    def cap_height(font):
        gs = font.getGlyphSet(); pen = BoundsPen(gs)
        gs[font.getBestCmap()[ord("H")]].draw(pen)
        return pen.bounds[3] / font["head"].unitsPerEm

    src, weight = FONT_PLAN[target]
    orig = next(TTFont(os.path.join(ORIG_FONTS, target + e)) for e in (".ttf", ".otf") if os.path.exists(os.path.join(ORIG_FONTS, target + e)))
    f = TTFont(os.path.join(SRC, src))
    if "fvar" in f:
        f = instancer.instantiateVariableFont(f, {"wght": weight})
    from fontfix import russian_forms
    russian_forms(f)
    f["head"].unitsPerEm = max(16, round(f["head"].unitsPerEm / (cap_height(orig) / cap_height(f))))
    os.makedirs(OUT, exist_ok=True)
    f.save(dst)
    return open(dst, "rb").read()


# перерисованные картинки обучения: work/tutorials/out/<имя>.png, список бандлов — work/tutorials/index.json
TUT_OUT = os.path.join(ROOT, "work", "tutorials", "out")
_tut_index = os.path.join(ROOT, "work", "tutorials", "index.json")
# в установщике вместо готовых картинок лежат «накладки» (tools/tut_overlay.py): только изменённые точки
TUT_OVERLAY = os.path.join(ROOT, "tutorials_overlay")
TUT_BUNDLES = {x["bundle"] for x in json.load(open(_tut_index, encoding="utf-8"))} if os.path.exists(_tut_index) and (os.path.isdir(TUT_OUT) or os.path.isdir(TUT_OVERLAY)) else set()


def tutorial_image(name, tex):
    """Новая картинка обучения для текстуры tex или None: готовая из work/tutorials/out либо оригинал + накладка."""
    from PIL import Image
    png = os.path.join(TUT_OUT, name + ".png")
    if os.path.exists(png):
        return Image.open(png).convert("RGBA")
    ov = os.path.join(TUT_OVERLAY, name + ".png")
    if not os.path.exists(ov):
        return None
    over = Image.open(ov).convert("RGBA")
    base = tex.image.convert("RGBA")
    if over.size != base.size:
        return over   # размер не совпал — пусть вызывающий код сообщит об этом
    out = Image.composite(over.convert("RGB"), base.convert("RGB"), over.getchannel("A")).convert("RGBA")
    out.putalpha(base.getchannel("A"))
    return out


def _patch_unitypy():
    """UnityPy при чтении пропускает данные у пустых ссылок (тип не задан), а при записи падает на них.
    Делаем запись симметричной чтению; побайтная проверка чтение/запись в build_bundle это страхует."""
    from UnityPy.helpers import TypeTreeHelper as H
    if getattr(H, "_ru_patched", False):
        return
    orig = H.write_value

    def write_value(value, node, writer, config):
        if node.m_Type == "ReferencedObject" and isinstance(value, dict) and "data" not in value:
            for child in node.m_Children:
                if child.m_Type != "ReferencedObjectData":
                    orig(value[child.m_Name], child, writer, config)
            if H.metaflag_is_aligned(node.m_MetaFlag):
                writer.align_stream()
            return
        return orig(value, node, writer, config)

    H.write_value = write_value
    H._ru_patched = True


_patch_unitypy()
_VARS = None


def load_vars():
    """{(переменная, английское значение): русское} из translation/vars.txt."""
    global _VARS
    if _VARS is None:
        _VARS = {}
        p = os.path.join(TL, "vars.txt")
        if os.path.exists(p):
            for line in open(p, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n"):
                f = line.split("\t")
                if len(f) == 3 and not line.startswith("#"):
                    _VARS[(f[0], f[1])] = f[2]
    return _VARS


def apply_vars(t, tl):
    """Переводит значения в командах @set (var_name="COACH" и т.п.). Возвращает число замен."""
    import re
    if not tl:
        return 0
    n = 0
    pat = re.compile(r'(\b\w+\s*=\s*")([^"]*)(")')

    def sub(m):
        nonlocal hit
        key = (m.group(1).split("=")[0].strip(), m.group(2))
        if key in tl:
            hit = True
            return m.group(1) + tl[key] + m.group(3)
        return m.group(0)

    for r in t["references"]["RefIds"]:
        if r["type"]["class"] != "SetCustomVariable" or not isinstance(r.get("data"), dict):
            continue
        e = r["data"].get("Expression")
        if not isinstance(e, dict):
            continue
        hit = False
        if isinstance(e.get("value"), str):
            e["value"] = pat.sub(sub, e["value"])
        for part in e.get("raw", {}).get("parts", []):
            if isinstance(part.get("text"), str):
                part["text"] = pat.sub(sub, part["text"])
        n += hit
    return n


def _ui_lookup(x, field, tl, is_safe):
    """Перевод строки x в поле field: обычные надписи — по тексту, поля-названия — по паре (поле, текст)."""
    from ui_prepare import name_tail
    if x in tl and is_safe(field):
        return tl[x]
    t = name_tail(field)
    if t:
        return tl.get(t + "\t" + x)
    return None


def apply_ui(v, path, tl, is_safe):
    n = 0
    if isinstance(v, dict):
        for k, x in v.items():
            if isinstance(x, str):
                new = _ui_lookup(x, ".".join(path + [k]), tl, is_safe)
                if new is not None:
                    v[k] = new; n += 1
            else:
                n += apply_ui(x, path + [k], tl, is_safe)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            if isinstance(x, str):
                new = _ui_lookup(x, ".".join(path + ["[]"]), tl, is_safe)
                if new is not None:
                    v[i] = new; n += 1
            else:
                n += apply_ui(x, path + ["[]"], tl, is_safe)
    return n


def build_bundle(args):
    """Собирает один бандл. Возвращает (bundle, изменён, статистика, предупреждения)."""
    bundle, scripts, ui_ids, ui_tl = args
    import UnityPy
    from ui_prepare import is_safe
    env = UnityPy.load(catalog.original(bundle))
    stat = {"script": 0, "ui": 0, "font": 0, "atlas": 0, "var": 0}
    warn = []
    for o in env.objects:
        tname = o.type.name
        if tname == "Font":
            t = o.read_typetree()
            if t["m_Name"] in FONT_PLAN and len(t["m_FontData"]) > 1000:
                data = make_font(t["m_Name"])
                t["m_FontData"] = data if isinstance(t["m_FontData"], (bytes, bytearray)) else list(data)
                o.save_typetree(t); stat["font"] += 1
            continue
        if tname == "Texture2D" and bundle in TUT_BUNDLES:
            name = o.peek_name() or ""
            if os.path.exists(os.path.join(TUT_OUT, name + ".png")) or os.path.exists(os.path.join(TUT_OVERLAY, name + ".png")):
                d = o.read()
                img = tutorial_image(name, d)
                if img.size == (d.m_Width, d.m_Height):
                    d.image = img; d.save(); stat["ui"] += 1
                else:
                    warn.append(f"картинка обучения {d.m_Name}: размер {img.size} не совпадает с {d.m_Width}x{d.m_Height}")
            continue
        if tname == "TextAsset" and bundle == quiz.BUNDLE and o.peek_name() in quiz.ASSETS:
            qtl = load_tl(os.path.join(TL, "quiz.txt"))
            if qtl:
                d = o.read()
                try:
                    new, hits = quiz.translate(d.m_Name, d.m_Script, qtl)
                except Exception as e:
                    warn.append(f"викторина {d.m_Name}: {e!r}"); continue
                if hits:
                    d.m_Script = new; d.save(); stat["ui"] += hits
            continue
        if tname != "MonoBehaviour":
            continue
        try:
            names = [n.m_Name for n in o.serialized_type.node.m_Children]
        except Exception:
            continue
        if "textMap" in names and "playlist" in names:
            tl = scripts.get(str(o.path_id))
            if not tl:
                continue
            raw = bytes(o.get_raw_data())
            t = o.read_typetree(); o.save_typetree(t)
            if bytes(o.get_raw_data()) != raw:
                warn.append(f"сценарий {t['m_Name']}: чтение/запись искажает ассет — пропущен"); o.set_raw_data(raw); continue
            keys = t["textMap"]["idToText"]["keys"]; vals = t["textMap"]["idToText"]["values"]
            for k, i in enumerate(keys):
                if i in tl:
                    vals[k] = tl[i]; stat["script"] += 1
            stat["var"] += apply_vars(t, load_vars())
            o.save_typetree(t)
        elif "m_FaceInfo" in names and "m_GlyphTable" in names:
            if "m_IsMultiAtlasTexturesEnabled" not in names:
                continue
            t = o.read_typetree()
            if t.get("m_AtlasPopulationMode") == 1 and t["m_SourceFontFile"]["m_PathID"] != 0 and not t["m_IsMultiAtlasTexturesEnabled"]:
                t["m_IsMultiAtlasTexturesEnabled"] = 1
                o.save_typetree(t); stat["atlas"] += 1
        elif o.path_id in ui_ids:
            raw = bytes(o.get_raw_data())
            try:
                t = o.read_typetree(); o.save_typetree(t)
            except Exception as e:
                warn.append(f"ui {bundle} {o.path_id}: {e!r}"[:160]); o.set_raw_data(raw); continue
            if bytes(o.get_raw_data()) != raw:
                warn.append(f"ui {bundle} {o.path_id} ({t.get('m_Name', '')}): чтение/запись искажает ассет — пропущен"); o.set_raw_data(raw); continue
            body = {k: v for k, v in t.items() if k not in ("m_GameObject", "m_Script", "m_Enabled", "m_Name")}
            n = apply_ui(body, [], ui_tl, is_safe)
            if n:
                t.update(body); o.save_typetree(t); stat["ui"] += n
    changed = any(stat.values())
    if changed:
        os.makedirs(BUILD, exist_ok=True)
        with open(os.path.join(BUILD, bundle), "wb") as f:
            f.write(env.file.save(packer="lz4"))
    return bundle, changed, stat, warn


def main():
    if "--restore" in sys.argv:
        print("возвращено оригинальных бандлов:", catalog.restore())
        if os.path.exists(DATA_ORIG):
            import shutil
            shutil.copy2(DATA_ORIG, GAME_DATA); print("возвращён data.unity3d")
        return
    run(install="--install" in sys.argv, data="--no-data" not in sys.argv)


def run(install=False, data=True, only=None, print=print, progress=None):
    """Собирает перевод и, если install, кладёт его в игру.
    only — имена бандлов, которыми ограничиться (установщик берёт список из work/release.json);
    print — куда писать подробности; progress(готово, всего) зовётся после каждого бандла.
    Возвращает {"built": [...], "warnings": [...], "stat": {...}, "data": {...} или None}."""
    manifest = json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8"))
    index = [json.loads(l) for l in open(os.path.join(ROOT, "work", "index.jsonl"), encoding="utf-8")]

    # сценарии: bundle -> {path_id: {id: ru}}
    scripts = {}; total = done = 0
    for m in manifest:
        tl = load_tl(os.path.join(TL, m["file"][:-5] + ".txt"))
        total += m["texts"]; done += len(tl)
        if tl:
            scripts.setdefault(m["bundle"], {})[str(m["path_id"])] = tl
        print(f"  {m['script']:<45} {len(tl)}/{m['texts']}")

    # интерфейс: английская строка -> русская; bundle -> {path_id}
    ui_tl = {}; ui_objs = {}
    ui_src = os.path.join(ROOT, "work", "src", "ui.json")
    if os.path.exists(ui_src) and os.path.exists(os.path.join(TL, "ui.txt")):
        from ui_prepare import is_safe
        by_id = load_tl(os.path.join(TL, "ui.txt"))
        for x in json.load(open(ui_src, encoding="utf-8")):
            if x["id"] in by_id and by_id[x["id"]] != x["text"]:
                ui_tl[x["text"]] = by_id[x["id"]]
        from ui_prepare import name_tail, load_names
        names = load_names()
        n_plain = len(ui_tl)
        ui_tl.update(names)
        used = set()
        for r in json.load(open(os.path.join(ROOT, "work", "ui.json"), encoding="utf-8")):
            if r["text"] in ui_tl and is_safe(r["field"]):
                ui_objs.setdefault(r["bundle"], set()).add(r["path_id"])
            else:
                t = name_tail(r["field"])
                if t and t + "\t" + r["text"] in names:
                    ui_objs.setdefault(r["bundle"], set()).add(r["path_id"]); used.add(t + "\t" + r["text"])
        for k in sorted(set(names) - used):
            print("  ! название не найдено в данных:", k.replace("\t", " = "))
        print(f"  интерфейс: строк с переводом {n_plain}, названий {len(names)}, бандлов {len(ui_objs)}")
    else:
        print("  интерфейс: перевода нет")

    # шрифты: бандлы с нужными Font и с динамическими шрифтами TMP
    font_bundles = set()
    for r in index:
        if any(nm in FONT_PLAN for nm, _ in r["font"]) or any(m[2][:2] == ["m_Version", "m_FaceInfo"] for m in r["mono"]):
            font_bundles.add(r["bundle"])
    for nm in FONT_PLAN:   # шрифты готовим заранее, до параллельной сборки
        make_font(nm)

    extra = {quiz.BUNDLE} if os.path.exists(os.path.join(TL, "quiz.txt")) else set()
    todo = sorted(set(scripts) | set(ui_objs) | font_bundles | extra | TUT_BUNDLES)
    if only is not None:
        todo = [b for b in todo if b in only]
    jobs = [(b, scripts.get(b, {}), ui_objs.get(b, set()), ui_tl if b in ui_objs else {}) for b in todo]
    built = []; warnings = []; tot = {"script": 0, "ui": 0, "font": 0, "atlas": 0, "var": 0}
    with ProcessPoolExecutor(max(1, min(12, os.cpu_count() or 4))) as ex:
        for n, (bundle, changed, stat, warn) in enumerate(ex.map(build_bundle, jobs, chunksize=2), 1):
            for w in warn:
                print("  !", w); warnings.append(w)
            if changed:
                built.append(bundle)
                for k in tot:
                    tot[k] += stat[k]
            if progress:
                progress(n, len(jobs))
    print(f"собрано бандлов: {len(built)}; реплик сценария {tot['script']}, строк интерфейса {tot['ui']}, шрифтов {tot['font']}, атласов {tot['atlas']}, подписей и локаций {tot['var']}")
    ds = None
    if data:   # сначала собирается всё, потом ставится: при сбое сборки игра остаётся нетронутой
        ds = build_data()
        print(f"data.unity3d: документов {ds['text']}, шрифтов {ds['font']}, атласов {ds['atlas']}; размер {os.path.getsize(DATA_BUILD)} (оригинал {os.path.getsize(DATA_ORIG)})")
    if install and built:
        print("установлено; проверка CRC отключена для", catalog.install(built), "бандлов")
    if install and data:
        import shutil
        shutil.copy2(DATA_BUILD, GAME_DATA); print("data.unity3d установлен")
    print(f"переведено {done}/{total} реплик сюжета ({100 * done / max(total, 1):.1f}%)")
    return {"built": built, "warnings": warnings, "stat": tot, "data": ds}


if __name__ == "__main__":
    main()
