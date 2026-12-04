# -*- coding: utf-8 -*-
"""صفحه برد — پیاده‌سازی کامل فاز ۳ (وظیفه ۵ سند).

اجزا (سند فاز ۳):
    * عنوان «بردی!» با انیمیشن بزرگ‌نمایی
    * ۳ ستاره که یکی‌یکی با تأخیر پر می‌شوند (StarDisplay)
    * امتیاز با انیمیشن شمارش افزایشی + زمان اتمام مرحله
    * نشان «رکورد جدید!» هنگام شکستن رکورد
    * دکمه «مرحله بعد» بزرگ + «تلاش مجدد» (بهبود رکورد) + «منو» کوچک‌تر
    * پاپ‌آپ صندوق جایزه اگر این مرحله صندوق داده باشد (وظیفه ۵)
    * جرقه‌های طلایی ساده برای ۳ ستاره کامل
"""

import os
import random

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage
from kivy.metrics import dp, sp
from kivy.uix.screenmanager import Screen

from src.config import FONT_NAME, IMAGES_DIR
from src.constants import (GOLD_RGB, UI_BLUE_RGB, UI_SUCCESS_RGB,
                           UI_WHITE_RGB, WIN_SPARKLE_COUNT)
from src.strings_fa import FA
from src.utils.text_utils import fa_num, shape_fa

try:
    from kivymd.uix.button import MDRaisedButton, MDFlatButton
    from kivymd.uix.floatlayout import MDFloatLayout
    from kivymd.uix.label import MDLabel
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001
    _KIVYMD_OK = False

WIN_BG_PATH = os.path.join(IMAGES_DIR, "backgrounds", "win_bg.png")
if not os.path.exists(WIN_BG_PATH):
    WIN_BG_PATH = None


