# -*- coding: utf-8 -*-
"""تولید دارایی‌های گرافیکی فاز ۴ (وظایف ۶ و ۱۱ سند):
    * assets/images/particles/particle_soft.png — ذره نرم برای Atlas
    * assets/icons/app_icon.png                — آیکون ۵۱۲×۵۱۲ (سند)
    * assets/icons/splash.png                  — اسپلش ۱۰۸۰×۱۹۲۰ (سند)

اجرا:  python scripts/gen_phase4_graphics.py
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES = os.path.join(BASE, "assets", "images")
ICONS = os.path.join(BASE, "assets", "icons")
FONTS = os.path.join(BASE, "assets", "fonts")

GEMS = {
    "magenta": (233, 30, 99), "blue": (33, 150, 243),
    "orange": (255, 152, 0), "green": (76, 175, 80),
    "purple": (156, 39, 176), "yellow": (255, 235, 59),
}


def gen_particle():
    """ذره نرم — گرادیان شعاعی سفید (برای بافت مشترک Atlas ذرات)."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    c = (size - 1) / 2.0
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c) / c
            a = max(0.0, 1.0 - d)
            px[x, y] = (255, 255, 255, int(255 * (a ** 2.2)))
    out_dir = os.path.join(IMAGES, "particles")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "particle_soft.png")
    img.save(path, optimize=True)
    print("  images/particles/particle_soft.png")


def _rounded_gradient(size, top, bottom, radius):
    """کارت گرادیانی با گوشه گرد — پایه آیکون."""
    w, h = size
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        grad.putpixel((0, y), tuple(
            int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    grad = grad.resize((w, h))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, w - 1, h - 1], radius=radius, fill=255)
    icon = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    icon.paste(grad, (0, 0), mask)
    return icon


def _draw_wheel(draw, cx, cy, r, gem_names):
    """چرخ طلایی + جواهرات + نگین مرکز — هویت بصری بازی."""
    gold = (255, 193, 7)
    gold_dark = (217, 153, 5)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                 outline=gold, width=max(6, int(r * 0.12)))
    draw.ellipse([cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8],
                 outline=gold_dark, width=3)
    gr = r * 0.24
    for i, name in enumerate(gem_names):
        a = math.radians(i * 360.0 / len(gem_names) - 90)
        gx, gy = cx + r * 0.66 * math.cos(a), cy + r * 0.66 * math.sin(a)
        col = GEMS[name]
        draw.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=col)
        draw.ellipse([gx - gr * 0.35, gy - gr * 0.5,
                      gx - gr * 0.05, gy - gr * 0.2],
                     fill=(255, 255, 255))
    hub = r * 0.3
    draw.ellipse([cx - hub, cy - hub, cx + hub, cy + hub], fill=(33, 150, 243))
    draw.ellipse([cx - hub * 0.4, cy - hub * 0.62,
                  cx - hub * 0.05, cy - hub * 0.28], fill=(255, 255, 255))


def gen_app_icon():
    """آیکون ۵۱۲×۵۱۲ با پس‌زمینه شفاف (سند فاز ۴ — وظیفه ۱۱)."""
    size = 512
    icon = _rounded_gradient((size, size), (78, 150, 235), (18, 52, 110), 96)
    draw = ImageDraw.Draw(icon)
    cx, cy, r = size / 2, size / 2 + 26, size * 0.30
    _draw_wheel(draw, cx, cy, r, ("magenta", "blue", "orange", "green"))
    # تیر سبز از پایین
    ax, ay = cx, size * 0.905
    draw.polygon([(ax, ay - 58), (ax - 30, ay + 4), (ax + 30, ay + 4)],
                 fill=(46, 204, 80))
    draw.rectangle([ax - 9, ay, ax + 9, ay + 44], fill=(46, 204, 80))
    path = os.path.join(ICONS, "app_icon.png")
    icon.save(path, optimize=True)
    print("  icons/app_icon.png (512×512)")


def _load_fa_font(bold=True, px=120):
    """فونت فارسی Vazirmatn — Bold ترجیحاً (فاز ۴)."""
    from PIL import ImageFont
    name = "Vazirmatn-Bold.ttf" if bold else "Vazirmatn-Regular.ttf"
    path = os.path.join(FONTS, name)
    if not os.path.exists(path):
        path = os.path.join(FONTS, "Vazirmatn-Regular.ttf")
    return ImageFont.truetype(path, px)


def _shape(text):
    """شکل‌دهی فارسی برای رندر صحیح در PIL."""
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:  # noqa: BLE001
        return text


def gen_splash():
    """اسپلش ۱۰۸۰×۱۹۲۰ — لوگو + عنوان فارسی (سند فاز ۴ — وظیفه ۱۱)."""
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h))
    top, bottom = (86, 158, 240), (23, 62, 130)
    for y in range(h):
        t = y / (h - 1)
        img.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t)
                                   for i in range(3)))
    draw = ImageDraw.Draw(img, "RGBA")
    # موتیف حلقه‌های محو چرخ
    ghost = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ghost)
    _draw_wheel(gd, w / 2, h * 0.46, 300,
                ("magenta", "blue", "orange", "green", "purple", "yellow"))
    img.paste(Image.alpha_composite(
        img.convert("RGBA"), ghost.filter(ImageFilter.GaussianBlur(2))
    ).convert("RGB"), (0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    # عنوان طلایی + سایه
    font = _load_fa_font(bold=True, px=150)
    title = _shape("چرخ جواهرات")
    bbox = draw.textbbox((0, 0), title, font=font)
    tw = bbox[2] - bbox[0]
    tx, ty = (w - tw) / 2 - bbox[0], h * 0.76
    draw.text((tx + 6, ty + 8), title, font=font, fill=(0, 0, 0, 110))
    draw.text((tx, ty), title, font=font, fill=(255, 193, 7))
    # زیرنویس
    sub_font = _load_fa_font(bold=False, px=54)
    sub = _shape("بازی دقت و تمرکز")
    bbox = draw.textbbox((0, 0), sub, font=sub_font)
    sw = bbox[2] - bbox[0]
    draw.text(((w - sw) / 2 - bbox[0], ty + 210), sub, font=sub_font,
              fill=(255, 255, 255, 235))
    os.makedirs(ICONS, exist_ok=True)
    path = os.path.join(ICONS, "splash.png")
    img.save(path, optimize=True)
    print("  icons/splash.png (1080×1920)")


def main():
    os.makedirs(ICONS, exist_ok=True)
    gen_particle()
    gen_app_icon()
    gen_splash()
    print("OK — دارایی‌های گرافیکی فاز ۴ ساخته شد")


if __name__ == "__main__":
    sys.exit(main())
