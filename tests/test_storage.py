# -*- coding: utf-8 -*-
"""تست‌های ذخیره‌سازی — پیاده‌سازی کامل فاز ۲ (اتمیک، migration، API سند)."""

import json
import os

import pytest

from src.config import (LEADERBOARD_KEEP_ENTRIES, LEADERBOARD_MAX_ENTRIES,
                        SAVE_KEY_CURRENT_LEVEL, SAVE_KEY_LEVEL_STARS,
                        SAVE_SCHEMA_VERSION, SETTING_COLORBLIND,
                        SETTING_SOUND)
from src.constants import DEFAULT_OWNED_SKINS
from src.storage import (StorageManager, DEFAULT_SAVE, _migrate, load_data,
                         save_data)


@pytest.fixture
def sm(tmp_path):
    """نمونه ایزوله StorageManager برای هر تست — بدون آلودگی data/ پروژه."""
    return StorageManager(data_dir=str(tmp_path))


# ---------------- بخش فعال فاز ۰ ----------------

def test_storage_manager_paths(sm):
    """مسیر فایل ذخیره باید در پوشه داده و با نام استاندارد باشد."""
    assert sm.save_path.endswith("save.json")
    assert os.path.isabs(sm.save_path)


def test_default_save_schema():
    """ساختار پیش‌فرض باید کلیدهای قراردادی سند فاز ۲ را داشته باشد."""
    for key in ("version", "player", "progress", "daily", "rewards",
                "skins", "settings", "leaderboard"):
        assert key in DEFAULT_SAVE, f"کلید {key} در DEFAULT_SAVE نیست"
    assert DEFAULT_SAVE["version"] == SAVE_SCHEMA_VERSION
    for key in ("coins", "current_level", "highest_level", "total_stars",
                "extra_lives"):
        assert key in DEFAULT_SAVE["player"]
    assert len(DEFAULT_SAVE["settings"]) >= 4


def test_custom_data_dir():
    """امکان تزریق مسیر امن user_data_dir در اندروید (نیازمندی پرامپت مادر)."""
    sm = StorageManager(data_dir="/tmp/gw_test")
    assert sm.save_path == os.path.join("/tmp/gw_test", "save.json")


# ---------------- بخش فاز ۲: عملیات JSON (سند — وظیفه ۳) ----------------

def test_save_and_load_roundtrip(sm):
    """داده ذخیره‌شده باید دقیقاً و بدون تغییر بازیابی شود."""
    data = sm.load()
    data["player"]["coins"] = 123
    data["progress"]["level_stars"]["3"] = 2
    assert sm.save(data) is True

    loaded = sm.load()
    assert loaded["player"]["coins"] == 123
    assert loaded["progress"]["level_stars"]["3"] == 2


def test_load_missing_file_returns_default(sm):
    """نبود فایل ذخیره → ساختار پیش‌فرض (بدون کرش)."""
    assert sm.load() == DEFAULT_SAVE


def test_load_corrupt_file_returns_default(sm, tmp_path):
    """فایل خراب → ساختار پیش‌فرض + بازی ادامه می‌یابد (هشدار ۱ سند فاز ۲)."""
    with open(sm.save_path, "w", encoding="utf-8") as fh:
        fh.write("{این JSON نیست !!!")
    data = sm.load()
    assert data["player"]["coins"] == 0
    assert data["version"] == SAVE_SCHEMA_VERSION


def test_atomic_save_leaves_no_tmp_file(sm):
    """ذخیره اتمیک: فایل tmp پس از موفقیت حذف و فایل اصلی جایگزین می‌شود."""
    sm.save(sm.load())
    assert not os.path.exists(sm.save_path + ".tmp")
    assert os.path.exists(sm.save_path)


def test_leaderboard_max_ten_entries(sm):
    """لیدربورد ۱۰ ردیف برتر برمی‌گرداند و سقف نگهداری ۵۰ را رعایت می‌کند."""
    assert LEADERBOARD_MAX_ENTRIES == 10
    for i in range(1, LEADERBOARD_KEEP_ENTRIES + 15):
        sm.add_score_entry(i * 10, level=i % 5 + 1)
    top = sm.get_top_scores(10)
    assert len(top) == 10
    assert top[0]["score"] == max((i * 10) for i in range(1, LEADERBOARD_KEEP_ENTRIES + 15))
    # سقف نگهداری: بیش از KEEP در فایل نمانده باشد
    board = sm.load()["leaderboard"]
    assert len(board) <= LEADERBOARD_KEEP_ENTRIES


