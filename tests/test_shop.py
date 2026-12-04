# -*- coding: utf-8 -*-
"""تست‌های واحد فاز ۳ — فروشگاه، لیدربورد، داستان و هندسه کوررنگی.

همه ماژول‌های تست‌شده «خالص» هستند (بدون Kivy/KivyMD) تا در CI بدون
نمایشگر اجرا شوند — قرارداد معماری فاز ۰.
"""

import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from src.constants import SKINS, SKIN_CATEGORIES
from src.core import leaderboard as lb
from src.core.shop import (filter_skins, get_skin_catalog, purchase_skin,
                           equip_skin)


@pytest.fixture
def sm(tmp_path):
    """نمونه ایزوله StorageManager برای هر تست (قرارداد فاز ۰)."""
    from src.storage import StorageManager
    return StorageManager(data_dir=str(tmp_path))


# ---------------- فروشگاه ----------------
def test_catalog_per_spec():
    """کاتالوگ: ۱۰ اسکین (۵ تیر + ۵ چرخ) با قیمت‌های سند فاز ۳."""
    catalog = get_skin_catalog()
    assert len(catalog) == 10
    arrows = get_skin_catalog("arrow")
    wheels = get_skin_catalog("wheel")
    assert len(arrows) == 5 and len(wheels) == 5
    prices = {s["id"]: s["price"] for s in catalog}
    assert prices["arrow_classic"] == 0
    assert prices["arrow_fire"] == 200 and prices["arrow_ice"] == 200
    assert prices["arrow_gold"] == 500 and prices["arrow_galaxy"] == 1000
    assert prices["wheel_classic"] == 0
    assert prices["wheel_wood"] == 300 and prices["wheel_stone"] == 300
    assert prices["wheel_crystal"] == 800 and prices["wheel_royal"] == 1500
    for skin in catalog:
        assert skin["category"] in SKIN_CATEGORIES


def test_purchase_success_and_auto_equip(sm):
    """خرید موفق: سکه کم می‌شود، مالکیت ثبت و اسکین خودکار انتخاب می‌شود."""
    sm.add_coins(500)
    result = purchase_skin("arrow_fire", sm)
    assert result["success"] is True
    assert sm.get_coins() == 300
    assert "arrow_fire" in sm.get_owned_skins()
    data = sm.load()
    assert data["skins"]["equipped_arrow"] == "arrow_fire"


def test_purchase_duplicate_rejected(sm):
    """خرید تکراری: خطای امن، بدون تغییر موجودی (قرارداد سند فاز ۳)."""
    sm.add_coins(1000)
    assert purchase_skin("arrow_ice", sm)["success"] is True
    balance = sm.get_coins()
    result = purchase_skin("arrow_ice", sm)
    assert result["success"] is False
    assert sm.get_coins() == balance


def test_purchase_insufficient_coins(sm):
    """بودجه ناکافی: خرید انجام نمی‌شود و سکه دست‌نخورده می‌ماند."""
    sm.add_coins(100)
    result = purchase_skin("arrow_gold", sm)  # ۵۰۰ سکه
    assert result["success"] is False
    assert sm.get_coins() == 100
    assert "arrow_gold" not in sm.get_owned_skins()


def test_equip_requires_ownership(sm):
    """انتخاب اسکین بدون مالکیت ممنوع است."""
    assert equip_skin("wheel_royal", sm) is False
    sm.add_coins(2000)
    assert purchase_skin("wheel_royal", sm)["success"] is True
    assert equip_skin("wheel_royal", sm) is True


def test_filter_skins_modes(sm):
    """فیلتر همه/خریداری‌شده/قفل — تابع خالص UI فروشگاه."""
    items = get_skin_catalog()
    owned = {"arrow_classic", "wheel_classic", "arrow_fire"}
    assert len(filter_skins(items, "all", owned)) == 10
    assert {s["id"] for s in filter_skins(items, "owned", owned)} == owned
    locked = {s["id"] for s in filter_skins(items, "locked", owned)}
    assert "wheel_royal" in locked and "arrow_fire" not in locked


# ---------------- لیدربورد ----------------
def _entry(score, when, level=1):
    return {"score": score, "level": level, "date": when}


