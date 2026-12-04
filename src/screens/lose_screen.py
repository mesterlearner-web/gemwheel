# -*- coding: utf-8 -*-
"""صفحه باخت — پیاده‌سازی کامل فاز ۳ (وظیفه ۶ سند).

اصول حیاتی سند فاز ۳:
    * زمان انتظار صفر برای تلاش مجدد (دکمه از همان لحظه فعال است)
    * دکمه «تلاش مجدد» بزرگ (۶۰٪ عرض) در مرکز با انیمیشن ضربان
    * هیچ تبلیغ یا وقفه‌ای بین باخت و تلاش مجدد نیست
    * لحن ملایم عنوان + پیام انگیزشی تصادفی («نزدیک بود!»)
    * نمایش بهترین رکورد + پیشرفت مرحله (جواهرات باقی‌مانده)
"""

import os
import random

from kivy.animation import Animation
from kivy.core.image import Image as CoreImage
from kivy.metrics import dp, sp
from kivy.uix.screenmanager import Screen

from src.config import FONT_NAME, IMAGES_DIR
from src.constants import UI_BLUE_RGB, UI_WHITE_RGB
from src.storage import get_best_score
from src.strings_fa import LOSE_MOTIVATION_LINES, FA
from src.utils.text_utils import fa_num, shape_fa

try:
    from kivymd.uix.button import MDRaisedButton, MDFlatButton
    from kivymd.uix.floatlayout import MDFloatLayout
    from kivymd.uix.label import MDLabel
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001
    _KIVYMD_OK = False


class LoseScreen(Screen):
    """صفحه باخت — «فقط یک بار دیگر» بدون هیچ اصطکاکی."""

    SCREEN_NAME = "lose"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._data = None
        self._bg = None
        self._heart_anim = None
        if _KIVYMD_OK:
            self._build_ui()

    # ------------------------------------------------------------ ساخت UI
    def _build_ui(self):
        root = MDFloatLayout()
        self.add_widget(root)
        self._root = root

        # پس‌زمینه — ویجت فرزند اول (رفع باگ pop_state روی canvas.before)
        from src.utils.ui_utils import BackgroundWidget
        lose_bg = os.path.join(IMAGES_DIR, "backgrounds", "lose_bg.png")
        self._bg = BackgroundWidget(
            texture=(CoreImage(lose_bg).texture
                     if os.path.exists(lose_bg) else None),
            color=None if os.path.exists(lose_bg) else (0.42, 0.12, 0.10, 1.0))
        root.add_widget(self._bg)

        self._title = MDLabel(text="", halign="center", bold=True,
                              font_name=FONT_NAME, font_size=sp(36),
                              theme_text_color="Custom",
                              text_color=(1.0, 0.9, 0.85, 1.0),
                              size_hint=(1.0, None), height=dp(54),
                              pos_hint={"center_x": 0.5, "top": 0.90})
        self._info = MDLabel(text="", halign="center", font_name=FONT_NAME,
                             font_size=sp(15),
                             theme_text_color="Custom",
                             text_color=UI_WHITE_RGB,
                             size_hint=(1.0, None), height=dp(30),
                             pos_hint={"center_x": 0.5, "top": 0.83})
        self._motivation = MDLabel(text="", halign="center", bold=True,
                                   font_name=FONT_NAME, font_size=sp(18),
                                   theme_text_color="Custom",
                                   text_color=(1.0, 0.8, 0.45, 1.0),
                                   size_hint=(1.0, None), height=dp(30),
                                   pos_hint={"center_x": 0.5, "top": 0.76})

        # دکمه تلاش مجدد — ۶۰٪ عرض، مرکز، ضربان، صفر انتظار (سند فاز ۳)
        self._btn_retry = MDRaisedButton(
            text=shape_fa(FA["lose_retry"]), font_name=FONT_NAME,
            font_size=sp(21), md_bg_color=UI_BLUE_RGB,
            size_hint=(0.6, None), height=dp(64),
            pos_hint={"center_x": 0.5, "center_y": 0.48},
            on_release=lambda *_: self._go_retry(),
            elevation=0)

        self._btn_menu = MDFlatButton(
            text=shape_fa(FA["btn_menu"]), font_name=FONT_NAME,
            theme_text_color="Custom", text_color=UI_WHITE_RGB,
            size_hint=(None, None), size=(dp(130), dp(44)),
            pos_hint={"center_x": 0.5, "y": 0.02},
            on_release=lambda *_: self._go_menu())

        for widget in (self._title, self._info, self._motivation,
                       self._btn_retry, self._btn_menu):
            root.add_widget(widget)

    # ------------------------------------------------------------ داده
    def setup(self, level, score, gems_left=0):
        """دریافت نتیجه باخت از GameManager (سند فاز ۳ — وظیفه ۹)."""
        self._data = {"level": level, "score": score, "gems_left": gems_left}
        if not _KIVYMD_OK:
            return
        self._title.text = shape_fa(FA["lose_title"])
        best = get_best_score(level)
        info = shape_fa(FA["lose_gems_left"] % fa_num(gems_left))
        if best > 0:
            info += shape_fa("   |   " + FA["lose_best_fmt"] % fa_num(best))
        self._info.text = info
        self._motivation.text = shape_fa(random.choice(LOSE_MOTIVATION_LINES))
        self._start_heartbeat()

    def _start_heartbeat(self):
        """ضربان دکمه تلاش مجدد — حس «همین حالا دوباره» (سند فاز ۳)."""
        normal, pulse = dp(64), dp(70)
        if self._heart_anim is not None:
            self._heart_anim.cancel(self._btn_retry)
        anim = Animation(height=pulse, d=0.5, t="in_out_sine") + \
            Animation(height=normal, d=0.5, t="in_out_sine")
        anim.repeat = True
        self._heart_anim = anim
        anim.start(self._btn_retry)

    # ------------------------------------------------------------ ناوبری
    def _app(self):
        from kivymd.app import MDApp
        return MDApp.get_running_app()

    def _go_retry(self):
        """تلاش مجدد فوری — بدون انتظار، بدون تبلیغ (سند فاز ۳)."""
        if self._data:
            self._app().nav.start_game(self._data["level"])

    def _go_menu(self):
        if self._heart_anim is not None:
            self._heart_anim.cancel(self._btn_retry)
        self._app().nav.go_to_menu()
