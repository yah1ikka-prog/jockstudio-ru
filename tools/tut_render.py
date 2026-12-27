"""Перерисовывает картинки обучения: стирает английский текст и вписывает русский.

tut_render.py [имя ...] : work\\tutorials\\orig + ocr + translation\\tutorials\\<имя>.json -> work\\tutorials\\out\\<имя>.png
Формат перевода: {"items": [{"ids": [номера абзацев из ocr], "ru": "текст с [c]выделением[/c]"}, {"ids": [..], "keep": true}]}
  необязательные поля: "bold": true/false, "size": множитель кегля, "grow": на сколько можно расширить вправо (доля ширины),
  "align": "center", "color": "white" | "cyan".
"""
import io, json, os, re, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "work", "tutorials")
TR = os.path.join(ROOT, "translation", "tutorials")
OUT = os.path.join(T, "out"); os.makedirs(OUT, exist_ok=True)
WHITE = (238, 244, 246); CYAN = (84, 238, 250); GRAY = (150, 160, 166)
_fonts = {}


def font(weight, size, narrow=False):
    key = (weight, narrow)
    if key not in _fonts:
        p = os.path.join(ROOT, "fonts", "out", f"tut-{'n' if narrow else 'w'}{weight}.ttf")
        if not os.path.exists(p):
            f = TTFont(os.path.join(ROOT, "fonts", "src", "SofiaSansSemiCondensed.ttf" if narrow else "SofiaSans.ttf"))
            instancer.instantiateVariableFont(f, {"wght": weight}, inplace=True)
            from fontfix import russian_forms
            russian_forms(f)
            f.save(p)
        _fonts[key] = open(p, "rb").read()
    return ImageFont.truetype(io.BytesIO(_fonts[key]), max(6, int(round(size))))


def tokens(text, base):
    """[(слово, цвет)] — слова с цветом; [c]..[/c] переключает на голубой."""
    out = []; color = base
    for part in re.split(r"(\[/?[cg]\])", text):
        if part == "[c]":
            color = CYAN
        elif part == "[g]":
            color = GRAY
        elif part in ("[/c]", "[/g]"):
            color = base
        else:
            for w in re.findall(r"\S+|\s+", part):
                out.append((w, color))
    return out


def layout(toks, fnt, width):
    """Перенос по словам. Возвращает строки: [[(текст, цвет, x)]], ширины строк."""
    lines = [[]]; x = 0.0; widths = [0.0]
    i = 0
    # склеиваем соседние непробельные куски (слово из разноцветных частей не рвём)
    groups = []; cur = []
    for w, c in toks:
        if w.isspace():
            if cur:
                groups.append(cur); cur = []
            groups.append(None)
        else:
            cur.append((w, c))
    if cur:
        groups.append(cur)
    space = fnt.getlength(" ")
    pending_space = False
    for g in groups:
        if g is None:
            pending_space = True; continue
        gw = sum(fnt.getlength(w) for w, _ in g)
        add = space if (pending_space and lines[-1]) else 0
        if lines[-1] and x + add + gw > width:
            lines.append([]); widths.append(0.0); x = 0.0; add = 0
        x += add
        for w, c in g:
            lines[-1].append((w, c, x)); x += fnt.getlength(w)
        widths[-1] = x; pending_space = False
    return lines, widths


def erase(rgb, boxes):
    mask = np.zeros(rgb.shape[:2], np.uint8)
    H, W = mask.shape
    for x0, y0, x1, y1 in boxes:
        x0 = max(0, x0 - 4); y0 = max(0, y0 - 4); x1 = min(W, x1 + 4); y1 = min(H, y1 + 4)
        reg = rgb[y0:y1, x0:x1].astype(int)
        med = np.median(reg.reshape(-1, 3), axis=0)
        diff = np.abs(reg - med).max(axis=2)
        mask[y0:y1, x0:x1] |= (diff > 26).astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=2)
    return cv2.inpaint(rgb, mask, 4, cv2.INPAINT_TELEA)


def free_space(rgb, box, axis, limit):
    """Сколько однородного фона есть правее (axis=0) или ниже (axis=1) блока: идём, пока полоса не меняется резко."""
    x0, y0, x1, y1 = box
    H, W = rgb.shape[:2]
    if axis == 0:
        band = rgb[max(0, y0 + 2):min(H, y1 - 2), :, :].astype(int).transpose(1, 0, 2)   # [x][y]
        start, end = min(x1, W - 1), min(W - 1, x1 + limit)
    else:
        band = rgb[:, max(0, x0 + 2):min(W, x1 - 2), :].astype(int)                       # [y][x]
        start, end = min(y1, H - 1), min(H - 1, y1 + limit)
    if band.shape[1] == 0:
        return 0
    prev = band[start].mean(axis=0)
    p = start
    while p < end:
        col = band[p + 1]
        if np.abs(col.mean(axis=0) - prev).max() > 12 or (col.max(axis=0) - col.min(axis=0)).max() > 46:
            break
        prev = col.mean(axis=0) * 0.5 + prev * 0.5
        p += 1
    return max(0, p - start - (12 if axis == 0 else 6))


