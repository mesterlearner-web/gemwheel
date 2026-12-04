# -*- coding: utf-8 -*-
"""مدیریت رنگ‌ها و پشتیبانی حالت کوررنگی — توابع خالص (بدون Kivy)."""

from src.constants import COLORBLIND_SHAPES, GEM_COLORS


def hex_to_rgb01(hex_color):
    """تبدیل '#RRGGBB' به تاپل (r, g, b) در بازه ۰..۱ برای Kivy.

    >>> hex_to_rgb01("#FFC107")
    (1.0, 0.757, 0.027)
    """
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (round(r, 3), round(g, 3), round(b, 3))


def get_gem_rgb01(color_name):
    """رنگ Kivy یک جواهر را برمی‌گرداند."""
    return GEM_COLORS[color_name]["rgb01"]


def get_gem_hex(color_name):
    """کد hex یک رنگ جواهر (برای اسناد/تولید اسپرایت)."""
    return GEM_COLORS[color_name]["hex"]


def get_colorblind_shape(color_name):
    """شکل بصری معادل هر رنگ در حالت کوررنگی (دایره، مربع، مثلث، ...)."""
    return COLORBLIND_SHAPES[color_name]
