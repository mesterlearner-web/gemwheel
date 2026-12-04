# -*- coding: utf-8 -*-
"""تست‌های تشخیص برخورد — ریاضیات (فاز ۰) + برخورد کامل (فاز ۱).

پوشش:
    * ریاضیات زاویه (فاز ۰ — بدون تغییر)
    * check_collision — قرارداد سند فاز ۱: (gem, is_match)
    * CollisionDetector.check_hit — قرارداد فاز ۰: چهارحالته
"""

import pytest

from src.constants import HIT_ANGLE_DEG
from src.core.collision import (CollisionDetector, HIT_DEAD_ZONE, HIT_MATCH,
                                HIT_NO_HIT, HIT_WRONG_COLOR, check_collision,
                                nearest_gem)
from src.core.gem import Gem
from src.core.wheel import Wheel
from src.utils.math_utils import angular_difference, atan2_deg, normalize_angle


# ---------------- فاز ۰: ریاضیات زاویه ----------------

def test_normalize_angle():
    assert normalize_angle(370.0) == pytest.approx(10.0)
    assert normalize_angle(-90.0) == pytest.approx(270.0)
    assert normalize_angle(720.0) == pytest.approx(0.0)


def test_angular_difference_symmetry():
    """فاصله زاویه‌ای متقارن است: d(a,b) == d(b,a)."""
    assert angular_difference(10.0, 350.0) == pytest.approx(20.0)
    assert angular_difference(350.0, 10.0) == pytest.approx(20.0)


def test_angular_difference_opposite():
    """دو زاویه مقابل = ۱۸۰ درجه."""
    assert angular_difference(0.0, 180.0) == pytest.approx(180.0)


def test_hit_angle_is_bottom_of_wheel():
    """زاویه برخورد تیر باید ۲۷۰ درجه (پایین چرخ) باشد."""
    assert HIT_ANGLE_DEG == 270.0
    # atan2 رو به پایین صفحه (dy منفی) باید ۲۷۰ بدهد
    assert atan2_deg(-1, 0) == pytest.approx(270.0)


# ---------------- ابزار تست ----------------

COLORS = ("magenta", "blue", "purple", "green",
          "black", "orange", "yellow", "light_green")


def make_wheel(num_gems=4, speed=60.0, wheel_angle=0.0):
    """چرخ استاندارد تست: جواهرات مساوی روی ۰/۹۰/۱۸۰/۲۷۰ و ..."""
    wheel = Wheel(center=(0.0, 0.0), radius=100.0,
                  rotation_speed=speed, num_slots=num_gems)
    for i in range(num_gems):
        wheel.add_gem(Gem(color_name=COLORS[i],
                          base_angle=i * (360.0 / num_gems),
                          slot_index=i))
    wheel.current_angle = wheel_angle
    return wheel


# ---------------- check_collision — قرارداد سند فاز ۱ ----------------

def test_check_collision_exact_hit():
    """تیر دقیقاً روی زاویه جواهر → برخورد."""
    gem, hit = check_collision(270.0, make_wheel().gems, 0.0, tolerance=5.0)
    assert hit is True
    assert gem.base_angle == pytest.approx(270.0)


def test_check_collision_within_tolerance():
    """تیر داخل حاشیه تحمل → برخورد (حاشیه تحمل از خطای ناعادلانه جلوگیری می‌کند)."""
    gem, hit = check_collision(274.0, make_wheel().gems, 0.0, tolerance=5.0)
    assert hit is True
    assert gem.base_angle == pytest.approx(270.0)


def test_check_collision_outside_tolerance():
    """تیر بیرون از حاشیه تحمل → بدون برخورد: (None, False)."""
    assert check_collision(280.0, make_wheel().gems, 0.0, tolerance=5.0) == (None, False)


def test_check_collision_wraparound():
    """عبور از مرز ۳۶۰/۰: جواهر ۳۵۹ و تیر ۱ — اختلاف واقعی ۲ درجه."""
    wheel = Wheel(center=(0, 0), radius=100.0, num_slots=4)
    wheel.add_gem(Gem("blue", 359.0))
    gem, hit = check_collision(1.0, wheel.gems, 0.0, tolerance=5.0)
    assert hit is True
    assert gem.color_name == "blue"


def test_check_collision_respects_wheel_rotation():
    """چرخش چرخ زاویه جهانی جواهر را جابه‌جا می‌کند (۲۷۰ + ۳۰ = ۳۰۰)."""
    wheel = make_wheel(wheel_angle=30.0)
    gem, hit = check_collision(300.0, wheel.gems, 30.0, tolerance=5.0)
    assert hit is True
    assert gem.base_angle == pytest.approx(270.0)


