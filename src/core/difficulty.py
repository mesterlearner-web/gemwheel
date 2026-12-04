# -*- coding: utf-8 -*-
"""منحنی سختی — تابع پیکربندی مرحله بر پایه جدول tier سند فاز ۲.

این ماژول کاملاً «داده‌محور و خالص» است: بدون Kivy، بدون وضعیت، بدون گیم‌پلی.
منبع واحد اعداد، ``DIFFICULTY_TIERS`` در constants.py است؛ این‌جا هیچ عدد
جادویی سختی تعریف نمی‌شود تا تنظیم تعادل بازی فقط با ویرایش جدول انجام شود.

جدول سند فاز ۲ (خلاصه):
    ۱–۲   : ۴ جواهر، ۴ رنگ، سرعت ۶۰، تحمل ۵.۰ — بدون معکوس
    ۳–۵   : ۵ جواهر، ۴ رنگ، سرعت ۸۰، تحمل ۴.۵ — بدون معکوس
    ۶–۹   : ۶ جواهر، ۵ رنگ، سرعت ۱۰۰، تحمل ۴.۰ — بدون معکوس
    ۱۰–۱۴ : ۶ جواهر، ۵ رنگ، سرعت ۱۲۰، تحمل ۴.۰ — معکوس هر ۱۰ ثانیه
    ۱۵–۱۹ : ۷ جواهر، ۶ رنگ، سرعت ۱۴۰، تحمل ۳.۵ — معکوس هر ۸ ثانیه
    ۲۰–۲۹ : ۷ جواهر، ۷ رنگ، سرعت ۱۶۰، تحمل ۳.۵ — معکوس هر ۷ ثانیه
    ۳۰+   : ۸ جواهر، ۸ رنگ، سرعت ۱۸۰+ (رشد آهسته تا سقف ۲۲۰)، تحمل ۳.۰ — هر ۶ ثانیه
    هر ۱۰ مرحله: مرحله ویژه (Boss) — حداکثر جواهر + پاداش دوبرابر

کلیدهای مستعار (num_colors / reversal_interval_s / speed_dps / tolerance_deg)
برای سازگاری با قراردادهای فاز ۰ و فاز ۱ حفظ شده‌اند.
"""

from src.constants import (
    BOSS_LEVEL_INTERVAL, BOSS_REWARD_MULTIPLIER, DIFFICULTY_TIERS,
    MAX_COLORS_COUNT, MAX_GEMS, MAX_ROTATION_SPEED,
    REVERSAL_WARNING_TIME, SPEED_INCREMENT_AFTER_30,
)

# ساختار هر ردیف جدول (فقط برای خوانایی indexها — PERFORMANCE: tuple ثابت)
_TIER_FROM, _TIER_TO, _TIER_GEMS, _TIER_COLORS, _TIER_SPEED, _TIER_TOL, \
    _TIER_REVERSAL, _TIER_INTERVAL, _TIER_PAR, _TIER_LIVES = range(10)


def _find_tier(level):
    """یافتن tier مربوط به یک مرحله — مراحل بیرون بازه به ۱ محدود می‌شوند."""
    for tier in DIFFICULTY_TIERS:
        tier_from, tier_to = tier[_TIER_FROM], tier[_TIER_TO]
        if level >= tier_from and (tier_to is None or level <= tier_to):
            return tier
    return DIFFICULTY_TIERS[0]  # فقط برای level < ۱ (قبلاً clamp شده)


def is_boss_level(level):
    """آیا این مرحله ویژه است؟ — هر ۱۰ مرحله (سند فاز ۲)."""
    return max(1, int(level)) % BOSS_LEVEL_INTERVAL == 0


def get_level_config(level):
    """پیکربندی کامل یک مرحله را برمی‌گرداند (سند فاز ۲ — وظیفه ۱).

    خروجی (dict):
        level                شماره مرحله
        num_gems             تعداد جواهر روی چرخ (۴ تا ۸)
        available_colors     تعداد رنگ فعال (۴ تا ۸) — نام سند فاز ۲
        rotation_speed       سرعت چرخش (درجه بر ثانیه؛ سقف MAX_ROTATION_SPEED)
        tolerance            حاشیه تحمل برخورد (درجه؛ کف MIN_TOLERANCE)
        lives                تعداد جان مرحله
        reversal_enabled     آیا معکوس‌شدن فعال است؟
        reversal_interval    فاصله زمانی معکوس‌شدن (ثانیه) یا None
        reversal_warning_time زمان هشدار قبل از معکوس‌شدن (ثانیه)
        target_time          زمان هدف برای ۳ ستاره (ثانیه)
        is_boss_level        مرحله ویژه هر ۱۰ مرحله؟
        reward_multiplier    ضریب پاداش (Boss = ۲)

    کلیدهای مستعار سازگاری:
        num_colors (= available_colors)          قرارداد فاز ۰/۱
        reversal_interval_s (= reversal_interval) قرارداد فاز ۰/۱
        speed_dps / tolerance_deg                قرارداد فاز ۰
    """
    level = max(1, int(level))
    tier = _find_tier(level)

    num_gems = tier[_TIER_GEMS]
    num_colors = tier[_TIER_COLORS]
    rotation_speed = tier[_TIER_SPEED]
    tolerance = tier[_TIER_TOL]
    reversal_enabled = tier[_TIER_REVERSAL]
    reversal_interval = tier[_TIER_INTERVAL] if reversal_enabled else None
    target_time = tier[_TIER_PAR]
    lives = tier[_TIER_LIVES]

    # ---- رشد آهسته پس از مرحله ۳۰ با سقف مطلق (هشدار ۴ سند فاز ۲) ----
    if level > 30:
        rotation_speed += (level - 30) * SPEED_INCREMENT_AFTER_30
    rotation_speed = min(rotation_speed, MAX_ROTATION_SPEED)

    # ---- مرحله ویژه (Boss): حداکثر جواهر + پاداش دوبرابر ----
    boss = is_boss_level(level)
    if boss:
        num_gems = MAX_GEMS
        num_colors = min(MAX_COLORS_COUNT, max(num_colors, num_gems - 3))

    return {
        "level": level,
        "num_gems": num_gems,
        "available_colors": num_colors,
        "rotation_speed": round(float(rotation_speed), 1),
        "tolerance": round(float(tolerance), 2),
        "lives": lives,
        "reversal_enabled": reversal_enabled,
        "reversal_interval": round(float(reversal_interval), 2) if reversal_enabled else None,
        "reversal_warning_time": REVERSAL_WARNING_TIME,
        "target_time": float(target_time),
        "is_boss_level": boss,
        "reward_multiplier": BOSS_REWARD_MULTIPLIER if boss else 1,
        # ---- مستعارهای سازگاری (فاز ۰/۱) ----
        "num_colors": num_colors,
        "reversal_interval_s": round(float(reversal_interval), 2) if reversal_enabled else None,
        "speed_dps": round(float(rotation_speed), 1),
        "tolerance_deg": round(float(tolerance), 2),
    }
