# -*- coding: utf-8 -*-
"""صفحه گیم‌پلی — فاز ۲: حلقه پایدار + اتصال کامل سیستم‌های پیشرفت.

تغییرات فاز ۲ (سند — وظیفه ۸):
    * load_level(level) عمومی: پیکربندی کامل مرحله از difficulty + مصرف
      جان‌های ذخیره‌شده + پیکربندی معکوس‌شدن چرخ
    * ردیابی زمان (با تجمع dt — مستقل از FPS) و خطا برای ستاره‌دهی
    * on_win: ستاره‌دهی + محافظت از بهترین رکورد + پاداش سکه + صندوق
      هر ۵ مرحله + رویدادهای چالش روزانه + ثبت مرحله بعد در storage
    * on_collision_fail: جان −۱ و خطا +۱؛ صفر شدن جان → باخت
    * هشدار معکوس‌شدن: لبه چرخ چشمک‌زن (هر ۰.۲ ثانیه — سند فاز ۲)
    * پیشرفت پایدار: شروع از مرحله ذخیره‌شده (get_current_level)
    * جریان خودکار: برد → مرحله بعد، باخت → تلاش مجدد (لمس = فوری)

حداقل UI فاز ۲: اعلان‌های Toast برای صندوق/روزانه/چالش؛ صفحات زیبا فاز ۳.

فاز ۴ — پالایش و حس بازی (سند فاز ۴ — وظایف ۳، ۷ و ۱۰):
    * «لایه لرزش» (ShakeRoot): کل صحنه داخل یک FloatLayout فرزند رسم می‌شود
      تا screen_shake (Translate + update) آن را جابه‌جا کند — بدون
      دست‌زدن به canvas.before خود Screen (قاعده طلایی فاز ۳: pop_state).
    * ذرات شکستن جواهر (ParticleSystem — سقف ۵۰ ذره، کیفیت تطبیقی)
    * صدا/لرزش برای همه رویدادها: شلیک، شکستن، خطا، هشدار معکوس،
      معکوس‌شدن، برد، باخت (سند — وظیفه ۷)
    * کیفیت تطبیقی: FPS مدت‌ها پایین → ذرات کم + لرزش خاموش (وظیفه ۱۰)
"""

import os
import random

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import (Color, Ellipse, InstructionGroup, Line, PopMatrix,
                           PushMatrix, Rectangle, Translate, Triangle)
from kivy.metrics import dp, sp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

from src import constants as C
from src import haptics
from src.audio_manager import audio
from src.config import FONT_NAME
from src.core.arrow import Arrow
from src.core.collision import (CollisionDetector, HIT_DEAD_ZONE, HIT_MATCH,
                                HIT_NO_HIT, HIT_WRONG_COLOR)
from src.core.difficulty import get_level_config
from src.core.gem import Gem
from src.core.progression import (apply_level_challenge_events,
                                  calculate_stars, check_daily_challenge,
                                  grant_reward_box,
                                  update_daily_challenge_progress)
from src.core.wheel import Wheel
from src.game_manager import (EVENT_CHALLENGE_COMPLETED, EVENT_CHEST_OPENED,
                              EVENT_GEM_BROKEN, EVENT_LEVEL_LOST,
                              EVENT_LEVEL_WON, EVENT_LIFE_LOST,
                              EVENT_REVERSAL_DONE, EVENT_REVERSAL_WARNING,
                              EVENT_STARS_EARNED, GameManager, GameState)
from src.storage import (add_coins, get_current_level, get_default_manager,
                         get_extra_lives, get_level_stars, get_settings,
                         set_current_level, set_extra_lives, set_level_stars,
                         update_best_score)
from src.strings_fa import FA
from src.utils.logger import get_logger
from src.utils.math_utils import polar_to_cartesian
from src.utils.text_utils import fa_num, shape_fa
from src.widgets.particles import ParticleSystem

log = get_logger("gameplay")

HUD_TEXT_COLOR = (0.98, 0.98, 0.98, 1.0)   # سفید — روی پس‌زمینه آبی
HUD_FONT_SIZE_DP = 18
MESSAGE_FONT_SIZE_DP = 34
HINT_FONT_SIZE_DP = 16
TOAST_FONT_SIZE_DP = 15

WARNING_COLOR_A = (1.0, 0.25, 0.20, 0.95)  # قرمز — فاز روشن چشمک
WARNING_COLOR_B = (1.0, 0.85, 0.10, 0.95)  # زرد — فاز روشن چشمک
WARNING_OFF = (0.0, 0.0, 0.0, 0.0)         # خاموش

# سقف dt هر فریم — بعد از بازگشت از پس‌زمینه اندروید یا یک فریم کند، dt
# می‌تواند ثانیه‌ها باشد؛ بدون سقف، چرخ می‌پرد و زمان مرحله/ستاره خراب می‌شود.
MAX_FRAME_DT = 0.1

# رنگ تیر وقتی اسکین انتخابی در دسترس نیست (fallback امن)
FALLBACK_SHAFT_RGB = (0.20, 0.80, 0.20, 1.0)