def test_check_collision_color_match():
    """با arrow_color: هم‌رنگ → is_match=True؛ ناهم‌رنگ → False."""
    gems = make_wheel().gems          # جواهر ۲۷۰ = چهارمین رنگ = سبز
    _, hit = check_collision(270.0, gems, 0.0, tolerance=5.0, arrow_color="green")
    assert hit is True
    _, miss = check_collision(270.0, gems, 0.0, tolerance=5.0, arrow_color="blue")
    assert miss is False


def test_check_collision_edge_forgiveness():
    """لبه بصری جواهر: نیم‌قوس ۸° + تحمل ۵° → فاصله ۱۱° هم هدف است (عادلانگی)."""
    gem, hit = check_collision(281.0, make_wheel().gems, 0.0,
                               tolerance=5.0, gem_half_width=8.0)
    assert hit is True
    assert gem.base_angle == pytest.approx(270.0)


def test_check_collision_skips_inactive():
    """جواهرات شکسته از بررسی خارج می‌شوند (بهینه‌سازی سند فاز ۱)."""
    wheel = make_wheel()
    wheel.get_gem_at_angle(270.0).shatter()
    assert check_collision(270.0, wheel.gems, 0.0, tolerance=5.0) == (None, False)


def test_check_collision_nearest_gem_wins():
    """دو جواهر داخل تحمل → نزدیک‌ترین انتخاب می‌شود (فاصله ۳ در برابر ۴)."""
    wheel = Wheel(center=(0, 0), radius=100.0, num_slots=8)
    wheel.add_gem(Gem("magenta", 268.0))
    wheel.add_gem(Gem("blue", 275.0))
    gem, hit = check_collision(272.0, wheel.gems, 0.0, tolerance=5.0)
    assert hit is True
    assert gem.color_name == "blue"


def test_nearest_gem_returns_min_gap():
    gem, gap = nearest_gem(275.0, make_wheel().gems, 0.0)
    assert gem.base_angle == pytest.approx(270.0)
    assert gap == pytest.approx(5.0)


# ---------------- CollisionDetector.check_hit — قرارداد فاز ۰ ----------------

def test_match_returns_match():
    """رنگ یکسان داخل قوس → HIT_MATCH."""
    wheel = make_wheel()
    outcome, gem = CollisionDetector().check_hit(wheel, arrow_color_name="green")
    assert outcome == HIT_MATCH
    assert gem.base_angle == pytest.approx(270.0)


def test_wrong_color_returns_wrong():
    """رنگ متفاوت داخل قوس → HIT_WRONG_COLOR."""
    wheel = make_wheel()
    outcome, gem = CollisionDetector().check_hit(wheel, arrow_color_name="magenta")
    assert outcome == HIT_WRONG_COLOR
    assert gem.base_angle == pytest.approx(270.0)


def test_near_separator_returns_dead_zone():
    """نزدیک خطوط طلایی (فاصله ≈ نیم‌قوس بخش) → HIT_DEAD_ZONE بدون جریمه."""
    wheel = make_wheel()   # تیر در ۲۲۵: فاصله ۴۵ از دو جواهر مجاور
    outcome, gem = CollisionDetector().check_hit(
        wheel, arrow_color_name="green", hit_angle_deg=225.0)
    assert outcome == HIT_DEAD_ZONE
    assert gem is not None


def test_no_hit_when_shooting_empty_sector():
    """شلیک به فضای خالی (جواهرات مجاور شکسته و دور) → HIT_NO_HIT."""
    wheel = make_wheel()
    for gem in [g for g in wheel.gems if g.base_angle in (180.0, 270.0)]:
        gem.shatter()
    outcome, _ = CollisionDetector().check_hit(wheel, arrow_color_name="green")
    assert outcome == HIT_NO_HIT


def test_detector_uses_custom_tolerance():
    """حاشیه تحمل مرز ناحیه مرده را جابه‌جا می‌کند (فاصله ۴۳.۵ درجه)."""
    wheel = make_wheel()
    loose = CollisionDetector(tolerance_deg=6.0)
    strict = CollisionDetector(tolerance_deg=1.0)
    outcome_loose, _ = loose.check_hit(wheel, "green", hit_angle_deg=223.5)  # فاصله ۴۳.۵ از جواهر ۱۸۰
    outcome_strict, _ = strict.check_hit(wheel, "green", hit_angle_deg=223.5)
    assert outcome_loose == HIT_DEAD_ZONE    # ۳۹ < ۴۳.۵ ≤ ۴۵+۶
    assert outcome_strict == HIT_WRONG_COLOR # ۴۳.۵ ≤ ۴۵−۱
