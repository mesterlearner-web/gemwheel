# -*- coding: utf-8 -*-
"""منطق لیدربورد محلی — لایه خالص و مستقل از UI (فاز ۳ — وظیفه ۴).

نمایش ۱۰ امتیاز برتر + فیلتر همه/امروز/این هفته + مدال سه رتبه اول.
ثبت رکورد با StorageManager.add_score_entry انجام می‌شود (فاز ۲) و این
ماژول فقط «خواندن، فیلتر و قالب‌بندی» را عهده‌دار است تا بدون Kivy تست‌پذیر بماند.
"""

from datetime import date, datetime, timedelta

from src.config import LEADERBOARD_MAX_ENTRIES
from src.constants import (MEDAL_BRONZE_RGB, MEDAL_GOLD_RGB,
                           MEDAL_SILVER_RGB)
from src.storage import get_default_manager

# مدال سه رتبه اول (سند فاز ۳ — وظیفه ۴)
MEDAL_RGB_BY_RANK = {
    1: MEDAL_GOLD_RGB,    # طلا
    2: MEDAL_SILVER_RGB,  # نقره
    3: MEDAL_BRONZE_RGB,  # برنز
}

FILTER_ALL = "all"
FILTER_TODAY = "today"
FILTER_WEEK = "week"
FILTER_MODES = (FILTER_ALL, FILTER_TODAY, FILTER_WEEK)


def _parse_entry_date(entry):
    """تبدیل تاریخ رکورد به date — با همه قالب‌های iso (تاریخ یا تاریخ+زمان)."""
    raw = str(entry.get("date", ""))[:10]
    try:
        return date.fromisoformat(raw)
    except (TypeError, ValueError):
        return None


def filter_scores(board, mode=FILTER_ALL, today=None):
    """فیلتر رکوردها بر اساس بازه زمانی — تابع خالص (سند فاز ۳).

    mode:
        all   → همه رکوردها
        today → فقط امروز
        week  → ۷ روز اخیر (شامل امروز)
    رکوردهای با تاریخ خراب حذف نمی‌شوند مگر در فیلترهای زمانی.
    """
    today = today or date.today()
    if mode == FILTER_TODAY:
        return [e for e in board if _parse_entry_date(e) == today]
    if mode == FILTER_WEEK:
        limit = today - timedelta(days=6)
        return [e for e in board
                if (d := _parse_entry_date(e)) is not None and d >= limit]
    return list(board)


def get_top_scores(limit=LEADERBOARD_MAX_ENTRIES, mode=FILTER_ALL,
                   storage=None, today=None):
    """۱۰ (یا N) رکورد برتر فیلترشده — تک‌خطی برای صفحه لیدربورد."""
    storage = storage if storage is not None else get_default_manager()
    board = storage.load().get("leaderboard", [])
    rows = filter_scores(board, mode, today)
    rows.sort(key=lambda x: x.get("score", 0), reverse=True)
    return rows[:max(1, int(limit))]


def medal_rgb(rank):
    """رنگ مدال رتبه (۱..۳) یا None برای سایر رتبه‌ها."""
    return MEDAL_RGB_BY_RANK.get(int(rank))


def format_entry_date(entry):
    """قالب نمایش تاریخ رکورد — YYYY-MM-DD (سازگار با هر دو قالب ذخیره)."""
    return str(entry.get("date", ""))[:10]


def clear_scores(storage=None):
    """پاک کردن همه رکوردها — فقط پس از تأیید دو مرحله‌ای UI صدا زده می‌شود."""
    import logging
    storage = storage if storage is not None else get_default_manager()
    data = storage.load()
    data["leaderboard"] = []
    ok = storage.save(data)
    if ok:
        logging.getLogger(__name__).info("لیدربورد پاک شد")
    return ok