class GameplayScreen(Screen):
    """صحنه اصلی بازی — چرخ، تیر، HUD و حلقه گیم‌پلی + سیستم‌های پیشرفت."""

    SCREEN_NAME = "gameplay"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # ---------------- وضعیت گیم‌پلی ----------------
        self.game_manager = GameManager()   # وضعیت + انتشار رویداد (Observer)
        self.level = get_current_level()    # ادامه از آخرین پیشرفت (فاز ۲)
        self.level_config = get_level_config(self.level)
        self.score = 0                      # امتیاز تجمعی نشست (فاز ۲)
        self.lives = C.DEFAULT_LIVES
        self.max_lives = C.DEFAULT_LIVES
        self.tolerance = C.COLLISION_TOLERANCE
        self.detector = CollisionDetector()

        # ردیابی ستاره‌دهی (سند فاز ۲ — وظیفه ۸)
        self.elapsed_time = 0.0             # جمع dt در وضعیت PLAYING
        self.mistakes = 0                   # شلیک‌های خطا در مرحله جاری
        self._gem_streak = 0                # زنجیره فعلی شکستن پشت‌سرهم
        self._gem_streak_best = 0           # بهترین زنجیره مرحله (چالش روزانه)
        self._level_gems_broken = 0         # تعداد جواهر شکسته‌شده در مرحله

        # هشدار معکوس‌شدن (چشمک ۰.۲ ثانیه — سند فاز ۲)
        self.warning_blink_timer = 0.0
        self.warning_blink_state = False

        # جریان خودکار برد/باخت — فقط وقتی «ناوبری فاز ۳» وصل نباشد
        # (تست هدلس قدیمی/اجرای خالص)؛ با nav فاز ۳ صفحات برد/باخت کار می‌کنند
        fast = bool(os.environ.get("GEMWHEEL_FAST"))
        self._auto_next_delay = 0.05 if fast else C.AUTO_NEXT_LEVEL_DELAY
        self._auto_retry_delay = 0.05 if fast else C.AUTO_RETRY_DELAY
        self._auto_event = None

        # ---------------- فاز ۳: ناوبری/اسکین/کوررنگی/توقف ----------------
        self.nav = None                     # GameManager فاز ۳ (تزریق از main)
        self.last_win_data = None           # داده صفحه برد
        self.last_lose_data = None          # داده صفحه باخت
        self._colorblind = get_settings().get("colorblind_mode", False)
        self._pause_overlay = None
        self._btn_pause = None
        self._hearts_group = None
        self._lives_drawn = None
        # فقط تست: مقیاس زمانی شبیه‌سازی (پیش‌فرض ۱.۰ — هرگز در بازی واقعی تغییر نکنید)
        try:
            self._timescale = max(0.1, float(os.environ.get("GEMWHEEL_TIMESCALE", "1.0")))
        except ValueError:
            self._timescale = 1.0

        # ---------------- هندسه و نمایش ----------------
        self._layout = self._compute_layout()

        # ---------------- فاز ۴: لایه لرزش + ذرات + کیفیت تطبیقی ----------------
        # کل صحنه (رندر Canvas + HUD) داخل این لایه فرزند رسم می‌شود تا
        # screen_shake فقط pos آن را جابه‌جا کند — خود Screen دست نمی‌خورد.
        self._shake_root = FloatLayout(size_hint=(None, None), pos=(0, 0))
        self._shake_root.size = (self._layout["width"], self._layout["height"])
        # صحنه (چرخ/جواهر/تیر/قلب‌ها) داخل canvas.before رسم می‌شود، نه خود
        # canvas: بوم ویجت‌های فرزند (HUD، ذرات، پنجره توقف) داخل canvas والد
        # نگه‌داری می‌شود و canvas.clear() همه را از والد جدا می‌کرد (باگ پیشین:
        # متن‌های HUD و ذرات بعد از هر load_level نامرئی می‌شدند).
        # Translate/PushMatrix/PopMatrix لرزش واقعی کل صحنه را ممکن می‌کنند.
        _sc = self._shake_root.canvas
        _sc.before.add(PushMatrix())
        self._shake_translate = Translate(0, 0)
        _sc.before.add(self._shake_translate)
        self._scene = InstructionGroup()
        _sc.before.add(self._scene)
        _sc.after.add(PopMatrix())
        self._shake_t = None               # (زمان سپری‌شده, مدت, دامنه)
        self._toast_event = None
        super().add_widget(self._shake_root)
        self._particles = ParticleSystem(size_hint=(None, None), size=(1, 1))
        self._shake_root.add_widget(self._particles)
        self._last_shake_time = -10.0
        self._fps_check_timer = 0.0
        self._low_fps_samples = 0
        self._low_quality = bool(os.environ.get("GEMWHEEL_LOWPERF") == "1")

        self.wheel = None                  # در load_level ساخته می‌شود
        self.arrow = None                  # در load_level ساخته می‌شود
        self._arrow_dirty = True
        self._notch_line = None
        self._warn_color = None
        self._warn_ring = None
        self._shaft_rect = None
        self._head_tri = None
        self._head_color = None

        self._draw_static_scene()   # اجزای ثابت — یک‌بار رسم می‌شوند (کارایی)
        # ساخت اولیه: جان‌های اضافه ذخیره‌شده نباید این‌جا مصرف شوند —
        # start_game بعداً load_level را دوباره صدا می‌زند و جان‌ها پرت می‌شدند.
        self.load_level(self.level, consume_extra_lives=False)
        self._build_hud()
        self._build_pause_button()
        self._update_hud()

        self.game_manager.change_state(GameState.PLAYING)

        Clock.schedule_interval(self.update, 0)
        self.bind(size=self._on_resize)

    # ================================================================ هندسه
    def _compute_layout(self):
        """هندسه صحنه از نسبت‌های constants.py — واکنش‌گرا به اندازه پنجره."""
        w, h = Window.size
        wheel_radius = max(min(w, h) * C.WHEEL_RADIUS_RATIO, 50.0)
        cx, cy = w / 2.0, h * C.WHEEL_CENTER_Y_RATIO
        gem_size = max(w * C.GEM_SIZE_RATIO, 20.0)
        arrow_size = max(w * C.ARROW_SIZE_RATIO, 16.0)
        return {
            "width": w,
            "height": h,
            "wheel_center": (cx, cy),
            "wheel_radius": wheel_radius,
            "gem_size": gem_size,
            "arrow_size": arrow_size,
            "arrow_base": (cx, h * C.ARROW_BASE_Y_RATIO + arrow_size * 2.6),
            "target_y": cy - wheel_radius,   # لبه پایینی چرخ
        }

    def _on_resize(self, *_args):
        """بازسازی صحنه پس از تغییر اندازه پنجره دسکتاپ (رویداد نادر)."""
        new_layout = self._compute_layout()
        if (new_layout["width"], new_layout["height"]) == \
                (self._layout["width"], self._layout["height"]):
            return
        self._layout = new_layout
        self._shake_root.size = (new_layout["width"], new_layout["height"])
        self.wheel.center = self._layout["wheel_center"]
        self.wheel.radius = self._layout["wheel_radius"]
        self.arrow.start_position = self._layout["arrow_base"]
        self.arrow.target_y = self._layout["target_y"]
        if not self.arrow.is_flying:
            self.arrow.position = tuple(self.arrow.start_position)
        self._redraw_scene()

    # ============================================================ ساخت مرحله
    def load_level(self, level, consume_extra_lives=True):
        """بارگذاری کامل یک مرحله — عمومی (فاز ۳ GameManager هم صدا می‌زند).

        شامل: پیکربندی سختی، ساخت چرخ و جواهرات، پیکربندی معکوس‌شدن با
        callback رویدادها، مصرف جان‌های ذخیره‌شده، صفر کردن ردیاب‌های
        زمان/خطا/زنجیره و به‌روزرسانی HUD.
        """
        self.level = max(1, int(level))
        cfg = get_level_config(self.level)
        self.level_config = cfg
        self.tolerance = cfg["tolerance"]
        self.detector = CollisionDetector(tolerance_deg=cfg["tolerance"])

        # ردیاب‌های ستاره‌دهی — هر مرحله از صفر (سند فاز ۲ — وظیفه ۸)
        self.elapsed_time = 0.0
        self.mistakes = 0
        self._gem_streak = 0
        self._gem_streak_best = 0
        self._level_gems_broken = 0
        self.warning_blink_timer = 0.0
        self.warning_blink_state = False
        self._last_time_int = -1
        self._cancel_auto_flow()

        # جان مرحله + مصرف جان‌های ذخیره‌شده (صندوق/استریک روزانه)
        self.max_lives = cfg["lives"]
        self.lives = self.max_lives
        stored_lives = get_extra_lives() if consume_extra_lives else 0
        if stored_lives > 0:
            self.lives += stored_lives
            set_extra_lives(0)
            self._show_toast(shape_fa(FA["toast_extra_life"]))

        # پاک‌سازی رندر جواهرات مرحله قبل (در صورت وجود)
        if self.wheel is not None:
            for gem in self.wheel.gems:
                gem.clear_from_canvas(self._scene)
        # فاز ۴: پاک‌سازی ذرات مرحله قبل — هیچ ذره‌ای از مرحله قبلی نماند
        self._particles.clear_all()

        self.wheel = Wheel(center=self._layout["wheel_center"],
                           radius=self._layout["wheel_radius"],
                           rotation_speed=cfg["rotation_speed"],
                           num_slots=cfg["num_gems"])

        # معکوس‌شدن چرخ (سند فاز ۲ — وظیفه ۲) با callback رویدادها
        self.wheel.setup_reversal(
            enabled=cfg["reversal_enabled"],
            interval=cfg["reversal_interval"],
            warning_time=cfg["reversal_warning_time"],
            on_reversal=self._on_reversal,
            on_warning=self._on_reversal_warning,
        )

        # چیدمان رنگ‌ها: هر رنگ فعال حداقل یک جواهر + تکرار در صورت نیاز
        # (مرحله Boss: ۸ جواهر با ۵..۸ رنگ فعال — قابل حل، تیر رنگش را از
        #  جواهرات باقی‌مانده می‌گیرد)
        colors = self._pick_gem_colors(cfg["num_gems"], cfg["available_colors"])
        for i, name in enumerate(colors):
            gem = Gem(color_name=name,
                      base_angle=i * (360.0 / cfg["num_gems"]),
                      slot_index=i)
            self.wheel.add_gem(gem)

        # ساخت/به‌روزرسانی تیر مرحله
        if self.arrow is None:
            self.arrow = Arrow(start_position=self._layout["arrow_base"],
                               color_name=colors[0],
                               speed=C.ARROW_SPEED,
                               target_y=self._layout["target_y"])
        else:
            self.arrow.start_position = self._layout["arrow_base"]
            self.arrow.speed = C.ARROW_SPEED
            self.arrow.target_y = self._layout["target_y"]
            self.arrow.assign_color(colors[0])
            self.arrow.reset()
        self._arrow_dirty = True

        self._update_hud()
        if cfg["is_boss_level"]:
            self._show_toast(shape_fa(FA["toast_boss_level"]))
        # بازسازی کامل صحنه — چرخ با اسکین انتخابی + جواهرات کوررنگی‌آگاه (فاز ۳)
        self._redraw_scene()

    @staticmethod
    def _pick_gem_colors(n_gems, n_colors):
        """توزیع رنگ بین جواهرات: هر رنگ حداقل یک‌بار + پر کردن باقی با تکرار."""
        n_gems, n_colors = max(1, int(n_gems)), max(1, int(n_colors))
        available = random.sample(C.GEM_COLOR_ORDER, min(n_colors, len(C.GEM_COLOR_ORDER)))
        colors = list(available[:n_gems])
        if len(colors) < n_gems:  # جواهر بیشتر از رنگ → تکرار تصادفی
            colors.extend(random.choices(available, k=n_gems - len(colors)))
        random.shuffle(colors)
        return colors

    # ======================================================== حلقه بازی
    def update(self, dt):
        """حلقه اصلی گیم‌پلی — در هر فریم با dt فراخوانی می‌شود (سند فاز ۱)."""
        if dt <= 0 or self.wheel is None:
            return
        # فقط وقتی صفحه گیم‌پلی روی صحنه است: در منو/فروشگاه/تنظیمات/برد/باخت
        # نه CPU هدر برود و نه هشدار معکوس‌شدن صدا/لرزش/Toast تولید کند.
        mgr = self.manager
        if mgr is not None and mgr.current != self.name:
            return
        dt = min(dt, MAX_FRAME_DT)   # بازگشت از پس‌زمینه/فریم کند → پرش نکند
        self._update_shake(dt)
        dt = dt * self._timescale  # فقط تست هدلس — پیش‌فرض ۱.۰
        state = self.game_manager.state

        # ۰. توقف کامل در وضعیت PAUSED (فاز ۳ — دکمه توقف/رویه توقف)
        if state == GameState.PAUSED:
            return

        # ۱. به‌روزرسانی چرخش چرخ + معکوس‌شدن (در برد/باخت هم زنده می‌ماند)
        self.wheel.update(dt)

        if state == GameState.PLAYING:
            # ۲. زمان مرحله — تجمع dt (مستقل از FPS؛ دقیق برای ستاره‌دهی)
            self.elapsed_time += dt
            # ۲.ب. به‌روزرسانی سبک HUD زمان — فقط یک‌بار در ثانیه (فاز ۳)
            if int(self.elapsed_time) != self._last_time_int:
                self._last_time_int = int(self.elapsed_time)
                if getattr(self, "_hud_ready", False):
                    self._update_time_hud()
            # ۲.ج. کیفیت تطبیقی — نمونه‌برداری FPS یک‌بار در ثانیه (فاز ۴)
            self._check_adaptive_quality(dt)

            # ۳. حرکت تیر و برخورد
            if self.arrow.is_flying:
                self.arrow.update(dt)
                if self.arrow.has_reached_wheel():
                    self._resolve_hit()

            # ۴. چشمک هشدار معکوس‌شدن (هر ۰.۲ ثانیه — سند فاز ۲)
            self._update_warning_blink(dt)

        # ۵. به‌روزرسانی نمایش — فقط عناصر متغیر (بدون پاک‌کردن Canvas)
        self._update_gem_display()
        self._update_notch()
        if self._arrow_dirty or self.arrow.is_flying:
            self._update_arrow_display()
            self._arrow_dirty = False

    def _check_adaptive_quality(self, dt):
        """کیفیت تطبیقی — FPS مدت‌ها پایین → ذرات کم + لرزش خاموش (فاز ۴)."""
        if self._low_quality:
            return
        self._fps_check_timer += dt
        if self._fps_check_timer < 1.0:
            return
        self._fps_check_timer = 0.0
        try:
            fps = Clock.get_fps()
        except Exception:  # noqa: BLE001
            return
        if 0 < fps < C.PERF_FPS_THRESHOLD:
            self._low_fps_samples += 1
        else:
            self._low_fps_samples = 0
        if self._low_fps_samples >= C.PERF_LOW_FPS_SAMPLES:
            self._low_quality = True
            self._particles.set_low_quality(True)
            log.info("کیفیت تطبیقی فعال شد (FPS=%.0f) — ذرات کم/بدون لرزش", fps)

    # ============================================================ معکوس‌شدن
    def _on_reversal_warning(self):
        """callback شروع هشدار چرخ — صدا + لرزش (سند فاز ۴ — وظیفه ۷)."""
        audio.play("warning")
        haptics.vibrate_warning()
        self.game_manager.publish(EVENT_REVERSAL_WARNING, None)
        self._show_toast(shape_fa(FA["reversal_warning"]))

    def _on_reversal(self):
        """callback لحظه معکوس‌شدن — بازی بدون توقف ادامه می‌یابد.

        نکته سند فاز ۴: صدای «هشدار» در لحظه شروع هشدار (۱.۵ ثانیه قبل)
        پخش می‌شود؛ این‌جا فقط یک کلیک کوتاه برای حس لمسی لحظه معکوس.
        """
        audio.play("click")
        haptics.vibrate_short()
        self.game_manager.publish(
            EVENT_REVERSAL_DONE, {"direction": self.wheel.rotation_direction})
        self.warning_blink_state = False

    def _update_warning_blink(self, dt):
        """چشمک زرد/قرمز لبه چرخ هنگام هشدار — فرکانس ۰.۲ ثانیه (سند فاز ۲)."""
        if self.wheel.warning_active:
            self.warning_blink_timer += dt
            if self.warning_blink_timer >= C.WARNING_BLINK_INTERVAL:
                self.warning_blink_timer = 0.0
                self.warning_blink_state = not self.warning_blink_state
            self._warn_color.rgba = (WARNING_COLOR_A if self.warning_blink_state
                                     else WARNING_COLOR_B)
        else:
            self._warn_color.rgba = WARNING_OFF

    # ======================================================== برخورد
    def _gem_center(self, gem):
        """مرکز صفحه‌ای جواهر برای انتشار ذرات — از دستورات رسم موجود."""
        try:
            body = gem._instrs[2]          # (group, rotate, body, size)
            x, y = body.pos
            w, h = body.size
            return (x + w / 2.0, y + h / 2.0)
        except Exception:  # noqa: BLE001 — جواهر رسم نشده → مرکز چرخ
            return self._layout["wheel_center"]

    def screen_shake(self, intensity=None, duration=None):
        """لرزش صفحه هنگام شکستن جواهر — الگوی سند فاز ۴ (وظیفه ۳الف).

        کل صحنه با Translate جابه‌جا می‌شود (نه Screen). الگو: ۰ → +i → −i →
        +i/2 → ۰ در چهار قطعه مساوی؛ توسط update(dt) پیش می‌رود (بدون Animation).
        شروط امنیتی: کیفیت ضعیف = خاموش؛ انباشت پشت‌سرهم با cooldown مهار.
        """
        if self._low_quality:
            return
        now = Clock.get_time()
        if now - self._last_shake_time < C.SHAKE_COOLDOWN:
            return
        self._last_shake_time = now
        i = float(intensity if intensity is not None else C.SHAKE_INTENSITY)
        d = float(duration if duration is not None else C.SHAKE_DURATION)
        if d <= 0:
            return
        self._shake_t = (0.0, d, i)

    def _update_shake(self, dt):
        """پیشروی لرزش جاری — فقط تغییر x یک Translate (هزینه ناچیز)."""
        st = self._shake_t
        if st is None:
            return
        elapsed, duration, amp = st[0] + dt, st[1], st[2]
        if elapsed >= duration:
            self._reset_shake()
            return
        self._shake_t = (elapsed, duration, amp)
        seg = duration / 4.0
        k = min(int(elapsed / seg), 3)
        frac = (elapsed - k * seg) / seg
        pts = (0.0, amp, -amp, amp / 2.0, 0.0)
        self._shake_translate.x = pts[k] + (pts[k + 1] - pts[k]) * frac

    def _reset_shake(self):
        """بازگرداندن صحنه به موقعیت طبیعی (پایان لرزش/بازسازی صحنه)."""
        self._shake_t = None
        self._shake_translate.x = 0.0
        self._shake_translate.y = 0.0

    def _emit_gem_particles(self, gem):
        """انتشار ذرات رنگی در نقطه شکستن (سند فاز ۴ — وظیفه ۳ب)."""
        try:
            color = C.GEM_COLORS[gem.color_name]["rgb01"]
        except Exception:  # noqa: BLE001
            color = (1.0, 1.0, 1.0, 1.0)
        self._particles.emit(self._gem_center(gem), color)

    def _resolve_hit(self):
        """اجرای نتیجه برخورد — بر اساس قرارداد چهارحالته collision."""
        outcome, gem = self.detector.check_hit(self.wheel, self.arrow.color_name)
        # تیر بلافاصله به پایه برمی‌گردد — حس «فقط یک بار دیگر»
        self.arrow.reset()
        self._arrow_dirty = True

        if outcome == HIT_MATCH:
            # فاز ۴: مرکز جواهر «قبل از» پاک‌کردن رندر خوانده می‌شود
            gem_pos = self._gem_center(gem)
            gem.shatter()
            gem.clear_from_canvas(self._scene)
            self.wheel.remove_gem(gem)
            self.score += C.SCORE_PER_GEM
            self._gem_streak += 1
            self._gem_streak_best = max(self._gem_streak_best, self._gem_streak)
            self._level_gems_broken += 1
            # ---- حس بازی (سند فاز ۴ — وظیفه ۳ج و ۷) ----
            self._particles.emit(gem_pos,
                                 C.GEM_COLORS[gem.color_name]["rgb01"])
            self.screen_shake(intensity=C.SHAKE_INTENSITY)
            audio.play("break_gem")
            haptics.vibrate_medium()
            self.game_manager.publish(
                EVENT_GEM_BROKEN,
                {"color": gem.color_name, "score": self.score,
                 "streak": self._gem_streak})
            self._update_hud()
            self._update_live_gem_challenges()
            if self.wheel.is_empty():
                self._win()
            else:
                # رنگ تیر بعدی از بین جواهرات باقی‌مانده انتخاب می‌شود
                self.arrow.set_random_color(self.wheel.gems)
        elif outcome == HIT_DEAD_ZONE:
            # نزدیک خطوط طلایی: بدون جریمه و بدون شکستن زنجیره — شانس دوباره
            log.debug("ناحیه مرده — شلیک بدون جریمه")
        else:
            self.on_collision_fail()

    def on_collision_fail(self):
        """شلیک خطا (رنگ اشتباه/فضای خالی) — سند فاز ۲، وظیفه ۸ + صدا/لرزش فاز ۴."""
        audio.play("error")
        haptics.vibrate_error()
        self.lives -= 1
        self.mistakes += 1
        self._gem_streak = 0  # زنجیره شکستن پشت‌سرهم می‌شکند
        self.game_manager.publish(EVENT_LIFE_LOST, {"lives": self.lives})
        self._update_hud()
        if self.lives <= 0:
            self._lose()

    def _update_live_gem_challenges(self):
        """به‌روزرسانی زنده چالش‌های جواهری با هر شکستن (سند فاز ۲ — وظیفه ۷)."""
        for status in (update_daily_challenge_progress(
                            event_type="gem_total", value=1),
                       update_daily_challenge_progress(
                            event_type="gem_streak",
                            value=self._gem_streak)):
            if status.get("reward_granted"):
                self._show_toast(shape_fa(
                    FA["toast_challenge_done"]
                    % fa_num(status["reward_granted"])))
                self.game_manager.publish(
                    EVENT_CHALLENGE_COMPLETED, dict(status))

    # ======================================================== برد / باخت
    def _win(self):
        """اتمام مرحله — پیشرفت + ستاره + صندوق + چالش، سپس صفحه برد (فاز ۳)."""
        # فاز ۴: صدای برد + لرزش جشن (سند — وظیفه ۷)
        audio.play("win")
        haptics.vibrate_reward()
        stars = calculate_stars(self.level_config, self.lives,
                                self.elapsed_time, self.mistakes)

        # ۱. ستاره‌دهی با محافظت از بهترین رکورد + پاداش سکه فقط برای بهبود
        old_stars = get_level_stars(self.level)
        coins_earned = 0
        if stars > old_stars:
            set_level_stars(self.level, stars)
            coins_earned = C.STARS_REWARD_COINS.get(
                stars, C.STARS_REWARD_COINS[1]) \
                * int(self.level_config.get("reward_multiplier", 1))
            add_coins(coins_earned)
            self._show_toast(shape_fa(
                f"{FA['stars_earned']}: {fa_num(stars)}  +{fa_num(coins_earned)}"))
        self.game_manager.publish(
            EVENT_STARS_EARNED, {"level": self.level, "stars": stars,
                                 "is_best": stars > old_stars})

        # ۲. بهترین امتیاز مرحله (سند فاز ۲ — وظیفه ۸) + ثبت لیدربورد (فاز ۳)
        is_record = update_best_score(self.level, self.score)

        # ۳. رویدادهای چالش روزانه «سطح مرحله» (وظیفه ۷) — تکمیل = پاداش خودکار
        for result in apply_level_challenge_events(
                mistakes=self.mistakes, stars=stars):
            if result.get("reward_granted"):
                self._show_toast(shape_fa(
                    FA["toast_challenge_done"] % fa_num(result["reward_granted"])))
                self.game_manager.publish(
                    EVENT_CHALLENGE_COMPLETED, dict(result))

        # ۴. صندوق جایزه هر ۵ مرحله (وظیفه ۵) — نمایش پاپ‌آپ در صفحه برد (فاز ۳)
        reward_box = grant_reward_box(level=self.level)
        if reward_box is not None:
            if reward_box["type"] == "skin":
                self._show_toast(shape_fa(FA["toast_new_skin"]))
            elif reward_box["type"] == "extra_life":
                self._show_toast(shape_fa(FA["toast_extra_life"]))
            else:
                self._show_toast(shape_fa(
                    FA["toast_coins"] % fa_num(reward_box["amount"])))
            self.game_manager.publish(EVENT_CHEST_OPENED, dict(reward_box))

        # ۵. ثبت مرحله بعد — پیشرفت پایدار حتی اگر بازی بسته شود (DoD فاز ۲)
        set_current_level(self.level + 1)
        self.game_manager.publish(
            EVENT_LEVEL_WON,
            {"level": self.level, "stars": stars, "score": self.score,
             "time": round(self.elapsed_time, 2)})

        self.game_manager.change_state(GameState.WIN)
        self.last_win_data = {
            "level": self.level, "stars": stars, "score": self.score,
            "time_taken": round(self.elapsed_time, 2),
            "coins_earned": coins_earned, "is_record": is_record,
            "reward": reward_box,
        }
        log.info("مرحله %s برده شد — ستاره %s | امتیاز %s | زمان %.1f",
                 self.level, stars, self.score, self.elapsed_time)

        if self.nav is not None:
            # فاز ۳ — ناوبری به صفحه برد / داستان (هر ۱۰ مرحله)
            self._cancel_auto_flow()
            self.nav.on_win(self.last_win_data)
        else:
            # جریان قدیمی فاز ۲ — بدون UI فاز ۳ (تست هدلس خالص)
            hint = f"{FA['win_next']}  ({FA['stars_earned']}: {fa_num(stars)})"
            self._show_message(FA["win_title"], hint)
            self._auto_event = Clock.schedule_once(
                lambda _dt: self._next_level(), self._auto_next_delay)

    def _lose(self):
        """اتمام جان‌ها — ناوبری به صفحه باخت با تلاش مجدد فوری (فاز ۳)."""
        audio.play("lose")   # فاز ۴: صدای باخت (لرزش ندارد — سند)
        self.game_manager.publish(EVENT_LEVEL_LOST, {"level": self.level})
        self.game_manager.change_state(GameState.LOSE)
        self.last_lose_data = {
            "level": self.level, "score": self.score,
            "gems_left": len(self.wheel.gems),
        }
        log.info("باخت در مرحله %s — امتیاز: %s", self.level, self.score)
        if self.nav is not None:
            self._cancel_auto_flow()
            self.nav.on_lose(self.last_lose_data)
        else:
            self._show_message(FA["lose_title"], FA["lose_retry"])
            self._auto_event = Clock.schedule_once(
                lambda _dt: self._retry_level(), self._auto_retry_delay)

    def _cancel_auto_flow(self):
        """لغو جریان خودکار در دسترس (هنگام شروع مرحله تازه)."""
        if self._auto_event is not None:
            self._auto_event.cancel()
            self._auto_event = None

    def _next_level(self):
        """رفتن به مرحله بعد — امتیاز تجمعی نشست حفظ می‌شود."""
        self._cancel_auto_flow()
        if self.game_manager.state == GameState.WIN:
            self._hide_message()
            self.load_level(self.level + 1)
        self.game_manager.change_state(GameState.PLAYING)

    def _retry_level(self):
        """شروع دوباره همان مرحله — جان/زمان/خطا ریست، امتیاز تجمعی می‌ماند."""
        self._cancel_auto_flow()
        if self.game_manager.state == GameState.LOSE:
            self._hide_message()
            self.load_level(self.level)
        self.game_manager.change_state(GameState.PLAYING)

    # ============================================================ ورودی
    def try_shoot(self):
        """شلیک با کامل حس بازی (صدا + لرزش) — مشترک لمس و تست هدلس (فاز ۴)."""
        audio.play("shoot")
        haptics.vibrate_short()
        self.arrow.shoot()
        self._arrow_dirty = True

    def on_touch_down(self, touch):
        """لمس/کلیک: شلیک تیر یا رد کردن سریع پیام برد/باخت.

        فاز ۳: اول به فرزندان (دکمه توقف و...) فرصت مصرف لمس داده می‌شود
        تا لمس روی دکمه‌ها هرگز شلیک ایجاد نکند.
        """
        if super().on_touch_down(touch):
            return True
        state = self.game_manager.state
        if state == GameState.PAUSED:
            return True  # در توقف، لمس صحنه شلیک نمی‌کند
        if state == GameState.WIN:
            self._next_level()
            return True
        if state == GameState.LOSE:
            self._retry_level()
            return True
        if state == GameState.PLAYING and not self.arrow.is_flying:
            # فاز ۴: حس بازی شلیک — صدا + لرزش کوتاه (سند — وظیفه ۷)
            self.try_shoot()
            return True
        return True  # لمس در حال پرواز نادیده گرفته می‌شود

    # ============================================================ رندر
    def _redraw_scene(self):
        """بازسازی کامل صحنه — load_level و resize (فاز ۳: کوررنگی + اسکین).

        فاز ۴: رسم روی canvas «لایه لرزش» انجام می‌شود، نه خود Screen.
        """
        self._reset_shake()
        canvas = self._scene
        canvas.clear()
        if self.wheel is not None:
            for gem in self.wheel.gems:
                gem.reset_display()
        self._draw_static_scene()
        if self.wheel is not None:
            for gem in self.wheel.gems:
                gem.draw(canvas, self._layout["wheel_center"],
                         self._layout["wheel_radius"], self._layout["gem_size"],
                         colorblind=self._colorblind)
        self._build_arrow_display()
        self._arrow_dirty = True
        self._lives_drawn = None
        # جواهرها همین‌جا روی زاویه فعلی چرخ قرار می‌گیرند + قلب‌ها بلافاصله
        # دوباره رسم می‌شوند (قبلاً تا اولین برخورد بعدی غایب بودند)
        if self.wheel is not None:
            self._update_gem_display()
        self._update_hearts()

    def _draw_static_scene(self):
        """رسم اجزای ثابت صحنه — با اسکین انتخابی چرخ (فاز ۳ 3.13)."""
        from src.constants import SKINS
        from src.core.shop import get_equipped_id
        try:
            skin = SKINS.get(get_equipped_id(get_default_manager(), "wheel"),
                             SKINS["wheel_classic"])
        except Exception:  # noqa: BLE001 — اسکین هرگز نباید رندر را بشکند
            skin = SKINS["wheel_classic"]
        ring_rgb = skin.get("ring", C.GOLD_RGB)
        ring_dark_rgb = skin.get("ring_dark", C.GOLD_DARK_RGB)
        separator_rgb = skin.get("separator", C.GOLD_SEPARATOR_RGB)

        cx, cy = self._layout["wheel_center"]
        r = self._layout["wheel_radius"]
        hub = r * C.CENTER_GEM_RADIUS_RATIO
        canvas = self._scene   # لایه صحنه (canvas.before لایه لرزش)

        # بدنه چرخ — حلقه با رنگ اسکین (Line + Ellipse طبق سند فاز ۱)
        canvas.add(Color(*ring_rgb))
        canvas.add(Line(circle=(cx, cy, r), width=max(2.0, r * 0.05)))
        canvas.add(Color(*ring_dark_rgb))
        canvas.add(Line(circle=(cx, cy, r * 0.82), width=1.2))

        # حلقه هشدار معکوس‌شدن — فقط هنگام warning_active روشن می‌شود (فاز ۲)
        self._warn_color = Color(*WARNING_OFF)
        canvas.add(self._warn_color)
        self._warn_ring = Line(circle=(cx, cy, r * 1.12), width=max(3.0, r * 0.07))
        canvas.add(self._warn_ring)

        # نگین مرکزی
        canvas.add(Color(*C.CENTER_GEM_BLUE_RGB))
        canvas.add(Ellipse(pos=(cx - hub, cy - hub),
                           size=(2 * hub, 2 * hub)))

        # علامت جهت چرخش — خط چرخان (دید جهت و سرعت چرخش)
        canvas.add(Color(*separator_rgb))
        self._notch_line = Line(points=(cx, cy, cx, cy + r * 0.78), width=2.0)
        canvas.add(self._notch_line)

    def _build_arrow_display(self):
        """ساخت دستورات رسم تیر — ساقه با اسکین انتخابی + نوک رنگ هدف (فاز ۳)."""
        from src.constants import SKINS
        from src.core.shop import get_equipped_id
        try:
            skin = SKINS.get(get_equipped_id(get_default_manager(), "arrow"), {})
        except Exception:  # noqa: BLE001
            skin = {}
        shaft_rgb = tuple(skin.get("shaft", FALLBACK_SHAFT_RGB))

        group = InstructionGroup()
        group.add(Color(*shaft_rgb))                  # ساقه — اسکین فاز ۳
        self._shaft_rect = Rectangle(pos=(0, 0), size=(1, 1))
        group.add(self._shaft_rect)
        self._head_color = Color(*C.GEM_COLORS[self.arrow.color_name]["rgb01"])
        group.add(self._head_color)                    # نوک با رنگ جاری تیر
        self._head_tri = Triangle(points=(0, 0, 0, 0, 0, 0))
        group.add(self._head_tri)
        self._scene.add(group)   # لایه صحنه
        self._arrow_dirty = True

    def _update_arrow_display(self):
        """به‌روزرسانی نمایش تیر — فقط هنگام پرواز یا تغییر رنگ."""
        s = self._layout["arrow_size"]
        x, y = self.arrow.position        # نوک تیر
        half_w, head_h = s * 0.55, s * 1.1
        shaft_w, shaft_h = s * 0.28, s * 1.4
        self._head_tri.points = (x, y, x - half_w, y - head_h, x + half_w, y - head_h)
        self._head_color.rgba = tuple(C.GEM_COLORS[self.arrow.color_name]["rgb01"])
        self._shaft_rect.pos = (x - shaft_w / 2.0, y - head_h - shaft_h)
        self._shaft_rect.size = (shaft_w, shaft_h)

    def _update_gem_display(self):
        """به‌روزرسانی موقعیت جواهرات چرخان — فقط تغییر خصوصیت‌ها."""
        wheel_angle = self.wheel.current_angle
        center = self._layout["wheel_center"]
        radius = self._layout["wheel_radius"]
        for gem in self.wheel.gems:
            gem.update_display(wheel_angle, center, radius)

    def _update_notch(self):
        """چرخاندن خط علامت جهت با زاویه فعلی چرخ."""
        cx, cy = self._layout["wheel_center"]
        r = self._layout["wheel_radius"] * 0.78
        ex, ey = polar_to_cartesian((cx, cy), r, self.wheel.current_angle)
        self._notch_line.points = (cx, cy, ex, ey)

    # ============================================================ HUD
    def _build_hud(self):
        """برچسب‌های امتیاز/جان/مرحله/زمان + پیام برد/باخت + Toast فاز ۲."""
        # ردیف ۱: دکمه توقف (چپ) + قلب‌ها (وسط)؛ ردیف ۲: مرحله (چپ) و امتیاز
        # (راست)؛ ردیف ۳: زمان — هیچ‌کدام با دکمه توقف/قلب‌ها هم‌پوشانی ندارند.
        self._lbl_score = Label(font_name=FONT_NAME, font_size=dp(HUD_FONT_SIZE_DP),
                                color=HUD_TEXT_COLOR,
                                pos_hint={"right": 0.97, "top": 0.895})
        self._lbl_lives = Label(font_name=FONT_NAME, font_size=dp(HUD_FONT_SIZE_DP),
                                color=HUD_TEXT_COLOR,
                                pos_hint={"center_x": 0.5, "top": 0.98})
        self._lbl_level = Label(font_name=FONT_NAME, font_size=dp(HUD_FONT_SIZE_DP),
                                color=HUD_TEXT_COLOR,
                                pos_hint={"x": 0.03, "top": 0.895})
        self._lbl_time = Label(font_name=FONT_NAME, font_size=dp(HUD_FONT_SIZE_DP - 3),
                               color=HUD_TEXT_COLOR,
                               pos_hint={"x": 0.03, "top": 0.86})
        self._msg_title = Label(font_name=FONT_NAME, font_size=dp(MESSAGE_FONT_SIZE_DP),
                                color=C.GOLD_RGB, bold=True,
                                pos_hint={"center_x": 0.5, "center_y": 0.55},
                                opacity=0)
        self._msg_hint = Label(font_name=FONT_NAME, font_size=dp(HINT_FONT_SIZE_DP),
                               color=HUD_TEXT_COLOR,
                               pos_hint={"center_x": 0.5, "center_y": 0.48},
                               opacity=0)
        self._lbl_toast = Label(font_name=FONT_NAME, font_size=dp(TOAST_FONT_SIZE_DP),
                                color=C.GOLD_RGB,
                                pos_hint={"center_x": 0.5, "center_y": 0.30},
                                opacity=0)
        for lbl in (self._lbl_score, self._lbl_lives, self._lbl_level,
                    self._lbl_time, self._msg_title, self._msg_hint,
                    self._lbl_toast):
            self._fit_label(lbl)
            self._shake_root.add_widget(lbl)   # فاز ۴ — داخل لایه لرزش
        self._hud_ready = True

    @staticmethod
    def _fit_label(lbl):
        """اندازه برچسب = اندازه متن آن.

        بدون این کار Label با size_hint پیش‌فرض (1,1) کل لایه را می‌گیرد و
        pos_hint فقط آن را جابه‌جا می‌کند، پس متن همه برچسب‌ها وسط صفحه روی هم
        می‌افتاد (باگ پنهان پشت باگ نامرئی‌شدن HUD).
        """
        lbl.size_hint = (None, None)
        lbl.bind(texture_size=lambda inst, value: setattr(inst, "size", value))
        return lbl

    def _update_hud(self):
        """به‌روزرسانی متن HUD — فقط پس از ساخت کامل HUD (گارد init)."""
        if not getattr(self, "_hud_ready", False):
            return  # load_level در ابتدای init هنوز HUD ندارد
        self._lbl_score.text = shape_fa(f"{FA['hud_score']}: {fa_num(self.score)}")
        # فاز ۳ (وظیفه ۳.۴): جان‌ها با قلب نمایش داده می‌شوند، نه متن
        self._lbl_lives.text = ""
        self._lbl_level.text = shape_fa(f"{FA['hud_stage']}: {fa_num(self.level)}")
        self._update_time_hud()
        self._update_hearts()

    def _update_time_hud(self):
        """نمایش زمان مرحله — به‌روزرسانی سبک (فقط متن) در هر فریم."""
        minutes, seconds = divmod(int(self.elapsed_time), 60)
        self._lbl_time.text = shape_fa(
            f"{FA['hud_time']}: {fa_num(minutes)}:{fa_num(f'{seconds:02d}')}")

    def _show_message(self, title, hint):
        """نمایش پیام برد/باخت در مرکز صفحه."""
        self._msg_title.text = shape_fa(title)
        self._msg_hint.text = shape_fa(hint)
        self._msg_title.opacity = 1
        self._msg_hint.opacity = 1

    def _hide_message(self):
        """پنهان‌کردن پیام برد/باخت."""
        self._msg_title.opacity = 0
        self._msg_hint.opacity = 0

    def _show_toast(self, text):
        """اعلان گذرای فاز ۲ (صندوق/روزانه/چالش/هشدار) — محو خودکار."""
        if not getattr(self, "_hud_ready", False):
            log.info("TOAST(بدون HUD): %s", text)
            return
        self._lbl_toast.text = text
        self._lbl_toast.opacity = 1
        if self._toast_event is not None:
            self._toast_event.cancel()   # Toast قبلی نباید این یکی را زودتر ببندد
        self._toast_event = Clock.schedule_once(self._hide_toast,
                                                C.TOAST_DURATION)

    def _hide_toast(self, *_args):
        """محو کردن Toast."""
        self._lbl_toast.opacity = 0

    # ==================================================== فاز ۳ — قلب‌های جان
    def _update_hearts(self):
        """نمایش جان‌ها به‌صورت قلب — بازسازی فقط هنگام تغییر (سند 3.4)."""
        state_key = (self.lives, self.max_lives)
        if self._lives_drawn == state_key:
            return
        self._lives_drawn = state_key
        if self._hearts_group is not None:
            try:
                self._scene.remove(self._hearts_group)
            except (ValueError, AttributeError):
                pass  # صحنه قبلاً پاک شده — بی‌خطر
        from kivy.core.window import Window
        if Window is None:
            return
        group = InstructionGroup()
        w, h = Window.size
        size = max(w * C.HEART_SIZE_RATIO, 14.0)
        gap = size * 1.55
        total_w = self.max_lives * gap
        y = h - size * 1.35
        for i in range(self.max_lives):
            hx = w / 2.0 - total_w / 2.0 + i * gap + gap / 2.0
            filled = i < self.lives
            group.add(Color(*(C.HEART_RED_RGB if filled
                              else C.HEART_EMPTY_RGB)))
            r = size * 0.30
            group.add(Ellipse(pos=(hx - r - size * 0.14, y),
                              size=(2 * r, 2 * r)))
            group.add(Ellipse(pos=(hx + size * 0.14 - r, y),
                              size=(2 * r, 2 * r)))
            group.add(Triangle(points=(
                hx - size * 0.46, y + size * 0.12,
                hx + size * 0.46, y + size * 0.12,
                hx, y - size * 0.55)))
        self._hearts_group = group
        self._scene.add(group)

    # ==================================================== فاز ۳ — توقف
    def _build_pause_button(self):
        """دکمه توقف گوشه بالا-چپ (سند 3.4) — با fallback بدون KivyMD."""
        try:
            from kivymd.uix.button import MDIconButton
            self._btn_pause = MDIconButton(
                icon="pause", theme_icon_color="Custom",
                icon_color=HUD_TEXT_COLOR, icon_size=sp(24),
                pos_hint={"x": 0.005, "top": 0.975},
                on_release=lambda *_: self._toggle_pause())
        except Exception:  # noqa: BLE001 — fallback دسکتاپ/تست
            from kivy.uix.button import Button
            self._btn_pause = Button(
                text="||", size_hint=(None, None), size=(dp(44), dp(44)),
                pos_hint={"x": 0.005, "top": 0.975},
                background_normal="", background_color=(0.08, 0.18, 0.38, 0.8),
                on_release=lambda *_: self._toggle_pause())
        self.add_widget(self._btn_pause)

    def _toggle_pause(self):
        """توقف/ادامه — وضعیت PAUSED حلقه را کامل فریز می‌کند (فاز ۳)."""
        state = self.game_manager.state
        if state == GameState.PLAYING:
            self.game_manager.pause_game()
            self._show_pause_overlay()
        elif state == GameState.PAUSED:
            self.game_manager.resume_game()
            self._hide_pause_overlay()

    def _show_pause_overlay(self):
        """رویه توقف با دکمه‌های ادامه/خروج به منو (سند 3.4)."""
        if self._pause_overlay is not None:
            return
        try:
            from kivymd.uix.button import MDFlatButton, MDRaisedButton
            from kivymd.uix.card import MDCard
            from kivymd.uix.label import MDLabel
            from kivymd.uix.boxlayout import MDBoxLayout
            card = MDCard(orientation="vertical", radius=[dp(16)],
                          md_bg_color=(0.07, 0.15, 0.30, 0.96),
                          padding=dp(18), spacing=dp(12),
                          size_hint=(0.7, None), height=dp(240),
                          pos_hint={"center_x": 0.5, "center_y": 0.5},
                      elevation=0)
            title = MDLabel(text=shape_fa(FA["pause_title"]), halign="center",
                            font_name=FONT_NAME, bold=True, font_size=sp(24),
                            theme_text_color="Custom", text_color=C.GOLD_RGB)
            resume = MDRaisedButton(
                text=shape_fa(FA["pause_resume"]), font_name=FONT_NAME,
                md_bg_color=(0.16, 0.42, 0.80, 1.0),
                size_hint=(0.78, None), height=dp(50),
                pos_hint={"center_x": 0.5},
                on_release=lambda *_: self._toggle_pause(),
                elevation=0)
            exit_btn = MDFlatButton(
                text=shape_fa(FA["pause_exit"]), font_name=FONT_NAME,
                theme_text_color="Custom", text_color=HUD_TEXT_COLOR,
                size_hint=(None, None), size=(dp(170), dp(44)),
                pos_hint={"center_x": 0.5},
                on_release=lambda *_: self._exit_to_menu())
            for wdg in (title, resume, exit_btn):
                card.add_widget(wdg)
            self._pause_overlay = card
            self._shake_root.add_widget(card)   # فاز ۴ — داخل لایه لرزش
        except Exception:  # noqa: BLE001 — بدون KivyMD فقط وضعیت فریز می‌شود
            log.warning("رویه توقف بدون KivyMD نمایش داده نشد")

    def _hide_pause_overlay(self):
        """پنهان‌کردن رویه توقف."""
        if self._pause_overlay is not None:
            try:
                self._shake_root.remove_widget(self._pause_overlay)
            except Exception:  # noqa: BLE001
                pass
            self._pause_overlay = None

    def _exit_to_menu(self):
        """خروج به منو از حالت توقف — جریان کامل ناوبری فاز ۳."""
        self._hide_pause_overlay()
        if self.game_manager.state == GameState.PAUSED:
            self.game_manager.resume_game()
        if self.nav is not None:
            self.nav.go_to_menu()

    # ==================================================== فاز ۳ — کوررنگی
    def set_colorblind(self, value):
        """اعمال آنی حالت کوررنگی روی جواهرات (سند 3.10 — فقط بصری)."""
        value = bool(value)
        if value == self._colorblind:
            return
        self._colorblind = value
        if self.wheel is None:
            return
        center = self._layout["wheel_center"]
        radius = self._layout["wheel_radius"]
        size = self._layout["gem_size"]
        for gem in self.wheel.gems:
            gem.redraw(self._scene, center, radius, size, value)
        self._update_gem_display()

    # ============================================================ گزارش تست
    def progression_summary(self):
        """خلاصه پیشرفت برای گزارش تست هدلس — بدون دست‌کاری وضعیت."""
        from src.storage import (get_best_score, get_player_coins,
                                 get_total_stars)
        challenge = check_daily_challenge()
        return {
            "level": self.level,
            "stars": get_level_stars(self.level),
            "best_score": get_best_score(self.level),
            "coins": get_player_coins(),
            "total_stars": get_total_stars(),
            "challenge": challenge,
        }
