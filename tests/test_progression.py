# -*- coding: utf-8 -*-
"""تست‌های سیستم‌های پیشرفت فاز ۲ — ستاره، صندوق، ورود روزانه، چالش روزانه."""

from datetime import date, timedelta

import pytest

from src.constants import (DAILY_CHALLENGES, DAILY_LOGIN_REWARDS,
                           REWARD_BOX_ITEMS, REWARD_BOX_INTERVAL,
                           REWARD_BOX_SKIN_FALLBACK_COINS, SKIN_IDS)
from src.core.difficulty import get_level_config
from src.core.progression import (apply_level_challenge_events,
                                  calculate_stars, check_daily_challenge,
                                  check_daily_login, get_today_challenge,
                                  grant_reward_box, open_reward_box,
                                  pick_weighted_reward,
                                  should_give_reward_box,
                                  update_daily_challenge_progress)


@pytest.fixture
def sm(tmp_path):
    """نمونه ایزوله StorageManager — هر تست دنیای خودش را دارد."""
    from src.storage import StorageManager
    return StorageManager(data_dir=str(tmp_path))


@pytest.fixture
def cfg_l1():
    return get_level_config(1)


# ================================================================
# وظیفه ۴ — ستاره‌دهی
# ================================================================

class TestStars:
    def test_three_stars_perfect(self, cfg_l1):
        """۳ ستاره: بدون خطا + زمان ≤ هدف."""
        assert calculate_stars(cfg_l1, lives_remaining=3,
                               time_taken=cfg_l1["target_time"],
                               mistakes=0) == 3

    def test_three_stars_requires_both_conditions(self, cfg_l1):
        """خطای نابخشودنی یا زمان بیشتر از هدف → ۳ ستاره نمی‌شود."""
        assert calculate_stars(cfg_l1, 3,
                               cfg_l1["target_time"] + 0.1, 0) < 3
        assert calculate_stars(cfg_l1, 3, cfg_l1["target_time"] - 1, 1) < 3

    def test_two_stars_one_mistake_in_window(self, cfg_l1):
        """۲ ستاره: حداکثر ۱ خطا و زمان ≤ ۱.۵×هدف."""
        assert calculate_stars(cfg_l1, 2,
                               cfg_l1["target_time"] * 1.5, 1) == 2

    def test_one_star_floor(self, cfg_l1):
        """۱ ستاره: اتمام با هر شرایط دیگر (کف پذیرش)."""
        assert calculate_stars(cfg_l1, 0,
                               cfg_l1["target_time"] * 3, 2) == 1
        assert calculate_stars(cfg_l1, 0,
                               cfg_l1["target_time"] * 1.6, 1) == 1

    def test_star_values_in_range(self, cfg_l1):
        for t, m in ((0, 0), (5, 0), (50, 1), (50, 3), (12, 0)):
            assert 1 <= calculate_stars(cfg_l1, 1, t, m) <= 3


# ================================================================
# وظیفه ۵ — صندوق جایزه
# ================================================================

class TestRewardBox:
    def test_every_five_levels_rule(self):
        """قاعده هر ۵ مرحله: مرز دوره صندوق می‌دهد، میانه دوره نه."""
        assert should_give_reward_box(5, 0) is True
        assert should_give_reward_box(10, 5) is True
        assert should_give_reward_box(15, 10) is True
        assert should_give_reward_box(6, 5) is False
        assert should_give_reward_box(9, 5) is False
        assert should_give_reward_box(4, 0) is False

    def test_weighted_pick_returns_valid_item(self):
        for _ in range(200):
            reward = pick_weighted_reward()
            assert reward in [dict(r) for r in REWARD_BOX_ITEMS]

    def test_open_box_coins_applied(self, sm, monkeypatch):
        """سکه صندوق بلافاصله به موجودی اضافه می‌شود."""
        monkeypatch.setattr("src.core.progression.pick_weighted_reward",
                            lambda: {"type": "coins", "amount": 50, "weight": 40})
        reward = open_reward_box(sm)
        assert reward["type"] == "coins"
        assert sm.get_coins() == 50

    def test_open_box_extra_life_applied(self, sm, monkeypatch):
        monkeypatch.setattr("src.core.progression.pick_weighted_reward",
                            lambda: {"type": "extra_life", "amount": 1,
                                     "weight": 20})
        reward = open_reward_box(sm)
        assert sm.get_extra_lives() == 1
        assert reward["type"] == "extra_life"

    def test_skin_never_duplicated(self, sm, monkeypatch):
        """اسکین تکراری داده نمی‌شود — دومین اسکین از باقی‌مانده انتخاب می‌شود."""
        monkeypatch.setattr("src.core.progression.pick_weighted_reward",
                            lambda: {"type": "skin", "amount": 1, "weight": 10})
        first = open_reward_box(sm)
        second = open_reward_box(sm)
        assert first["type"] == "skin"
        assert second["type"] == "skin"
        assert first["skin_id"] != second["skin_id"]
        assert first["skin_id"] in sm.get_owned_skins()
        assert second["skin_id"] in sm.get_owned_skins()

    def test_skin_fallback_when_all_owned(self, sm, monkeypatch):
        """اگر همه اسکین‌ها داشته باشد → سکه جایگزین (ارزش اسکین حفظ شود)."""
        from src.constants import DEFAULT_OWNED_SKINS
        sm.add_owned_skin("arrow_classic")  # برای اطمینان
        owned = set(sm.get_owned_skins())
        for skin in SKIN_IDS:  # همه را دستی دارا کن
            sm.add_owned_skin(skin)
        assert set(sm.get_owned_skins()) == set(SKIN_IDS) | set(owned)

        monkeypatch.setattr("src.core.progression.pick_weighted_reward",
                            lambda: {"type": "skin", "amount": 1, "weight": 10})
        reward = open_reward_box(sm)
        assert reward["type"] == "coins"
        assert reward["amount"] == REWARD_BOX_SKIN_FALLBACK_COINS

    def test_grant_flow_marks_box(self, sm, monkeypatch):
        """چرخه کامل grant: باز شدن فقط در مرز دوره + ثبت last_box_level."""
        monkeypatch.setattr("src.core.progression.pick_weighted_reward",
                            lambda: {"type": "coins", "amount": 100,
                                     "weight": 25})
        assert grant_reward_box(sm, level=4) is None      # مرز نیست
        reward = grant_reward_box(sm, level=5)            # مرز است
        assert reward is not None
        assert sm.get_last_box_level() == 5
        assert grant_reward_box(sm, level=9) is None      # همان دوره
        assert grant_reward_box(sm, level=10) is not None # دوره بعد
        assert sm.load()["rewards"]["boxes_opened"] == 2

    def test_reward_interval_constant(self):
        assert REWARD_BOX_INTERVAL == 5


