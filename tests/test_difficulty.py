# -*- coding: utf-8 -*-
"""تست‌های منحنی سختی — جدول tier سند فاز ۲ (وظیفه ۱)."""

import pytest

from src.constants import (DIFFICULTY_TIERS, MAX_COLORS_COUNT, MAX_GEMS,
                           MAX_ROTATION_SPEED, MIN_TOLERANCE)
from src.core.difficulty import get_level_config, is_boss_level


# ---------------- مراحل شاخص جدول سند فاز ۲ ----------------

def test_level_1_defaults():
    """مرحله ۱: ۴ جواهر، ۴ رنگ، سرعت ۶۰، تحمل ۵.۰، بدون معکوس (سند فاز ۲)."""
    cfg = get_level_config(1)
    assert cfg["num_gems"] == 4
    assert cfg["available_colors"] == 4
    assert cfg["rotation_speed"] == pytest.approx(60.0)
    assert cfg["tolerance"] == pytest.approx(5.0)
    assert cfg["reversal_enabled"] is False
    assert cfg["reversal_interval"] is None
    assert cfg["lives"] == 3
    assert cfg["is_boss_level"] is False
    assert cfg["target_time"] == pytest.approx(12.0)
    # کلیدهای مستعار فاز ۰ حفظ شده‌اند
    assert cfg["speed_dps"] == cfg["rotation_speed"]
    assert cfg["tolerance_deg"] == cfg["tolerance"]
    assert cfg["num_colors"] == cfg["available_colors"]


def test_tier_boundaries():
    """مرزهای tier دقیقاً مطابق جدول سند فاز ۲."""
    # tier 2 (۳–۵): ۵ جواهر، سرعت ۸۰، تحمل ۴.۵
    cfg3 = get_level_config(3)
    assert (cfg3["num_gems"], cfg3["available_colors"]) == (5, 4)
    assert cfg3["rotation_speed"] == pytest.approx(80.0)
    assert cfg3["tolerance"] == pytest.approx(4.5)
    assert get_level_config(5)["rotation_speed"] == pytest.approx(80.0)
    # tier 3 (۶–۹): ۶ جواهر، ۵ رنگ، سرعت ۱۰۰، تحمل ۴.۰
    cfg6 = get_level_config(6)
    assert (cfg6["num_gems"], cfg6["available_colors"]) == (6, 5)
    assert cfg6["rotation_speed"] == pytest.approx(100.0)
    assert cfg6["tolerance"] == pytest.approx(4.0)
    assert get_level_config(9)["reversal_enabled"] is False
    # tier 4 (۱۰–۱۴): سرعت ۱۲۰ + معکوس هر ۱۰ ثانیه
    cfg10 = get_level_config(10)
    assert cfg10["rotation_speed"] == pytest.approx(120.0)
    assert cfg10["reversal_enabled"] is True
    assert cfg10["reversal_interval"] == pytest.approx(10.0)
    assert cfg10["reversal_warning_time"] == pytest.approx(1.5)
    assert get_level_config(14)["reversal_interval"] == pytest.approx(10.0)
    # tier 5 (۱۵–۱۹): ۷ جواهر، ۶ رنگ، سرعت ۱۴۰، معکوس هر ۸ ثانیه
    cfg15 = get_level_config(15)
    assert (cfg15["num_gems"], cfg15["available_colors"]) == (7, 6)
    assert cfg15["rotation_speed"] == pytest.approx(140.0)
    assert cfg15["tolerance"] == pytest.approx(3.5)
    assert cfg15["reversal_interval"] == pytest.approx(8.0)
    # tier 6 (۲۰–۲۹): ۷ رنگ، سرعت ۱۶۰، معکوس هر ۷ ثانیه — مرحله ۲۰ خودش Boss است
    cfg21 = get_level_config(21)   # اولین مرحله غیر-Boss این tier
    assert (cfg21["num_gems"], cfg21["available_colors"]) == (7, 7)
    assert cfg21["rotation_speed"] == pytest.approx(160.0)
    assert cfg21["reversal_interval"] == pytest.approx(7.0)
    assert get_level_config(29)["rotation_speed"] == pytest.approx(160.0)
    # tier 7 (۳۰+): ۸ جواهر، ۸ رنگ، سرعت ۱۸۰، تحمل کف ۳.۰، معکوس هر ۶ ثانیه
    cfg30 = get_level_config(30)
    assert (cfg30["num_gems"], cfg30["available_colors"]) == (8, 8)
    assert cfg30["rotation_speed"] == pytest.approx(180.0)
    assert cfg30["tolerance"] == pytest.approx(3.0)
    assert cfg30["reversal_interval"] == pytest.approx(6.0)


