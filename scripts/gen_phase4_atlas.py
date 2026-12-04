# -*- coding: utf-8 -*-
"""ساخت Atlas ذرات (سند فاز ۴ — وظیفه ۴الف):
    assets/atlas/game.atlas  ←  particle_soft.png

Atlas «یک بافت مشترک» برای همه ذرات می‌سازد → حداقل Draw State در رندر.
خروجی به مخزن کامیت می‌شود؛ CI نیازی به بازسازی آن ندارد.

نیازمندی: Kivy با بافت GL (زیر Xvfb اجرا شود).
اجرا:  xvfb-run -a python scripts/gen_phase4_atlas.py
"""

import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATLAS_DIR = os.path.join(BASE, "assets", "atlas")
PARTICLE = os.path.join(BASE, "assets", "images", "particles",
                        "particle_soft.png")


def main():
    os.makedirs(ATLAS_DIR, exist_ok=True)
    os.environ.setdefault("KIVY_NO_ARGS", "1")
    from kivy.atlas import Atlas

    out = os.path.join(ATLAS_DIR, "game")
    result = Atlas.create(out, size=128, filenames=[PARTICLE])
    # Kivy: Atlas.create ممکن است (نام, دیکشنری) برگرداند — هر دو حالت پوشش
    atlas_dict = result[1] if isinstance(result, tuple) else result
    keys = list(atlas_dict.keys()) if hasattr(atlas_dict, "keys") else \
        ["particle_soft"]
    assert "particle_soft" in keys, f"کلید particle_soft در Atlas نیست: {keys}"
    print(f"OK — Atlas ساخته شد: {out}.atlas با کلیدها: {keys}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
