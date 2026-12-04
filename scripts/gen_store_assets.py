# -*- coding: utf-8 -*-
"""ساخت دارایی‌های نهایی فروشگاه گوگل پلی — فاز ۵ (سند — وظیفه ۳).

ورودی:  data/store_shots/*.png (فریم‌های واقعی ۱۰۸۰×۱۹۲۰ از SHOTS)
خروجی:  docs/play_store/screenshots/*.png   (با بنر کپشن فارسی)
        docs/play_store/screenshots_tablet/*.png (۱۲۰۰×۱۹۲۰ — ۲ عدد)
        docs/play_store/feature_graphic.png (۱۰۲۴×۵۰۰)

کپشن‌ها با فونت Vazirmatn-Bold + شکل‌دهی arabic_reshaper رندر می‌شوند.
اجرا:  python scripts/gen_store_assets.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import arabic_reshaper
from bidi.algorithm import get_display

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(REPO, "data", "store_shots")
OUT_DIR = os.path.join(REPO, "docs", "play_store", "screenshots")
TABLET_DIR = os.path.join(REPO, "docs", "play_store", "screenshots_tablet")
FG_PATH = os.path.join(REPO, "docs", "play_store", "feature_graphic.png")
FONT_BOLD = os.path.join(REPO, "assets", "fonts", "Vazirmatn-Bold.ttf")

CAPTIONS = {
    "01_main_menu": "سفری در دنیای رنگ‌ها و زمانه",
    "02_settings": "همه چیز تحت کنترل شماست",
    "03_shop": "اسکین‌های متنوع تیر و چرخ",
    "04_leaderboard": "رقابت با رکوردهای خودت",
    "05_gameplay": "لمس کن، شلیک کن، جواهر بشکن!",
    "06_win": "ستاره‌های سه‌گانه را جمع کن",
    "07_story": "داستان افسانه چرخ زمانه",
}

GEMS = [(230, 60, 100), (255, 170, 40), (70, 190, 90), (50, 140, 230),
        (150, 90, 220), (245, 215, 70), (30, 200, 180)]


def fa(text):
    """شکل‌دهی + RTL برای رندر PIL."""
    return get_display(arabic_reshaper.reshape(text))


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def caption_banner(img, text):
    """بنر پایین تصویر: گرادیان تیره + متن سفید وسط‌چین."""
    width, height = img.size
    band = 190
    overlay = Image.new("RGBA", (width, band), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for y in range(band):
        alpha = int(200 * (y / band) ** 0.8)
        draw.line([(0, y), (width, y)], fill=(10, 18, 38, alpha))
    img.paste(overlay, (0, height - band), overlay)
    draw = ImageDraw.Draw(img)
    fnt = font(64)
    text_img = fa(text)
    box = draw.textbbox((0, 0), text_img, font=fnt)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(((width - tw) / 2 - box[0], height - band / 2 - th / 2 - box[1]),
              text_img, font=fnt, fill=(255, 255, 255, 255))
    return img


def feature_graphic():
    """Feature Graphic ۱۰۲۴×۵۰۰ — گرادیان آسمان + چرخ + جواهرها + عنوان."""
    width, height = 1024, 500
    img = Image.new("RGB", (width, height))
    top, bottom = (44, 88, 160), (126, 182, 238)
    for y in range(height):
        t = y / height
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(width):
            pass
    # گرادیان سریع‌تر با خطوط افقی
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)

    # حلقه چرخ طلایی سمت راست
    cx, cy, r = 800, 250, 170
    ring_w = 34
    draw.ellipse([cx - r - ring_w, cy - r - ring_w, cx + r + ring_w,
                  cy + r + ring_w], fill=(150, 96, 40))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(52, 84, 140))
    for i in range(7):
        import math
        ang = i * (360 / 7) - 90
        gx = cx + int(r * math.cos(math.radians(ang)))
        gy = cy + int(r * math.sin(math.radians(ang)))
        color = GEMS[i % len(GEMS)]
        gr = 34
        draw.ellipse([gx - gr, gy - gr, gx + gr, gy + gr],
                     fill=color, outline=(30, 30, 30, 60), width=3)
        draw.ellipse([gx - gr + 6, gy - gr + 6, gx - gr + 18,
                      gy - gr + 18], fill=(255, 255, 255))

    # ستاره‌های پراکنده
    import random
    rnd = random.Random(42)
    for _ in range(40):
        x, y = rnd.randint(0, width - 1), rnd.randint(0, height - 1)
        s = rnd.choice((2, 2, 3, 4))
        draw.ellipse([x - s, y - s, x + s, y + s], fill=(240, 246, 255))

    # عنوان فارسی
    title = fa("چرخ جواهرات")
    sub = fa("دقت • سرعت • تمرکز")
    fnt_big, fnt_small = font(96), font(40)
    tb = draw.textbbox((0, 0), title, font=fnt_big)
    sb = draw.textbbox((0, 0), sub, font=fnt_small)
    tx, ty = 90, 150
    draw.text((tx + 4, ty + 4), title, font=fnt_big, fill=(20, 35, 60))
    draw.text((tx, ty), title, font=fnt_big, fill=(255, 214, 90))
    sx, sy = 100, 300
    draw.text((sx + 2, sy + 2), sub, font=fnt_small, fill=(25, 45, 75))
    draw.text((sx, sy), sub, font=fnt_small, fill=(255, 255, 255))
    img.save(FG_PATH, optimize=True)
    print("FEATURE_GRAPHIC", FG_PATH, img.size)


def tablet_variants():
    """دو اسکرین‌شات تبلت ۱۲۰۰×۱۹۲۰ (بزرگ‌نمایی نرم از نسخه گوشی)."""
    os.makedirs(TABLET_DIR, exist_ok=True)
    for name in ("01_main_menu", "05_gameplay"):
        src = Image.open(os.path.join(OUT_DIR, name + ".png")).convert("RGB")
        big = src.resize((1200, 1920), Image.LANCZOS)
        big = big.filter(ImageFilter.SMOOTH_MORE)
        dst = os.path.join(TABLET_DIR, name + "_tablet.png")
        big.save(dst, optimize=True)
        print("TABLET", dst, big.size)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    names = sorted(os.listdir(SRC_DIR))
    produced = 0
    for name in names:
        if not name.endswith(".png"):
            continue
        key = name[:-4]
        img = Image.open(os.path.join(SRC_DIR, name)).convert("RGBA")
        img = caption_banner(img, CAPTIONS.get(key, ""))
        out = os.path.join(OUT_DIR, name)
        img.convert("RGB").save(out, optimize=True)
        print("SHOT", out, img.size)
        produced += 1
    assert produced >= 4, f"اسکرین‌شات ورودی ناکافی: {produced}"
    feature_graphic()
    tablet_variants()
    print(f"OK — {produced} اسکرین‌شات + feature graphic + تبلت")


if __name__ == "__main__":
    main()
