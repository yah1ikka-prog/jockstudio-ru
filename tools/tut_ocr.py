"""Распознаёт текст на картинках обучения и группирует строки в абзацы.

tut_ocr.py [имя картинки ...] -> work\\tutorials\\ocr\\<имя>.json:
  {"paragraphs": [{"id", "box": [x0,y0,x1,y1], "lines": [{"box", "text", "cyan": [[x0,x1],...]}], "text", "size", "color"}]}
В text голубые (выделенные) слова обёрнуты в [c]...[/c].
"""
import json, os, sys
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "tutorials", "orig")
OUT = os.path.join(ROOT, "work", "tutorials", "ocr"); os.makedirs(OUT, exist_ok=True)
ocr = RapidOCR()


def is_cyan(px):
    r, g, b = px[..., 0].astype(int), px[..., 1].astype(int), px[..., 2].astype(int)
    return (g > 170) & (b > 170) & (r < g - 60)


def is_white(px):
    r, g, b = px[..., 0].astype(int), px[..., 1].astype(int), px[..., 2].astype(int)
    return (r > 185) & (g > 185) & (b > 185)


def mark_cyan(text, box, rgb):
    """Размечает слова строки как голубые по цвету пикселей (положение слов — пропорционально длине)."""
    x0, y0, x1, y1 = box
    reg = rgb[y0:y1, x0:x1]
    cy = is_cyan(reg).sum(0); wh = is_white(reg).sum(0)
    words = text.split(" ")
    total = len(text) or 1
    pos = 0; out = []; flags = []
    for w in words:
        a = int((pos / total) * (x1 - x0)); b = int(((pos + len(w)) / total) * (x1 - x0))
        c = cy[a:b + 1].sum(); h = wh[a:b + 1].sum()
        flags.append(c > h and c > 0)
        pos += len(w) + 1
    i = 0
    while i < len(words):
        if flags[i]:
            j = i
            while j + 1 < len(words) and flags[j + 1]:
                j += 1
            out.append("[c]" + " ".join(words[i:j + 1]) + "[/c]"); i = j + 1
        else:
            out.append(words[i]); i += 1
    return " ".join(out), all(flags), any(flags)


def run(name):
    im = Image.open(os.path.join(SRC, name + ".png")).convert("RGBA")
    bg = Image.new("RGBA", im.size, (8, 14, 20, 255)); bg.alpha_composite(im)
    rgb = np.array(bg.convert("RGB"))
    res, _ = ocr(rgb[:, :, ::-1])
    lines = []
    for pts, text, score in res or []:
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        box = [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))]
        marked, allc, anyc = mark_cyan(text, box, rgb)
        lines.append({"box": box, "text": text, "marked": marked, "all_cyan": bool(allc), "score": round(float(score), 2)})
    lines.sort(key=lambda l: (l["box"][1], l["box"][0]))
    # абзацы: строки с близким левым краем и шагом по вертикали меньше 1.9 высоты
    paras = []
    for l in lines:
        h = l["box"][3] - l["box"][1]
        best = None
        for p in paras:
            last = p["lines"][-1]; lh = last["box"][3] - last["box"][1]
            gap = l["box"][1] - last["box"][3]
            if abs(l["box"][0] - p["lines"][0]["box"][0]) < max(14, 0.6 * lh) and -0.3 * lh < gap < 0.9 * lh and 0.75 < h / max(lh, 1) < 1.35:
                best = p
        if best is None:
            best = {"lines": []}; paras.append(best)
        best["lines"].append(l)
    out = []
    for i, p in enumerate(paras):
        ls = p["lines"]
        box = [min(l["box"][0] for l in ls), min(l["box"][1] for l in ls), max(l["box"][2] for l in ls), max(l["box"][3] for l in ls)]
        pitch = (ls[-1]["box"][1] - ls[0]["box"][1]) / (len(ls) - 1) if len(ls) > 1 else None
        text = " ".join(l["marked"] for l in ls).replace("[/c] [c]", " ")
        if all(l["all_cyan"] for l in ls):
            text = text.replace("[c]", "").replace("[/c]", "")
        out.append({"id": i, "box": box, "n_lines": len(ls), "line_h": round(sum(l["box"][3] - l["box"][1] for l in ls) / len(ls), 1),
                    "pitch": round(pitch, 1) if pitch else None, "color": "cyan" if all(l["all_cyan"] for l in ls) else "white",
                    "text": text, "lines": [{"box": l["box"], "text": l["text"], "score": l["score"]} for l in ls]})
    json.dump({"name": name, "size": list(im.size), "paragraphs": out}, open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".png"))
for n in names:
    ps = run(n)
    print(f"{n}: абзацев {len(ps)}")
    if len(names) <= 2:
        for p in ps:
            print(f"  {p['id']:2} {p['box']} lines={p['n_lines']} h={p['line_h']} pitch={p['pitch']} {p['color']} | {p['text'][:110]}")
