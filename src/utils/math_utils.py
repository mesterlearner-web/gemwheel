# -*- coding: utf-8 -*-
"""توابع کمکی مثلثاتی — محاسبات زاویه‌ای مشترک بین Wheel، Collision و widgets.

همه زاویه‌ها در کل پروژه «درجه» هستند (نه رادیان) و در بازه [0, 360) نرمال می‌شوند.
جهت مثبت = ساعتگرد در مختصات صفحه Kivy (y به بالا).
"""

import math


def normalize_angle(angle_deg):
    """نرمال‌سازی زاویه به بازه [0, 360).

    >>> normalize_angle(370.0)
    10.0
    >>> normalize_angle(-90.0)
    270.0
    """
    return float(angle_deg) % 360.0


def angular_difference(a_deg, b_deg):
    """کمترین فاصله زاویه‌ای بین دو زاویه — خروجی در بازه [0, 180].

    >>> angular_difference(10.0, 350.0)
    20.0
    >>> angular_difference(0.0, 180.0)
    180.0
    """
    diff = abs(normalize_angle(a_deg) - normalize_angle(b_deg)) % 360.0
    return min(diff, 360.0 - diff)


def atan2_deg(dy, dx):
    """atan2 بر حسب درجه در بازه [0, 360) — برای محاسبه زاویه برخورد.

    >>> round(atan2_deg(-1, 0), 1)   # رو به پایین صفحه
    270.0
    """
    return normalize_angle(math.degrees(math.atan2(dy, dx)))


def angle_difference(a_deg, b_deg):
    """کمترین فاصله زاویه‌ای — نام سند فاز ۱ (مستعار angular_difference).

    >>> angle_difference(10.0, 350.0)
    20.0
    """
    return angular_difference(a_deg, b_deg)


def polar_to_cartesian(center, radius, angle_deg):
    """تبدیل مختصات قطبی به کارتزین — موقعیت‌دهی جواهرات روی چرخ.

    مرکز صفحه مختصات Kivy گوشه پایین-چپ است و y به سمت بالا رشد می‌کند؛
    بنابراین زاویه ۹۰° = بالای مرکز و زاویه ۲۷۰° = پایین مرکز (نقطه برخورد تیر).

    >>> polar_to_cartesian((0.0, 0.0), 10.0, 90.0)
    (6.12..., 10.0)   # x = 10×cos(90°) ≈ 0
    """
    rad = math.radians(angle_deg)
    return (
        center[0] + radius * math.cos(rad),
        center[1] + radius * math.sin(rad),
    )