class WinScreen(Screen):
    """صفحه پیروزی — حس رضایت و «فقط یک مرحله دیگر»."""

    SCREEN_NAME = "win"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._data = None
        self._bg = None
        self._sparkles = []
        if _KIVYMD_OK:
            self._build_ui()

    # ------------------------------------------------------------ ساخت UI
    def _build_ui(self):
        root = MDFloatLayout()
        self.add_widget(root)
        self._root = root

        # پس‌زمینه — ویجت فرزند اول (رفع باگ pop_state روی canvas.before)
        from src.utils.ui_utils import BackgroundWidget
        self._bg = BackgroundWidget(
            texture=(CoreImage(WIN_BG_PATH).texture
                     if WIN_BG_PATH else None),
            color=None if WIN_BG_PATH else (0.45, 0.36, 0.08, 1.0))
        root.add_widget(self._bg)

        # عنوان «بردی!»
        self._title = MDLabel(text="", halign="center", bold=True,
                              font_name=FONT_NAME, font_size=sp(40),
                              theme_text_color="Custom", text_color=GOLD_RGB,
                              size_hint=(1.0, None), height=dp(60),
                              pos_hint={"center_x": 0.5, "top": 0.93})

        # ستاره‌ها (StarDisplay — وظیفه ۱۰)
        from src.widgets.star_display import StarDisplay
        self._stars = StarDisplay(star_size=dp(46),
                                  pos_hint={"center_x": 0.5, "top": 0.76})

        # نشان رکورد جدید
        self._record = MDLabel(text=shape_fa(FA["new_record"]), halign="center",
                               bold=True, font_name=FONT_NAME, font_size=sp(18),
                               theme_text_color="Custom",
                               text_color=(1.0, 0.55, 0.10, 1.0),
                               size_hint=(1.0, None), height=dp(30),
                               pos_hint={"center_x": 0.5, "top": 0.665},
                               opacity=0)

        # امتیاز با شمارش افزایشی + زمان (سند فاز ۳)
        from src.widgets.coin_display import CoinDisplay
        self._score = CoinDisplay(icon_name="star",
                                  pos_hint={"center_x": 0.5, "top": 0.60})
        self._time_lbl = MDLabel(text="", halign="center", font_name=FONT_NAME,
                                 font_size=sp(15),
                                 theme_text_color="Custom",
                                 text_color=UI_WHITE_RGB,
                                 size_hint=(1.0, None), height=dp(26),
                                 pos_hint={"center_x": 0.5, "top": 0.545})

        # دکمه‌ها
        self._btn_next = MDRaisedButton(
            text=shape_fa(FA["btn_next_level"]), font_name=FONT_NAME,
            font_size=sp(19), md_bg_color=UI_SUCCESS_RGB,
            size_hint=(0.62, None), height=dp(58),
            pos_hint={"center_x": 0.5, "center_y": 0.30},
            on_release=lambda *_: self._go_next(),
            elevation=0)
        self._btn_retry = MDRaisedButton(
            text=shape_fa(FA["btn_retry"]), font_name=FONT_NAME,
            md_bg_color=UI_BLUE_RGB,
            size_hint=(0.5, None), height=dp(50),
            pos_hint={"center_x": 0.5, "center_y": 0.185},
            on_release=lambda *_: self._go_retry(),
            elevation=0)
        self._btn_menu = MDFlatButton(
            text=shape_fa(FA["btn_menu"]), font_name=FONT_NAME,
            theme_text_color="Custom", text_color=UI_WHITE_RGB,
            size_hint=(None, None), size=(dp(140), dp(44)),
            pos_hint={"center_x": 0.5, "y": 0.02},
            on_release=lambda *_: self._go_menu())

        for widget in (self._title, self._stars, self._record, self._score,
                       self._time_lbl, self._btn_next, self._btn_retry,
                       self._btn_menu):
            root.add_widget(widget)

    # ------------------------------------------------------------ داده
    def setup(self, level, stars, score, time_taken, coins_earned=0,
              is_record=False, reward=None):
        """دریافت نتیجه مرحله از GameManager (سند فاز ۳ — وظیفه ۹)."""
        self._data = {"level": level, "stars": stars, "score": score,
                      "time": time_taken, "coins": coins_earned,
                      "is_record": is_record, "reward": reward}
        if not _KIVYMD_OK:
            return
        self._title.text = shape_fa(FA["win_stage_done"] % fa_num(level))
        self._record.opacity = 1 if is_record else 0
        self._score.set_value(score)          # شمارش افزایشی (سند فاز ۳)
        self._time_lbl.text = shape_fa(
            FA["win_time_fmt"] % fa_num(f"{time_taken:.1f}"))
        if coins_earned:
            self._time_lbl.text += shape_fa(
                "   " + FA["win_coins_fmt"] % fa_num(coins_earned))
        self._stars.reset()
        self._stars.show(stars)
        self._animate_title()
        self._clear_sparkles()
        if stars >= 3:
            Clock.schedule_once(lambda _dt: self._spawn_sparkles(), 1.6)
        if reward:
            self._show_reward_popup(reward)

    def _animate_title(self):
        """انیمیشن بزرگ‌نمایی عنوان (سند فاز ۳ — وظیفه ۵)."""
        self._title.opacity = 0
        self._title.font_size = sp(20)
        anim = Animation(opacity=1.0, d=0.2) + \
            Animation(font_size=sp(40), d=0.35, t="out_back")
        anim.start(self._title)

    # ------------------------------------------------------------ صندوق جایزه
    def _show_reward_popup(self, reward):
        """پاپ‌آپ صندوق جایزه با انیمیشن باز شدن (سند فاز ۳ — وظیفه ۵).

        فاز ۴ (سند — وظیفه ۷): صدای جایزه هنگام نمایش صندوق پخش می‌شود.
        """
        from src.widgets.reward_box import RewardBoxPopup
        popup = RewardBoxPopup()
        popup.set_reward(reward)
        Clock.schedule_once(self._open_reward_with_sound, 1.0)
        self._pending_reward_popup = popup

    def _open_reward_with_sound(self, _dt):
        """باز کردن صندوق + صدای جایزه (سند فاز ۴ — win_screen وظیفه ۷)."""
        popup = getattr(self, "_pending_reward_popup", None)
        if popup is None:
            return
        try:
            from src.audio_manager import audio
            audio.play("reward")
        except Exception:  # noqa: BLE001 — صدا هرگز صفحه برد را نمی‌شکند
            pass
        popup.open_with_animation()

    # ------------------------------------------------------------ جرقه‌های ۳ ستاره
    def _clear_sparkles(self):
        for star in self._sparkles:
            self._root.remove_widget(star)
        self._sparkles = []

    def _spawn_sparkles(self):
        """جرقه‌های طلایی ساده برای ۳ ستاره — سبک (سند فاز ۳)."""
        if not _KIVYMD_OK:
            return
        from kivymd.uix.label import MDIcon
        self._clear_sparkles()
        for i in range(WIN_SPARKLE_COUNT):
            star = MDIcon(icon="star", theme_text_color="Custom",
                          text_color=GOLD_RGB, font_size=sp(16),
                          size_hint=(None, None), size=(dp(20), dp(20)),
                          pos_hint={"center_x": random.uniform(0.15, 0.85),
                                    "center_y": random.uniform(0.25, 0.7)},
                          opacity=0)
            self._root.add_widget(star)
            self._sparkles.append(star)
            anim = Animation(opacity=0.9, d=0.25) + \
                Animation(opacity=0, d=0.8)
            anim.repeat = True
            anim.start(star)

    # ------------------------------------------------------------ ناوبری
    def _app(self):
        from kivymd.app import MDApp
        return MDApp.get_running_app()

    def _go_next(self):
        if self._data:
            self._app().nav.next_level(self._data["level"])

    def _go_retry(self):
        """تلاش مجدد برای بهبود رکورد (سند فاز ۳ — وظیفه ۵)."""
        if self._data:
            self._app().nav.start_game(self._data["level"])

    def _go_menu(self):
        self._app().nav.go_to_menu()
