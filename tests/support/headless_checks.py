"""بررسی‌های رگرسیون بدون Kivy واقعی (اجرا در subprocess زیر kivy_stub).

خروجی: یک خط JSON  {نام_بررسی: [موفق?, جزئیات]}  — توسط tests/test_phase6.py خوانده می‌شود.
هر بررسی یک باگ واقعی را پوشش می‌دهد که در بازبینی پیش از انتشار پیدا شد.
"""
import json
import logging
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import kivy_stub  # noqa: E402

kivy_stub.install()
for var in [v for v in os.environ if v.startswith("GEMWHEEL_")]:
    os.environ.pop(var)          # مسیر ذخیره باید از user_data_dir بیاید
USER_DIR = tempfile.mkdtemp(prefix="gw_user_")
os.environ["STUB_USER_DATA_DIR"] = USER_DIR
logging.disable(logging.CRITICAL)

R = {}


def check(name, ok, detail=""):
    R[name] = [bool(ok), str(detail)]


# جان اضافه از «جلسه قبل» روی دیسک (باید از ساخت اولیه جان سالم به‌در ببرد)
from src.storage import StorageManager  # noqa: E402

StorageManager(data_dir=USER_DIR).set_extra_lives(2)

import main  # noqa: E402
from kivy_stub import Clock  # noqa: E402
from src.game_manager import GameState  # noqa: E402
from src.storage import get_default_manager  # noqa: E402

app = main.GemWheelApp()
app.build()
gp, nav, sm = app.gameplay, app.nav, app.sm


class guard:
    """خطای یک بخش نباید بقیه بررسی‌ها را پنهان کند."""
    def __init__(self, name):
        self.name = name
    def __enter__(self):
        return self
    def __exit__(self, etype, exc, tb):
        if etype is not None:
            check(self.name + "_crashed", False, repr(exc))
            return True
        return False


store = get_default_manager()
with guard("section_1"):
    # --- ذخیره روی user_data_dir
    check("storage_uses_user_data_dir",
          os.path.abspath(store.data_dir) == os.path.abspath(USER_DIR), store.data_dir)

with guard("section_2"):
    # --- جان اضافه بعد از ساخت اولیه هنوز ذخیره است و در اولین start_game مصرف می‌شود
    check("extra_lives_survive_startup", store.get_extra_lives() == 2, store.get_extra_lives())
    nav.start_game(1)
    check("extra_lives_applied_on_first_start_game",
          gp.lives == gp.max_lives + 2 and store.get_extra_lives() == 0,
          (gp.lives, gp.max_lives, store.get_extra_lives()))

with guard("section_3"):
    # --- HUD/ذرات به بوم والد متصل می‌مانند (حتی بعد از چند بار load_level)
    HUD = ("_lbl_score", "_lbl_level", "_lbl_time", "_msg_title", "_lbl_toast", "_particles")


    def hud_attached():
        return all(getattr(gp, n).canvas in gp._shake_root.canvas.children for n in HUD)


    ok_all = hud_attached()
    for lvl in (3, 3, 4):
        nav.start_game(lvl)
        ok_all = ok_all and hud_attached()
    check("hud_and_particles_stay_attached_after_level_load", ok_all)

with guard("section_4"):
    # --- برچسب‌های HUD اندازهٔ متن خود را می‌گیرند (نه کل صفحه)
    labels = [getattr(gp, n) for n in ("_lbl_score", "_lbl_level", "_lbl_time", "_lbl_toast")]
    check("hud_labels_fit_to_text",
          all(l.size_hint == (None, None) and "texture_size" in l._bound for l in labels))

with guard("section_5"):
    # --- nav وصل است
    check("gameplay_nav_is_wired", gp.nav is nav)

with guard("section_6"):
    # --- جواهر روی محیط چرخ می‌چرخد و با منطق برخورد یکی است
    nav.start_game(3)
    ctr, rad = gp._layout["wheel_center"], gp._layout["wheel_radius"]
    gem = gp.wheel.gems[0]


    def visual_center(g):
        _grp, rot, body, size = g._instrs
        bx, by = body.pos[0] + size / 2, body.pos[1] + size / 2
        ox, oy = rot.origin
        a = math.radians(getattr(rot, "angle", 0))
        dx, dy = bx - ox, by - oy
        return (ox + dx * math.cos(a) - dy * math.sin(a), oy + dx * math.sin(a) + dy * math.cos(a))


    orbit_ok, details = True, []
    for wa in (0.0, 37.0, 90.0, 200.0):
        gem.update_display(wa, ctr, rad)
        vx, vy = visual_center(gem)
        ang = math.degrees(math.atan2(vy - ctr[1], vx - ctr[0])) % 360
        dist = math.hypot(vx - ctr[0], vy - ctr[1])
        want = gem.get_current_angle(wa)
        diff = min(abs(ang - want), 360 - abs(ang - want))
        details.append((wa, round(ang, 2), round(want, 2), round(dist, 1)))
        orbit_ok = orbit_ok and diff < 0.01 and abs(dist - rad) < 0.01
    check("gems_orbit_with_wheel_and_match_collision_angle", orbit_ok, details)