def render(name):
    ocr = json.load(open(os.path.join(T, "ocr", name + ".json"), encoding="utf-8"))
    spec = json.load(open(os.path.join(TR, name + ".json"), encoding="utf-8"))
    paras = {p["id"]: p for p in ocr["paragraphs"]}
    im = Image.open(os.path.join(T, "orig", name + ".png")).convert("RGBA")
    alpha = im.getchannel("A")
    rgb = np.array(im.convert("RGB"))
    covered = set(); todo = []; notes = []
    for it in spec["items"]:
        ids = it["ids"]; covered.update(ids)
        if it.get("keep"):
            continue
        ps = [paras[i] for i in ids]
        todo.append((it, ps))
    for i in set(paras) - covered:
        notes.append(f"абзац {i} не описан: {paras[i]['text'][:40]!r}")
    boxes = [l["box"] for _, ps in todo for p in ps for l in p["lines"]]
    for _, ps in todo:
        if len(ps) > 1:   # склеенные блоки: стираем всю общую область — между ними могла остаться нераспознанная строка
            boxes.append([min(p["box"][0] for p in ps), min(p["box"][1] for p in ps), max(p["box"][2] for p in ps), max(p["box"][3] for p in ps)])
    rgb = erase(rgb, boxes)
    # «панели»: область целиком заливается фоном и набирается заново списком (для экранов-списков вроде настроек)
    for pn in spec.get("panels", []):
        x0, y0, x1, y1 = pn["rect"]
        rgb[y0:y1, x0:x1] = np.median(rgb[y0:y1, x0:x1].reshape(-1, 3), axis=0)
    canvas = Image.fromarray(rgb)
    draw = ImageDraw.Draw(canvas)
    for pn in spec.get("panels", []):
        x0, y0, x1, y1 = pn["rect"]
        padx, pady = pn.get("pad", [28, 20])
        scale = 1.0
        while True:
            size = pn.get("size", 22) * scale; pitch = pn.get("pitch", pn.get("size", 22) * 1.3) * scale
            f = font(600, size); fb = f
            placed = []; y = y0 + pady + size * 0.8
            for row in pn["rows"]:
                y += row.get("gap", 0) * scale
                bx = x0 + padx + row.get("in", 0) * size * 1.25
                tx = bx + (size * 0.95 if row.get("b") else 0)
                lines, widths = layout(tokens(row["t"], WHITE), f, x1 - padx * 0.6 - tx)
                if row.get("b"):
                    placed.append(("b", bx, y, {"c": CYAN, "g": GRAY, "w": WHITE}[row["b"]], size))
                for line in lines:
                    placed.append(("t", tx, y, line, None)); y += pitch
            if y - pitch <= y1 - pady * 0.5 or scale < 0.6:
                break
            scale -= 0.03
        if scale < 0.85:
            notes.append(f"панель {pn['rect']}: кегль уменьшен до {scale:.2f}")
        for kind, px, py, val, sz in placed:
            if kind == "b":
                h = sz * 0.56
                draw.polygon([(px, py - h * 1.05), (px, py + h * 0.05), (px + h * 0.9, py - h * 0.5)], fill=val)
            else:
                for text, c, dx in val:
                    draw.text((px + dx, py), text, font=fb if c == CYAN else f, fill=c, anchor="ls")
    for it, ps in todo:
        if not it.get("ru"):
            continue
        box = [min(p["box"][0] for p in ps), min(p["box"][1] for p in ps), max(p["box"][2] for p in ps), max(p["box"][3] for p in ps)]
        first = ps[0]
        n0 = sum(p["n_lines"] for p in ps)
        pitch0 = first["pitch"] or first["line_h"] * 1.2
        color = it.get("color", first["color"])
        size0 = (pitch0 / 1.2 if first["pitch"] else first["line_h"] * (1.1 if color == "cyan" else 1.0)) * it.get("size", 1.0)
        base = CYAN if color == "cyan" else WHITE
        bold = it.get("bold", color == "cyan" and n0 == 1)
        weight = 800 if bold else 560
        bw = box[2] - box[0]; bh = box[3] - box[1]
        if "grow" in it:
            maxw = bw * (1 + it["grow"])
        else:
            maxw = bw + free_space(rgb, box, 0, int(bw * 1.5) + 60)
        maxh = bh + (0 if n0 == 1 else free_space(rgb, box, 1, int(pitch0 * 2)))
        toks = tokens(it["ru"], base)
        best = None
        for narrow in (False, True):
            scale = 1.0
            while scale > 0.5:
                f = font(weight, size0 * scale, narrow)
                lines, widths = layout(toks, f, maxw)
                pitch = pitch0 * scale
                h = (len(lines) - 1) * pitch + first["line_h"] * scale
                if max(widths) <= maxw + 0.5 and h <= maxh + 0.5 and (n0 > 1 or len(lines) == 1):
                    break
                scale -= 0.03
            if best is None or scale > best[0] + 0.06:
                best = (scale, narrow, f, lines, widths, pitch, h)
            if best[0] >= 0.9:
                break
        scale, narrow, f, lines, widths, pitch, h = best
        if scale < 0.8:
            notes.append(f"{it['ids']}: кегль уменьшен до {scale:.2f}{' (узкий)' if narrow else ''}: {it['ru'][:40]!r}")
        y = box[1] + max(0, (bh - h) / 2) + first["line_h"] * scale * 0.80
        for line, w in zip(lines, widths):
            x = box[0] + ((bw - w) / 2 if it.get("align") == "center" else 0)
            for text, c, dx in line:
                draw.text((x + dx, y), text, font=f, fill=c, anchor="ls")
            y += pitch
    out = canvas.convert("RGBA"); out.putalpha(alpha)
    out.save(os.path.join(OUT, name + ".png"))
    return notes


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(f[:-5] for f in os.listdir(TR) if f.endswith(".json"))
    for n in names:
        notes = render(n)
        print(f"{n}: готово" + ("".join("\n   ! " + x for x in notes)))