# ---------------- API دامنه سند فاز ۲ ----------------

def test_coins_add_and_clamp(sm):
    """add_coins جمع/خرج می‌کند و موجودی هرگز منفی نمی‌شود."""
    assert sm.get_coins() == 0
    sm.add_coins(100)
    assert sm.get_coins() == 100
    sm.add_coins(-30)
    assert sm.get_coins() == 70
    sm.add_coins(-999)
    assert sm.get_coins() == 0


def test_current_level_and_highest(sm):
    """ثبت مرحله جاری + بالاترین مرحله رسیده."""
    assert sm.get_current_level() == 1
    sm.set_current_level(5)
    assert sm.get_current_level() == 5
    assert sm.load()["player"]["highest_level"] == 5
    sm.set_current_level(3)  # عقب‌گرد مرحله، رکورد می‌ماند
    assert sm.get_current_level() == 3
    assert sm.load()["player"]["highest_level"] == 5


def test_level_stars_best_only(sm):
    """محافظت از بهترین ستاره: رکورد ضعیف‌تر بازنویسی نمی‌شود (هشدار ۵)."""
    assert sm.get_level_stars(1) == 0
    assert sm.set_level_stars(1, 2) == 2
    assert sm.set_level_stars(1, 1) == 2   # ضعیف‌تر → رکورد می‌ماند
    assert sm.set_level_stars(1, 3) == 3   # بهتر → به‌روز می‌شود
    assert sm.get_level_stars(1) == 3


def test_total_stars_recomputed(sm):
    """مجموع ستاره‌ها همیشه با رکورد مراحل همگام می‌ماند."""
    sm.set_level_stars(1, 3)
    sm.set_level_stars(2, 2)
    assert sm.get_total_stars() == 5
    sm.set_level_stars(1, 1)  # بازنویسی نمی‌شود
    assert sm.get_total_stars() == 5


def test_best_score_update(sm):
    """بهترین امتیاز فقط با امتیاز بهتر به‌روز می‌شود."""
    assert sm.update_best_score(1, 100) is True
    assert sm.get_best_score(1) == 100
    assert sm.update_best_score(1, 80) is False
    assert sm.get_best_score(1) == 100
    assert sm.update_best_score(1, 150) is True
    assert sm.get_best_score(1) == 150


def test_extra_lives(sm):
    """جان‌های ذخیره‌شده (صندوق/استریک) ذخیره و بازیابی می‌شوند."""
    sm.set_extra_lives(2)
    assert sm.get_extra_lives() == 2
    sm.set_extra_lives(-3)
    assert sm.get_extra_lives() == 0


def test_settings_update_persists(sm):
    """هر تغییر تنظیم بلافاصله در JSON ذخیره می‌شود (هشدار ۷ سند فاز ۳)."""
    assert sm.get_settings()[SETTING_SOUND] is True
    sm.update_setting(SETTING_SOUND, False)
    sm.update_setting(SETTING_COLORBLIND, True)
    reloaded = StorageManager(data_dir=sm.data_dir).get_settings()
    assert reloaded[SETTING_SOUND] is False
    assert reloaded[SETTING_COLORBLIND] is True


def test_owned_skins_no_duplicates(sm):
    """اسکین تکراری اضافه نمی‌شود؛ اسکین‌های کلاسیک پیش‌فرض‌اند."""
    assert DEFAULT_OWNED_SKINS[0] in sm.get_owned_skins()
    assert sm.add_owned_skin("arrow_fire") is True
    assert sm.add_owned_skin("arrow_fire") is False
    assert sm.get_owned_skins().count("arrow_fire") == 1


def test_reward_box_tracking(sm):
    """ثبت صندوق: last_box_level و شمارنده کل صندوق‌ها."""
    assert sm.get_last_box_level() == 0
    sm.mark_box_given(5)
    sm.mark_box_given(10)
    assert sm.get_last_box_level() == 10
    assert sm.load()["rewards"]["boxes_opened"] == 2


