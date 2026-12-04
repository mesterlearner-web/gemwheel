# -*- coding: utf-8 -*-
"""تست‌های هسته فاز ۱ — چرخ، جواهر، تیر، ریاضیات و مدیر بازی.

این مجموعه بدون Kivy اجرا می‌شود (هسته خالص است) و رفتارهای کلیدی
سند فاز ۱ را می‌آزماید: dt-independence، ضد سرریز زاویه، ریست تیر،
انتخاب رنگ تصادفی از جواهرات فعال و چرخه وضعیت GameManager.
"""

import pytest

from src.core.arrow import Arrow
from src.core.gem import Gem
from src.core.wheel import Wheel
from src.game_manager import (ALL_STATES, EVENT_STATE_CHANGED, GameManager,
                              GameState)
from src.utils.math_utils import (angle_difference, atan2_deg, normalize_angle,
                                  polar_to_cartesian)

from tests.test_collision import make_wheel


# ---------------- math_utils ----------------

def test_angle_difference_alias():
    """نام سند فاز ۱ همان قرارداد angular_difference فاز ۰ را دارد."""
    assert angle_difference(10.0, 350.0) == pytest.approx(20.0)


def test_polar_to_cartesian():
    x, y = polar_to_cartesian((10.0, 20.0), 10.0, 90.0)
    assert x == pytest.approx(10.0, abs=1e-9)
    assert y == pytest.approx(30.0)
    x, y = polar_to_cartesian((0.0, 0.0), 10.0, 270.0)   # پایین مرکز = نقطه برخورد
    assert x == pytest.approx(0.0, abs=1e-9)
    assert y == pytest.approx(-10.0)


def test_normalize_and_atan2():
    assert normalize_angle(-10.0) == pytest.approx(350.0)
    assert atan2_deg(0, -1) == pytest.approx(180.0)


# ---------------- Wheel ----------------

def test_wheel_update_is_dt_independent():
    """یک قدم ۱ ثانیه‌ای == دو قدم ۰.۵ ثانیه‌ای (مستقل از FPS)."""
    w1 = make_wheel(speed=60.0)
    w1.update(1.0)
    w2 = make_wheel(speed=60.0)
    w2.update(0.5)
    w2.update(0.5)
    assert w1.current_angle == pytest.approx(w2.current_angle)
    assert w1.current_angle == pytest.approx(60.0)


def test_wheel_angle_stays_in_range():
    """زاویه همیشه ۰..۳۶۰ می‌ماند (ضد سرریز عددی — سند فاز ۱)."""
    w = make_wheel(speed=100.0)
    w.update(10.0)   # ۱۰۰۰ درجه
    assert 0.0 <= w.current_angle < 360.0
    assert w.current_angle == pytest.approx(280.0)


def test_wheel_reverse_direction():
    """معکوس‌کردن جهت، جهت پیشروی زاویه را عوض می‌کند (آماده فاز ۲)."""
    w = make_wheel(speed=60.0)
    w.update(1.0)
    before = w.current_angle
    w.reverse_direction()
    w.update(1.0)
    assert w.rotation_direction == -1
    assert w.current_angle == pytest.approx(normalize_angle(before - 60.0))


def test_wheel_aliases_phase0():
    """نام‌های فاز ۰ همچنان کار می‌کنند (سازگاری قرارداد)."""
    w = make_wheel()
    assert w.angle == w.current_angle
    assert w.speed_dps == w.rotation_speed
    assert w.segments == w.num_slots
    assert w.direction == w.rotation_direction
    w.angle = -90.0
    assert w.current_angle == pytest.approx(270.0)


def test_wheel_add_remove_and_empty():
    w = make_wheel()
    assert not w.is_empty()
    gem = w.gems[0]
    w.remove_gem(gem)
    assert gem not in w.gems
    for g in list(w.gems):
        g.shatter()
    assert w.is_empty()


def test_wheel_get_gem_at_angle():
    """جست‌وجوی زاویه‌ای: نزدیک‌ترین جواهر داخل قوس بخش برگردانده می‌شود."""
    w = make_wheel()   # ۴ بخش → نیم‌قوس ۴۵ درجه
    assert w.get_gem_at_angle(10.0).base_angle == pytest.approx(0.0)
    assert w.get_gem_at_angle(46.0).base_angle == pytest.approx(90.0)
    assert w.get_gem_at_angle(180.0).base_angle == pytest.approx(180.0)


def test_wheel_world_angle_of():
    w = make_wheel(wheel_angle=30.0)
    gem = w.gems[0]
    assert w.world_angle_of(gem) == pytest.approx(gem.base_angle + 30.0)


# ---------------- Gem ----------------

def test_gem_current_angle_formula():
    """فرمول سند فاز ۱: (base_angle + wheel_angle) % 360."""
    g = Gem("blue", 350.0)
    assert g.get_current_angle(30.0) == pytest.approx(20.0)
    assert g.get_current_angle(0.0) == pytest.approx(350.0)


