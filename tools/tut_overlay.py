"""«Накладки» для картинок обучения: PNG, где непрозрачны только точки, изменённые переводом.

В архив для игроков идут они, а не целые картинки (целые — это картинки самой игры).
build.py при установке накладывает их на оригинал из копии игрока (build.tutorial_image).

  tut_overlay.py   work/tutorials/out/*.png + оригиналы -> tutorials_overlay/*.png, с проверкой обратной сборки
"""
import json, os, sys
import numpy as np
import UnityPy
from PIL import Image
import catalog
from catalog import ROOT

OUT = os.path.join(ROOT, "work", "tutorials", "out")
DST = os.path.join(ROOT, "tutorials_overlay")


def main():
    index = json.load(open(os.path.join(ROOT, "work", "tutorials", "index.json"), encoding="utf-8"))
    names = {x["name"] for x in index}
    os.makedirs(DST, exist_ok=True)
    done = bad = 0; size = 0
    for bundle in sorted({x["bundle"] for x in index}):
        for o in UnityPy.load(catalog.original(bundle)).objects:
            if o.type.name != "Texture2D" or (o.peek_name() or "") not in names:
                continue
            name = o.peek_name()
            png = os.path.join(OUT, name + ".png")
            if not os.path.exists(png):
                continue
            base = np.asarray(o.read().image.convert("RGBA"))
            new = np.asarray(Image.open(png).convert("RGBA"))
            if base.shape != new.shape:
                print("  ! размер не совпадает:", name); bad += 1; continue
            if (base[..., 3] != new[..., 3]).any():
                print("  ! перевод меняет прозрачность, накладка её не передаёт:", name); bad += 1; continue
            mask = (base[..., :3] != new[..., :3]).any(axis=2)
            over = np.zeros_like(new)
            over[mask, :3] = new[mask, :3]
            over[mask, 3] = 255
            dst = os.path.join(DST, name + ".png")
            Image.fromarray(over, "RGBA").save(dst, optimize=True)
            # обратная сборка тем же способом, что в build.tutorial_image
            o2 = Image.open(dst).convert("RGBA")
            b2 = Image.fromarray(base, "RGBA")
            back = Image.composite(o2.convert("RGB"), b2.convert("RGB"), o2.getchannel("A")).convert("RGBA")
            back.putalpha(b2.getchannel("A"))
            if not (np.asarray(back) == new).all():
                print("  ! обратная сборка не совпала:", name); bad += 1; continue
            done += 1; size += os.path.getsize(dst)
    print(f"накладок: {done}, с ошибками: {bad}, всего {size / 1e6:.1f} МБ")
    return bad == 0 and done > 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