with guard("section_7"):
    # --- معکوس‌شدن: روی منو هشدار نمی‌دهد، روی گیم‌پلی می‌دهد
    fired = []
    nav.start_game(12)
    orig = gp.wheel.on_warning_callback
    gp.wheel.on_warning_callback = lambda: (fired.append(1), orig())
    before = gp.wheel.current_angle
    for _ in range(3000):
        gp.update(1 / 60.0)
    check("reversal_warning_fires_on_gameplay_screen", len(fired) >= 1, len(fired))
    check("wheel_rotates_on_gameplay_screen", gp.wheel.current_angle != before)
    nav.go_to_menu()
    fired.clear()
    angle_menu = gp.wheel.current_angle
    for _ in range(3000):
        gp.update(1 / 60.0)
    check("no_reversal_warning_while_on_menu", len(fired) == 0, len(fired))
    check("wheel_frozen_while_on_menu", gp.wheel.current_angle == angle_menu)

with guard("section_8"):
    # --- سقف dt
    nav.start_game(2)
    seen = []
    real_update = gp.wheel.update
    gp.wheel.update = lambda dt: (seen.append(dt), real_update(dt))
    gp.update(5.0)
    check("frame_dt_is_clamped", seen and max(seen) <= 0.1 + 1e-9, seen)
    gp.wheel.update = real_update

with guard("section_9"):
    # --- لرزش: کل صحنه جابه‌جا می‌شود و به صفر برمی‌گردد
    nav.start_game(2)
    gp._last_shake_time = -10.0
    gp.screen_shake(9, 0.2)
    xs = []
    for _ in range(8):
        gp.update(0.03)
        xs.append(round(gp._shake_translate.x, 3))
    check("screen_shake_moves_scene_then_returns",
          any(abs(x) > 0.5 for x in xs) and gp._shake_translate.x == 0.0 and gp._shake_t is None, xs)
    gp._last_shake_time = -10.0
    gp.screen_shake(9, 5.0)
    gp.update(0.05)
    nav.start_game(2)
    check("shake_reset_on_level_load", gp._shake_translate.x == 0.0 and gp._shake_t is None)

with guard("section_10"):
    # --- برد: صفحه برد + لیدربورد + مرحله بعد
    nav.start_game(1)
    score_before = len(store.get_top_scores(50))
    gp.score = 120
    gp._win()
    check("win_goes_through_nav_screen", sm.current in ("win", "story"), sm.current)
    check("win_records_leaderboard", len(store.get_top_scores(50)) == score_before + 1,
          len(store.get_top_scores(50)))
    check("win_unlocks_next_level", store.get_current_level() == 2, store.get_current_level())

with guard("section_11"):
    # --- باخت: صفحه باخت
    nav.start_game(2)
    gp.lives = 1
    gp._lose()
    check("lose_goes_through_nav_screen", sm.current == "lose", sm.current)

with guard("section_12"):
    # --- توقف → خروج به منو واقعاً به منو می‌رود
    nav.start_game(2)
    gp._toggle_pause()
    paused = nav.state == GameState.PAUSED
    gp._exit_to_menu()
    check("pause_exit_to_menu_navigates", paused and sm.current == "main_menu" and nav.state == GameState.MENU,
          (paused, sm.current, nav.state))

with guard("section_13"):
    # --- on_pause: True + توقف خودکار
    nav.start_game(2)


    class _A:
        def pause_music(self): pass
        def stop_music(self): pass


    app._audio = _A()
    ret = app.on_pause()
    check("on_pause_returns_true", ret is True, ret)
    check("on_pause_auto_pauses_running_game", nav.state == GameState.PAUSED, nav.state)
    nav.go_to_menu()
    check("on_pause_ok_when_not_playing", app.on_pause() is True)

print("RESULTS_JSON=" + json.dumps(R, ensure_ascii=False))