# ================================================================
# وظیفه ۶ — ورود روزانه
# ================================================================

class TestDailyLogin:
    def test_first_login_day_one(self, sm):
        """اولین ورود: استریک ۱ → ۲۰ سکه."""
        reward = check_daily_login(sm, today=date(2026, 9, 20))
        assert reward == {"coins": 20, "streak": 1}
        assert sm.get_coins() == 20

    def test_same_day_no_repeat(self, sm):
        """ورود دوم در همان روز → هیچ (جلوگیری از سوءاستفاده)."""
        today = date(2026, 9, 20)
        check_daily_login(sm, today=today)
        assert check_daily_login(sm, today=today) is None
        assert sm.get_coins() == 20

    def test_streak_grows_seven_days(self, sm):
        """۷ روز متوالی → استریک تا ۷ و جایزه ویژه روز ۷؛ روز ۸ چرخه از ۱ شروع می‌شود."""
        start = date(2026, 9, 20)
        rewards = []
        for offset in range(10):
            reward = check_daily_login(sm, today=start + timedelta(days=offset))
            if reward:
                rewards.append(reward)
        assert [r["streak"] for r in rewards[:7]] == [1, 2, 3, 4, 5, 6, 7]
        assert rewards[6]["coins"] == 300
        assert rewards[6].get("extra_life") == 1
        # چرخه هفت‌روزه: روز ۸ تا ۱۰ = روز ۱ تا ۳ (جایزه ویژه فقط یک‌بار در هر چرخه)
        assert [r["streak"] for r in rewards[7:]] == [1, 2, 3]
        assert sum(1 for r in rewards if "extra_life" in r) == 1
        assert sm.get_extra_lives() == 1

    def test_missed_day_resets_streak(self, sm):
        """از دست دادن یک روز → استریک صفر و شروع از روز ۱ (سند فاز ۲)."""
        start = date(2026, 9, 20)
        for offset in range(3):  # سه روز متوالی
            check_daily_login(sm, today=start + timedelta(days=offset))
        reward = check_daily_login(sm, today=start + timedelta(days=5))  # دو روز فاصله
        assert reward["streak"] == 1
        assert reward["coins"] == DAILY_LOGIN_REWARDS[1]["coins"]

    def test_coins_accumulate_across_streak(self, sm):
        """جمع سکه‌های ۷ روز = مجموع جدول جایزه."""
        start = date(2026, 9, 1)
        for offset in range(7):
            check_daily_login(sm, today=start + timedelta(days=offset))
        expected = sum(DAILY_LOGIN_REWARDS[d]["coins"] for d in range(1, 8))
        assert sm.get_coins() == expected

    def test_reward_table_matches_spec(self):
        """جدول جایزه دقیقاً مطابق سند فاز ۲."""
        assert DAILY_LOGIN_REWARDS == {
            1: {"coins": 20}, 2: {"coins": 30}, 3: {"coins": 50},
            4: {"coins": 70}, 5: {"coins": 100}, 6: {"coins": 150},
            7: {"coins": 300, "extra_life": 1},
        }