def test_leaderboard_top10_and_keep50(sm):
    """سقف نمایش ۱۰ و نگهداری ۵۰ — قرارداد سند فاز ۲/۳."""
    from src.config import LEADERBOARD_KEEP_ENTRIES, LEADERBOARD_MAX_ENTRIES
    for i in range(1, LEADERBOARD_KEEP_ENTRIES + 10):
        sm.add_score_entry(i * 10, level=1)
    top = lb.get_top_scores(limit=10, storage=sm)
    assert len(top) == LEADERBOARD_MAX_ENTRIES
    assert top[0]["score"] == max(i * 10 for i in range(1, LEADERBOARD_KEEP_ENTRIES + 10))


def test_leaderboard_filters(sm):
    """فیلتر همه/امروز/این هفته — تابع خالص سند فاز ۳ (وظیفه ۴)."""
    today = date.today()
    board = [
        _entry(100, today.isoformat()),
        _entry(200, (today - timedelta(days=1)).isoformat()),
        _entry(300, (today - timedelta(days=6)).isoformat()),
        _entry(400, (today - timedelta(days=10)).isoformat()),
    ]
    assert len(lb.filter_scores(board, "all", today)) == 4
    assert len(lb.filter_scores(board, "today", today)) == 1
    assert len(lb.filter_scores(board, "week", today)) == 3
    # رتبه‌بندی نزولی در get_top_scores
    data = sm.load()
    data["leaderboard"] = board
    sm.save(data)
    top = lb.get_top_scores(storage=sm, today=today)
    assert top[0]["score"] == 400


def test_medal_colors():
    """مدال سه رتبه اول — طلا/نقره/برنز (سند فاز ۳)."""
    assert lb.medal_rgb(1) is not None
    assert lb.medal_rgb(2) is not None
    assert lb.medal_rgb(3) is not None
    assert lb.medal_rgb(4) is None
    assert lb.medal_rgb(1) != lb.medal_rgb(2) != lb.medal_rgb(3)


def test_clear_leaderboard(sm):
    """پاک کردن لیدربورد (با تأیید UI — این‌جا فقط منطق)."""
    sm.add_score_entry(50, level=1)
    assert lb.clear_scores(storage=sm) is True
    assert lb.get_top_scores(storage=sm) == []


# ---------------- داستان مینیمال ----------------
def test_story_milestones():
    """نقاط عطف داستان هر ۱۰ مرحله — سند فاز ۳ (وظیفه ۷)."""
    from src.core.story import get_story
    s10 = get_story(10)
    assert s10["level"] == 10 and s10["title"] == "آغاز سفر"
    s45 = get_story(45)   # نزدیک‌ترین نقطه عطف پایین‌تر: ۴۰
    assert s45["level"] == 40 and s45["title"] == "معکوس"
    s99 = get_story(99)   # ۷۰+ → افسانه
    assert s99["level"] == 60 and s99["title"] == "افسانه"
    for story in (s10, s45, s99):
        assert story["text"] and story["image"].endswith(".png")


# ---------------- هندسه شکل‌های کوررنگی ----------------
def test_colorblind_shape_geometry():
    """هر ۸ شکل کوررنگی هندسه معتبر دارند — سند فاز ۳ (وظیفه ۸)."""
    from src.core.gem import Gem
    from src.constants import COLORBLIND_SHAPES
    for color_name, shape in COLORBLIND_SHAPES.items():
        geoms = Gem.shape_geometry(shape, 0.0, 0.0, 10.0)
        assert geoms, f"شکل {shape} برای {color_name} خالی است"
        for kind, data in geoms:
            assert kind in ("ring", "poly", "seg")
            if kind != "ring":
                # حداقل یک پاره‌خط کامل (۲ نقطه با ۲ مختصات)
                assert len(data) >= 2 and len(data[0]) == 2
    # شکل ناشناخته → خط (سقوط امن)
    assert Gem.shape_geometry("unknown", 0.0, 0.0, 10.0) == \
        [("seg", [(-9.0, -9.0), (9.0, 9.0)])]


def test_colorblind_shape_contrast():
    """کنتراست شکل: روی رنگ روشن مشکی، روی تیره سفید (سند فاز ۳)."""
    from src.core.gem import Gem
    dark = Gem("magenta", 0.0)      # سرخابی — تیره → سفید
    light = Gem("yellow", 0.0)      # زرد — روشن → مشکی
    assert dark.shape_rgba()[0] > 0.9    # سفید
    assert light.shape_rgba()[0] < 0.2   # مشکی