def test_speed_growth_after_30_is_slow_and_capped():
    """پس از مرحله ۳۰ رشد آهسته (۲°/s) و سقف مطلق ۲۲۰ (هشدار ۴ سند فاز ۲)."""
    assert get_level_config(31)["rotation_speed"] == pytest.approx(182.0)
    assert get_level_config(40)["rotation_speed"] == pytest.approx(200.0)
    assert get_level_config(100)["rotation_speed"] == pytest.approx(
        MAX_ROTATION_SPEED)
    assert get_level_config(1000)["rotation_speed"] <= MAX_ROTATION_SPEED


def test_tolerance_never_below_floor():
    """حاشیه تحمل هرگز زیر ۳ درجه نمی‌رود — خط قرمز عدالت بازی."""
    for lv in (25, 30, 50, 200):
        assert get_level_config(lv)["tolerance"] >= MIN_TOLERANCE


def test_boss_levels_every_ten():
    """هر ۱۰ مرحله مرحله ویژه: حداکثر جواهر + پاداش دوبرابر (سند فاز ۲)."""
    for lv in (10, 20, 30, 100):
        cfg = get_level_config(lv)
        assert cfg["is_boss_level"] is True
        assert cfg["num_gems"] == MAX_GEMS
        assert cfg["reward_multiplier"] == 2
        assert is_boss_level(lv)
    for lv in (9, 11, 19, 21, 99):
        assert get_level_config(lv)["is_boss_level"] is False
        assert get_level_config(lv)["reward_multiplier"] == 1


def test_boss_colors_stay_within_budget():
    """رنگ فعال Boss هرگز بیش از سقف ۸ و کمتر از حد مجاز نیست."""
    cfg10 = get_level_config(10)  # tier ۵ رنگ → Boss
    assert cfg10["num_gems"] == 8
    assert 1 <= cfg10["available_colors"] <= MAX_COLORS_COUNT
    assert cfg10["available_colors"] <= cfg10["num_gems"]


def test_target_time_is_monotonic():
    """زمان هدف ۳ ستاره با بالا رفتن مرحله کم نمی‌شود (سختی منصفانه)."""
    targets = [get_level_config(lv)["target_time"] for lv in range(1, 61)]
    assert targets == sorted(targets)
    assert all(t > 0 for t in targets)


def test_bounds_over_200_levels():
    """در ۲۰۰ مرحله: همه مقادیر در محدوده مجاز بمانند."""
    for lv in range(1, 201):
        cfg = get_level_config(lv)
        assert 4 <= cfg["num_gems"] <= MAX_GEMS, f"gems در مرحله {lv}"
        assert 4 <= cfg["available_colors"] <= MAX_COLORS_COUNT, \
            f"colors در مرحله {lv}"
        assert cfg["available_colors"] <= cfg["num_gems"], \
            f"رنگ بیش از جواهر در مرحله {lv}"
        assert MIN_TOLERANCE <= cfg["tolerance"] <= 5.0, f"تحمل در مرحله {lv}"
        assert cfg["rotation_speed"] > 0, f"سرعت در مرحله {lv}"
        assert cfg["rotation_speed"] <= MAX_ROTATION_SPEED, \
            f"سقف سرعت در مرحله {lv}"
        assert cfg["target_time"] > 0
        if cfg["reversal_enabled"]:
            assert cfg["reversal_interval"] >= 4.0, f"بازه معکوس مرحله {lv}"


def test_tier_speed_monotonic_ignoring_boss():
    """سرعت پایه هرگز کم نمی‌شود — Boss فقط تعداد جواهر را تغییر می‌دهد."""
    speeds = [get_level_config(lv)["rotation_speed"] for lv in range(1, 101)]
    assert speeds == sorted(speeds)


def test_invalid_level_clamped_to_one():
    """مرحله صفر یا منفی به مرحله ۱ محدود می‌شود."""
    assert get_level_config(0) == get_level_config(1)
    assert get_level_config(-5) == get_level_config(1)


def test_tier_table_covers_all_levels():
    """جدول tier باید ۱ تا بی‌نهایت را بدون فاصله پوشش دهد."""
    covered = 0
    for tier in DIFFICULTY_TIERS:
        tier_from, tier_to = tier[0], tier[1]
        assert tier_from == covered + 1, "gap در جدول سختی"
        if tier_to is None:
            covered = float("inf")
        else:
            assert tier_to >= tier_from
            covered = tier_to
    assert covered == float("inf"), "جدول باید تا بی‌نهایت ادامه یابد"