# ================================================================
# وظیفه ۷ — چالش روزانه
# ================================================================

class TestDailyChallenge:
    def test_challenge_rotates_by_day(self, sm):
        """چالش روزانه هر روز تغییر می‌کند (چرخش با ordinal روز)."""
        day1 = date(2026, 9, 20)
        status1 = check_daily_challenge(sm, today=day1)
        day2 = day1 + timedelta(days=1)
        status2 = check_daily_challenge(sm, today=day2)
        # دو روز متوالی حتماً چالش‌شان متفاوت است (۴ چالش، چرخش با روز)
        assert status1["id"] != status2["id"] or len(DAILY_CHALLENGES) == 1
        assert status2["progress"] == 0  # روز جدید → پیشرفت صفر

    def test_challenge_matches_calendar(self, sm):
        """چالش امروز = عضو ordinal % len جدول (طبق شبه‌کد سند)."""
        today = date(2026, 9, 20)
        expected = DAILY_CHALLENGES[today.toordinal() % len(DAILY_CHALLENGES)]
        status = check_daily_challenge(sm, today=today)
        assert status["id"] == expected["id"]
        assert status["target"] == expected["target"]
        assert status["reward"] == expected["reward"]

    def test_progress_updates_and_completes(self, sm):
        """پیشرفت زنده + تکمیل خودکار با پاداش یک‌بارمصرف."""
        today = date(2026, 9, 20)
        challenge = DAILY_CHALLENGES[today.toordinal() % len(DAILY_CHALLENGES)]
        event_type = challenge["type"]
        coins_before = sm.get_coins()

        status = None
        for _ in range(int(challenge["target"]) - 1):
            status = update_daily_challenge_progress(
                sm, event_type, 1, today=today)
            assert status["completed"] is False

        status = update_daily_challenge_progress(sm, event_type, 1, today=today)
        assert status["completed"] is True
        assert status["reward_granted"] == challenge["reward"]
        assert sm.get_coins() == coins_before + challenge["reward"]

        # تکرار رویداد بعد از تکمیل → پاداش دوباره پرداخت نمی‌شود
        coins_after = sm.get_coins()
        repeat = update_daily_challenge_progress(sm, event_type, 1, today=today)
        assert repeat["completed"] is True
        assert "reward_granted" not in repeat
        assert sm.get_coins() == coins_after

    def test_wrong_event_ignored(self, sm):
        """رویداد نامرتبط پیشرفت چالش را تغییر نمی‌دهد."""
        today = date(2026, 9, 20)
        challenge = DAILY_CHALLENGES[today.toordinal() % len(DAILY_CHALLENGES)]
        other = next(c for c in DAILY_CHALLENGES if c["type"] != challenge["type"])
        status = update_daily_challenge_progress(sm, other["type"], 1, today=today)
        assert status["progress"] == 0

    def test_gem_streak_uses_max(self, sm):
        """زنجیره شکستن: پیشرفت = بهترین رکورد روز (نه جمع)."""
        today = date(2026, 9, 20)
        challenge = DAILY_CHALLENGES[today.toordinal() % len(DAILY_CHALLENGES)]
        if challenge["type"] != "gem_streak":
            pytest.skip("امروز چالش زنجیره نیست")
        update_daily_challenge_progress(sm, "gem_streak", 4, today=today)
        update_daily_challenge_progress(sm, "gem_streak", 2, today=today)  # شکست زنجیره
        status = update_daily_challenge_progress(sm, "gem_streak", 7, today=today)
        assert status["progress"] == 7

    def test_apply_level_events(self, sm):
        """رویدادهای سطح مرحله فقط اگر با چالش امروز هم‌نوع باشند اعمال می‌شوند."""
        today = date(2026, 9, 20)
        challenge = DAILY_CHALLENGES[today.toordinal() % len(DAILY_CHALLENGES)]
        results = apply_level_challenge_events(
            sm, mistakes=0, stars=3, today=today)
        if challenge["type"] == "level_no_mistake":
            assert len(results) == 1
            assert results[0]["applied"] is True
            assert results[0]["progress"] == 1
        elif challenge["type"] == "level_three_star":
            assert len(results) == 1
            assert results[0]["applied"] is True
            assert results[0]["progress"] == 1
        else:
            # چالش امروز جواهری است — رویدادهای زنده‌اش در دل شلیک‌ها اعمال می‌شوند
            assert len(results) == 0

    def test_gems_total_accumulates(self, sm):
        """چالش «۵۰ جواهر»: جمع می‌شود نه max."""
        today = date(2026, 9, 20)
        challenge = DAILY_CHALLENGES[today.toordinal() % len(DAILY_CHALLENGES)]
        if challenge["type"] != "gem_total":
            pytest.skip("امروز چالش جمع جواهر نیست")
        update_daily_challenge_progress(sm, "gem_total", 4, today=today)
        status = update_daily_challenge_progress(sm, "gem_total", 6, today=today)
        assert status["progress"] == 10
