"""Проверка: перерисованные картинки обучения в собранном бандле совпадают с work\\tutorials\\out (с учётом сжатия DXT)."""
import json, os
import numpy as np
import UnityPy
from PIL import Image
from catalog import ROOT, BUILD

idx = json.load(open(os.path.join(ROOT, "work", "tutorials", "index.json"), encoding="utf-8"))
out = os.path.join(ROOT, "work", "tutorials", "out")
for b in sorted({x["bundle"] for x in idx}):
    env = UnityPy.load(os.path.join(BUILD, b))
    n = 0; worst = 0.0
    for o in env.objects:
        if o.type.name != "Texture2D":
            continue
        d = o.read()
        p = os.path.join(out, d.m_Name + ".png")
        if not os.path.exists(p):
            continue
        a = np.array(d.image.convert("RGBA")).astype(int); r = np.array(Image.open(p).convert("RGBA")).astype(int)
        vis = r[..., 3] > 200
        diff = np.abs(a[..., :3] - r[..., :3])[vis].mean()
        worst = max(worst, diff); n += 1
        print(f"  {d.m_Name:<24} формат {d.m_TextureFormat} {d.m_Width}x{d.m_Height} среднее отличие {diff:.2f}")
    print(f"{b}: проверено {n}, наибольшее среднее отличие {worst:.2f}")