def test_reset_restores_factory(sm):
    """بازنشانی → همه مقادیر کارخانه‌ای."""
    sm.add_coins(500)
    sm.set_current_level(9)
    sm.reset()
    reloaded = StorageManager(data_dir=sm.data_dir).load()
    assert reloaded["player"]["coins"] == 0
    assert reloaded["player"]["current_level"] == 1


# ---------------- migration نسخه ۱ → ۲ ----------------

def test_migrate_v1_flat_schema():
    """ساختار فاز ۰ به ساختار سند فاز ۲ تبدیل می‌شود."""
    v1 = {
        "version": 1,
        "coins": 77,
        "extra_lives": 2,
        "best_stage": 6,
        "stars": {"1": 3, "2": 2},
        "leaderboard": [{"score": 100, "level": 1, "date": "2026-01-01"}],
        "owned_skins": ["default"],
        "equipped_skin": "default",
        "last_login_date": "2026-01-01",
        "settings": {"sound": False, "vibration": True,
                     "colorblind_mode": True, "language": "fa"},
    }
    migrated = _migrate(v1)
    assert migrated["version"] == 2
    assert migrated["player"]["coins"] == 77
    assert migrated["player"]["extra_lives"] == 2
    assert migrated["player"]["highest_level"] == 6
    assert migrated["progress"]["level_stars"] == {"1": 3, "2": 2}
    assert migrated["leaderboard"][0]["score"] == 100
    assert "arrow_classic" in migrated["skins"]["owned"]
    assert migrated["skins"]["equipped_wheel"] == DEFAULT_OWNED_SKINS[1]
    assert migrated["daily"]["last_login_date"] == "2026-01-01"
    assert migrated["settings"]["sound_enabled"] is False
    assert migrated["settings"]["colorblind_mode"] is True


def test_load_migrates_v1_file_on_disk(sm):
    """فایل نسخه ۱ روی دیسک هنگام load خودکار مهاجرت می‌کند."""
    v1 = {
        "version": 1,
        "coins": 55,
        "best_stage": 3,
        "stars": {"1": 2},
        "owned_skins": ["default"],
        "equipped_skin": "default",
        "last_login_date": "",
        "settings": {"sound": True, "vibration": True,
                     "colorblind_mode": False, "language": "fa"},
    }
    with open(sm.save_path, "w", encoding="utf-8") as fh:
        json.dump(v1, fh)
    data = sm.load()
    assert data["version"] == 2
    assert data["player"]["coins"] == 55
    assert data["player"]["current_level"] == 3


# ---------------- API ماژولی (قرارداد سند فاز ۲) ----------------

def test_module_level_api(monkeypatch, tmp_path):
    """توابع ماژولی سند (load_data/add_coins/...) روی نمونه پیش‌فرض کار می‌کنند."""
    monkeypatch.setenv("GEMWHEEL_DATA_DIR", str(tmp_path))
    import src.storage as storage_module
    # ریست نمونه پیش‌فرض تا مسیر جدید خوانده شود
    storage_module.set_default_manager(None)
    try:
        assert load_data() == DEFAULT_SAVE
        assert storage_module.add_coins(42) == 42
        storage_module.set_current_level(4)
        assert storage_module.get_current_level() == 4
        assert storage_module.get_player_coins() == 42
        assert storage_module.get_level_stars(1) == 0
        storage_module.set_level_stars(1, 3)
        assert storage_module.get_level_stars(1) == 3
        assert storage_module.get_total_stars() == 3
        storage_module.update_setting(SETTING_SOUND, False)
        assert storage_module.load_data()["settings"]["sound_enabled"] is False
        # فایل روی دیسک هم ثبت شده باشد
        assert os.path.exists(os.path.join(str(tmp_path), "save.json"))
    finally:
        storage_module.set_default_manager(None)


def test_load_data_missing_keys_repaired(sm):
    """داده ناقص (کلید گمشده) با ادغام عمیق ترمیم می‌شود — بدون کرش."""
    partial = {"version": 2, "player": {"coins": 9}}
    with open(sm.save_path, "w", encoding="utf-8") as fh:
        json.dump(partial, fh)
    data = sm.load()
    assert data["player"]["coins"] == 9
    assert SAVE_KEY_CURRENT_LEVEL in data["player"]
    assert SAVE_KEY_LEVEL_STARS in data["progress"]
