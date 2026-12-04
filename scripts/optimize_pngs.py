# -*- coding: utf-8 -*-
"""بهینه‌سازی نهایی PNGها (سند فاز ۴ — وظیفه ۶الف): Pillow optimize بی‌اتلاف.

اجرا:  python scripts/optimize_pngs.py
"""

import os
import sys

from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(BASE, "assets")


def main():
    total_before = total_after = 0
    count = 0
    for dirpath, _dirs, files in os.walk(ROOT):
        for name in files:
            if not name.lower().endswith(".png"):
                continue
            path = os.path.join(dirpath, name)
            before = os.path.getsize(path)
            try:
                img = Image.open(path)
                img.save(path, optimize=True)
                img.close()
            except Exception as exc:  # noqa: BLE001 — بهینه‌سازی هرگز مرگبار نیست
                print(f"  SKIP {name}: {exc}")
                continue
            after = os.path.getsize(path)
            total_before += before
            total_after += after
            count += 1
            if after < before * 0.98:
                print(f"  {os.path.relpath(path, BASE)}: "
                      f"{before//1024}KB → {after//1024}KB")
    saved = 100.0 * (total_before - total_after) / max(1, total_before)
    print(f"OK — {count} PNG بهینه شد ({saved:.1f}% صرفه‌جویی، بی‌اتلاف)")


if __name__ == "__main__":
    sys.exit(main())