def test_gem_shatter_and_aliases():
    g = Gem("magenta", 45.0, slot_index=2)
    assert g.is_active and not g.is_broken
    assert g.color == "magenta"
    assert g.local_angle_deg == pytest.approx(45.0)
    assert g.gem_shape == "circle"          # شکل کوررنگی رنگ سرخابی
    g.break_gem()                            # نام فاز ۰
    assert g.broken and not g.is_active
    g2 = Gem("green", 0.0)
    g2.shatter()                             # نام سند فاز ۱
    assert not g2.is_active


def test_gem_base_angle_normalized():
    g = Gem("blue", -10.0)
    assert g.base_angle == pytest.approx(350.0)


# ---------------- Arrow ----------------

def test_arrow_shoot_update_reset():
    """چرخه کامل: شلیک → پرواز با dt → کلَمپ روی هدف → ریست فوری."""
    a = Arrow(start_position=(100.0, 50.0), color_name="blue",
              speed=1000.0, target_y=100.0)
    assert a.state == Arrow.STATE_IDLE and not a.is_flying
    a.shoot()
    a.update(0.03)   # ۳۰ پیکسل
    assert a.is_flying and a.position[1] == pytest.approx(80.0)
    a.update(0.05)   # ۱۳۰ پیکسل → کلَمپ روی ۱۰۰
    assert a.position[1] == pytest.approx(100.0)
    assert a.has_reached_wheel()
    a.reset()
    assert not a.is_flying
    assert a.position == a.start_position
    assert not a.has_reached_wheel()


def test_arrow_shoot_only_when_idle():
    """شلیک مجدد هنگام پرواز بی‌اثر است."""
    a = Arrow((0, 0), speed=100.0, target_y=100.0)
    a.shoot()
    a.update(1.0)
    a.shoot()
    assert a.position[1] == pytest.approx(100.0)


def test_arrow_set_random_color_from_active():
    """رنگ تیر فقط از بین جواهرات فعال انتخاب می‌شود (سند فاز ۱)."""
    w = make_wheel()
    w.gems[0].shatter()   # سرخابی از رده خارج
    a = Arrow((0, 0), color_name="magenta")
    a.set_random_color(w.gems)
    active = {g.color_name for g in w.gems if g.is_active}
    assert a.color_name in active


def test_arrow_set_random_color_empty_keeps_color():
    a = Arrow((0, 0), color_name="blue")
    a.set_random_color([])
    assert a.color_name == "blue"


def test_arrow_position_y_alias():
    """position_y نسبی (قرارداد فاز ۰) درست محاسبه می‌شود."""
    a = Arrow(start_position=(0, 10), target_y=110.0, speed=100.0)
    a.shoot()
    a.update(0.5)
    assert a.position_y == pytest.approx(50.0)


def test_arrow_angle_is_hit_angle():
    a = Arrow((0, 0))
    assert a.angle == 270.0   # شلیک رو به بالا = پایین چرخ


# ---------------- GameManager ----------------

def test_game_manager_change_state_validates():
    gm = GameManager()
    with pytest.raises(ValueError):
        gm.change_state("not-a-state")


def test_game_manager_lifecycle():
    """چرخه کامل وضعیت‌ها: شروع → توقف → ادامه → مرحله بعد → ریست → خروج."""
    gm = GameManager()
    gm.start_game(level=2)
    assert gm.state == GameState.PLAYING
    assert gm.level == 2 and gm.lives == 3 and gm.score == 0
    gm.pause_game()
    assert gm.state == GameState.PAUSED
    gm.resume_game()
    assert gm.state == GameState.PLAYING
    gm.next_level()
    assert gm.level == 3 and gm.state == GameState.PLAYING
    gm.reset_level()
    assert gm.lives == 3 and gm.score == 0 and gm.state == GameState.PLAYING
    gm.exit_game()
    assert gm.state == GameState.MENU


def test_game_manager_publish_observer():
    """Observerها رویداد منتشرشده + تغییر وضعیت را می‌شنوند."""
    gm = GameManager()
    seen = []
    cb = lambda event, data: seen.append((event, data))  # noqa: E731
    gm.subscribe(cb)
    gm.publish("test_event", {"x": 1})
    gm.change_state(GameState.PLAYING)
    assert ("test_event", {"x": 1}) in seen
    assert (EVENT_STATE_CHANGED, GameState.PLAYING) in seen
    gm.unsubscribe(cb)
    gm.publish("after_unsub", None)
    assert all(ev != "after_unsub" for ev, _ in seen)


def test_game_manager_all_states_defined():
    """هر ۹ وضعیت سند فاز ۰ تعریف شده‌اند."""
    assert len(ALL_STATES) == 9
    assert GameState.PLAYING in ALL_STATES and GameState.WIN in ALL_STATES
