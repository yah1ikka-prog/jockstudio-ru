"""Обзорные листы для проверки картинок обучения: по 4 картинки на лист в половинном размере.
tut_sheet.py [имена, которые пропустить] -> work\\tutorials\\sheets\\sheet_N.png"""
import os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "tutorials", "out")
SH = os.path.join(ROOT, "work", "tutorials", "sheets"); os.makedirs(SH, exist_ok=True)
skip = set(sys.argv[1:])
names = [f[:-4] for f in sorted(os.listdir(OUT)) if f.endswith(".png") and f[:-4] not in skip]
for n in range(0, len(names), 4):
    sheet = Image.new("RGB", (2048, 1024), (40, 44, 52))
    for k, name in enumerate(names[n:n + 4]):
        im = Image.open(os.path.join(OUT, name + ".png")).convert("RGBA")
        bg = Image.new("RGBA", im.size, (40, 44, 52, 255)); bg.alpha_composite(im)
        sheet.paste(bg.convert("RGB").resize((1024, 512), Image.LANCZOS), ((k % 2) * 1024, (k // 2) * 512))
    sheet.save(os.path.join(SH, f"sheet_{n // 4 + 1}.png"))
    print(n // 4 + 1, names[n:n + 4])
