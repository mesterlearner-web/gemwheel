# -*- coding: utf-8 -*-
"""تشخیص برخورد زاویه‌ای — قلب فاز ۱ (دقیق، عادلانه، بهینه).

دو لایه API در این ماژول:
    ۱) check_collision(...) — قرارداد سند فاز ۱: خروجی (gem, is_match)
       مدل «تحمل نقطه‌ای»: برخورد یعنی فاصله زاویه‌ای تیر تا جواهر
       ≤ tolerance (+ نیم‌قوس بصری جواهر برای بخشش لبه‌ها).
    ۲) CollisionDetector.check_hit(...) — قرارداد فاز ۰: خروجی (outcome, gem)
       مدل «بخشی»: قوس هر بخش متعلق به جواهر آن است؛ نوار باریک اطراف
       خطوط طلایی «ناحیه مرده» = بدون جریمه (شانس دوباره — عادلانگی).

ریاضیات (مستند طراحی — GDD بخش ۴):
    زاویه جهانی جواهر  = gem.base_angle + wheel_angle          (۰..۳۶۰)
    زاویه برخورد تیر   = ۲۷۰° (نقطه پایین چرخ — ثابت HIT_ANGLE_DEG)
    اختلاف             = angular_difference(برخورد، جهانی) ∈ [۰, ۱۸۰]

نکته حیاتی — حاشیه تحمل (Tolerance Margin):
    بدون این حاشیه، بازی به‌شدت ناعادلانه می‌شود؛ تیری که به لبه جواهر یا
    خطوط طلایی می‌خورد نباید خطا شمرده شود. مقادیر از constants.py خوانده
    می‌شوند و با بالارفتن مرحله کم می‌شوند (منحنی سختی).

بهینه‌سازی:
    - فقط جواهرات فعال بررسی می‌شوند (brokenها از loop خارج می‌شوند)
    - نزدیک‌ترین جواهر با یک پاس محاسبه می‌شود؛ در فاز ۲ (تا ۸ جواهر)
      در صورت نیاز می‌توان از ایندکس زاویه‌ای (bucket) استفاده کرد.
"""

import logging

from src.constants import HIT_ANGLE_DEG, TOLERANCE_MARGIN_DEG
from src.core.gem import Gem  # noqa: F401 — فقط برای مستندسازی نوع
from src.utils.math_utils import angular_difference

log = logging.getLogger(__name__)

# مقادیر خروجی check_hit — قرارداد ثابت بین core و gameplay
HIT_MATCH = "match"              # رنگ درست → جواهر می‌شکند
HIT_WRONG_COLOR = "wrong_color"  # رنگ اشتباه → از دست دادن جان
HIT_DEAD_ZONE = "dead_zone"      # نزدیک خط طلایی → بدون جریمه (شانس دوباره)
HIT_NO_HIT = "no_hit"            # شلیک به فضای خالی → مثل رنگ اشتباه جریمه می‌شود


def nearest_gem(arrow_angle, gems, wheel_angle):
    """نزدیک‌ترین جواهر فعال به زاویه تیر.

    Returns:
        (gem, gap) — اگر جواهر فعالی نباشد: (None, 180.0)
    """
    best, best_gap = None, None
    for gem in gems:
        if not gem.is_active:  # بهینه‌سازی: فقط جواهرات فعال
            continue
        gap = angular_difference(gem.get_current_angle(wheel_angle), arrow_angle)
        if best_gap is None or gap < best_gap:
            best, best_gap = gem, gap
    if best is None:
        return None, 180.0
    return best, best_gap


def check_collision(arrow_angle, gems, wheel_angle, tolerance=TOLERANCE_MARGIN_DEG,
                    arrow_color=None, gem_half_width=0.0):
    """بررسی برخورد تیر با جواهرات — قرارداد سند فاز ۱.

    Args:
        arrow_angle: زاویه تیر نسبت به مرکز چرخ — شلیک رو به بالا = ۲۷۰°
        gems: لیست جواهرات فعال روی چرخ
        wheel_angle: زاویه فعلی چرخ
        tolerance: حاشیه تحمل (درجه) — پیش‌فرض از constants.py
        arrow_color: رنگ تیر؛ اگر داده شود is_match تطبیق رنگ را هم انجام می‌دهد
        gem_half_width: نیم‌قوس بصری جواهر (درجه) — لبه جواهر هم «هدف» حساب
            می‌شود تا برخورد با لبه ناعادلانه خطا شمرده نشود

    Returns:
        (gem, is_match) — هیچ جواهری در محدوده نبود: (None, False)
    """
    gem, gap = nearest_gem(arrow_angle, gems, wheel_angle)
    if gem is None or gap > tolerance + max(0.0, gem_half_width):
        return None, False
    if arrow_color is None:
        return gem, True  # فقط برخورد هندسی — تطبیق رنگ با مصرف‌کننده
    return gem, gem.color_name == arrow_color


class CollisionDetector:
    """تشخیص برخورد با مدل بخشی — خروجی چهارحالته (قرارداد فاز ۰)."""

    def __init__(self, tolerance_deg=TOLERANCE_MARGIN_DEG):
        self.tolerance_deg = float(tolerance_deg)

    def check_hit(self, wheel, arrow_color_name, hit_angle_deg=HIT_ANGLE_DEG):
        """نتیجه برخورد تیر با چرخ — مدل قوس بخش + ناحیه مرده.

        آستانه‌ها برای چرخِ N بخشی (نیم‌قوس بخش = ۱۸۰/N درجه):
            gap ≤ نیم‌قوس − tol  → داخل قوس جواهر: MATCH (هم‌رنگ) / WRONG_COLOR
            gap ≤ نیم‌قوس + tol  → نزدیک خط طلایی: DEAD_ZONE (بدون جریمه)
            بیشتر از آن         → NO_HIT (شلیک به فضای خالی — جریمه دارد)

        Returns:
            (outcome, gem) — gem فقط در MATCH/WRONG_COLOR/DEAD_ZONE معتبر است.
        """
        half_slot = 180.0 / wheel.num_slots
        gem, gap = nearest_gem(hit_angle_deg, wheel.gems, wheel.current_angle)
        if gem is None:
            return HIT_NO_HIT, None
        if gap <= half_slot - self.tolerance_deg:
            outcome = HIT_MATCH if gem.color_name == arrow_color_name else HIT_WRONG_COLOR
            return outcome, gem
        if gap <= half_slot + self.tolerance_deg:
            return HIT_DEAD_ZONE, gem
        return HIT_NO_HIT, None
