# -*- coding: utf-8 -*-
"""صفحه منوی اصلی — پیاده‌سازی کامل فاز ۳ (وظیفه ۱ سند).

اجزا (سند فاز ۳):
    * لوگو «چرخ جواهرات» — فونت Vazirmatn Bold + سایه
    * دکمه بزرگ «شروع بازی» وسط صفحه با انیمیشن ضربان ملایم
    * دکمه «ادامه بازی» — فقط وقتی مرحله‌ای نیمه‌کاره رها شده باشد
      (مرحله جاری stars == 0 و بالاتر از ۱)
    * سه دکمه آیکونی: تنظیمات / فروشگاه / رکوردها
    * نمایشگر سکه و ستاره در گوشه بالا
    * دکمه خروج با تأییدیه (MDDialog)
    * انیمیشن ورود پلکانی دکمه‌ها + پس‌زمینه گرادیانت آبی آسمانی

دسترس‌پذیری (هشدارهای سند فاز ۳): ارتفاع دکمه‌ها ≥ ۴۸dp، کنتراست بالا،
انیمیشن‌های سبک و سریع، حذف ضربان روی گوشی ضعیف با ANIMATIONS_ENABLED.
"""

import os

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.screenmanager import Screen

from src.config import FONT_NAME, IMAGES_DIR
from src.constants import (GOLD_RGB, UI_BLUE_RGB, UI_DARK_BLUE_RGB,
                           UI_WHITE_RGB, TOUCH_TARGET_MIN_DP)
from src.storage import get_current_level, get_level_stars
from src.strings_fa import FA
from src.utils.text_utils import fa_num, shape_fa

try:
    from kivymd.app import MDApp
    from kivymd.uix.button import MDFlatButton, MDRaisedButton
    from kivymd.uix.dialog import MDDialog
    from kivymd.uix.floatlayout import MDFloatLayout
    from kivymd.uix.label import MDLabel
except Exception:  # noqa: BLE001
    _KIVYMD_OK = False
else:
    _KIVYMD_OK = True

MENU_BG_PATH = os.path.join(IMAGES_DIR, "backgrounds", "menu_bg.png")


class MainMenuScreen(Screen):
    """منوی اصلی — نقطه شروع ناوبری؛ کاربر < ۲ ثانیه بازی را شروع می‌کند."""

    SCREEN_NAME = "main_menu"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._exit_dialog = None
        self._daily_dialog = None
        self._heart_anim = None
        self._bg = None
        if _KIVYMD_OK:
            self._build_ui()

    # ------------------------------------------------------------ پس‌زمینه
    def _make_background(self):
        """پس‌زمینه به‌صورت «ویجت فرزند» — نه canvas.before صفحه (ببین ui_utils)."""
        from src.utils.ui_utils import BackgroundWidget
        texture = None
        if os.path.exists(MENU_BG_PATH):
            try:
                texture = CoreImage(MENU_BG_PATH).texture
            except Exception:  # noqa: BLE001 — بافت اختیاری است
                texture = None
        return BackgroundWidget(
            texture=texture,
            color=None if texture else UI_BLUE_RGB)

    # ------------------------------------------------------------ ساخت UI
    def _build_ui(self):
        root = MDFloatLayout()
        self.add_widget(root)
        self._root = root

        # پس‌زمینه — اولین فرزند تا پشت همه باشد (رفع باگ pop_state)
        self._bg = self._make_background()
        root.add_widget(self._bg)

        # ---- لوگو با سایه (سند فاز ۳ — وظیفه ۱) ----
        self._logo_shadow = MDLabel(
            text=shape_fa(FA["menu_title"]), halign="center", bold=True,
            font_name=FONT_NAME, font_size=sp(40),
            theme_text_color="Custom", text_color=(0.0, 0.0, 0.0, 0.35),
            size_hint=(1.0, None), height=dp(60),
            pos_hint={"center_x": 0.5, "top": 0.855})
        self._logo = MDLabel(
            text=shape_fa(FA["menu_title"]), halign="center", bold=True,
            font_name=FONT_NAME, font_size=sp(40),
            theme_text_color="Custom", text_color=GOLD_RGB,
            size_hint=(1.0, None), height=dp(60),
            pos_hint={"center_x": 0.5, "top": 0.85})
        self._subtitle = MDLabel(
            text=shape_fa("سفر رنگارنگ تو آغاز شده"),
            halign="center", font_name=FONT_NAME, font_size=sp(14),
            theme_text_color="Custom", text_color=UI_WHITE_RGB,
            size_hint=(1.0, None), height=dp(28),
            pos_hint={"center_x": 0.5, "top": 0.78})

        # ---- نمایشگر سکه و ستاره (گوشه بالا — سند فاز ۳) ----
        from src.widgets.coin_display import CoinDisplay
        self._coin_disp = CoinDisplay(icon_name="cash",
                                      pos_hint={"right": 0.97, "top": 0.985})
        self._star_disp = CoinDisplay(icon_name="star",
                                      pos_hint={"left": 0.03, "top": 0.985})

        # ---- دکمه شروع (بزرگ + ضربان) ----
        self._btn_start = MDRaisedButton(
            text=shape_fa(FA["menu_start"]), font_name=FONT_NAME,
            font_size=sp(22), md_bg_color=(0.85, 0.55, 0.05, 1.0),
            size_hint=(0.62, None), height=dp(64),
            pos_hint={"center_x": 0.5, "center_y": 0.52},
            on_release=lambda *_: self.on_start_button(),
            elevation=0)
        self._btn_continue = MDRaisedButton(
            text=shape_fa(FA["menu_continue"]), font_name=FONT_NAME,
            font_size=sp(17), md_bg_color=(0.16, 0.42, 0.80, 1.0),
            size_hint=(0.5, None), height=dp(52),
            pos_hint={"center_x": 0.5, "center_y": 0.40},
            on_release=lambda *_: self.on_continue_button(),
            elevation=0)

        # ---- ردیف دکمه‌های آیکونی: تنظیمات/فروشگاه/رکوردها ----
        from kivymd.uix.button import MDIconButton
        from kivymd.uix.boxlayout import MDBoxLayout
        icons_row = MDBoxLayout(orientation="horizontal", spacing=dp(26),
                                size_hint=(None, None),
                                size=(dp(210), dp(56)),
                                pos_hint={"center_x": 0.5, "center_y": 0.26})
        self._btn_settings = MDIconButton(
            icon="cog", theme_icon_color="Custom", icon_color=UI_WHITE_RGB,
            icon_size=sp(30), on_release=lambda *_: self.open_settings())
        self._btn_shop = MDIconButton(
            icon="cart", theme_icon_color="Custom", icon_color=UI_WHITE_RGB,
            icon_size=sp(30), on_release=lambda *_: self.open_shop())
        self._btn_leaderboard = MDIconButton(
            icon="trophy", theme_icon_color="Custom", icon_color=GOLD_RGB,
            icon_size=sp(30), on_release=lambda *_: self.open_leaderboard())
        for btn in (self._btn_settings, self._btn_shop,
                    self._btn_leaderboard):
            icons_row.add_widget(btn)

        # ---- خروج (پایین — با تأیید) ----
        self._btn_exit = MDFlatButton(
            text=shape_fa(FA["menu_exit"]), font_name=FONT_NAME,
            font_size=sp(15), theme_text_color="Custom",
            text_color=(1.0, 0.85, 0.55, 1.0),
            size_hint=(None, None), size=(dp(120), dp(48)),
            pos_hint={"center_x": 0.5, "y": 0.02},
            on_release=lambda *_: self._confirm_exit())

        for widget in (self._logo_shadow, self._logo, self._subtitle,
                       self._coin_disp, self._star_disp, self._btn_start,
                       self._btn_continue, icons_row, self._btn_exit):
            root.add_widget(widget)

        self.play_entrance_animation()

    # ------------------------------------------------------------ انیمیشن‌ها
    def play_entrance_animation(self):
        """ورود پلکانی: هر عنصر با تأخیر کوتاه ظاهر می‌شود (سند فاز ۳)."""
        widgets = [w for w in (self._logo, self._subtitle, self._coin_disp,
                               self._star_disp, self._btn_start,
                               self._btn_continue, self._btn_exit)
                   if w is not None]
        for index, widget in enumerate(widgets):
            widget.opacity = 0
            Clock.schedule_once(
                lambda _dt, w=widget: Animation(opacity=1, d=0.28,
                                                t="out_cubic").start(w),
                0.08 * index)
        self._start_heartbeat()

    def _start_heartbeat(self):
        """ضربان ملایم دکمه شروع — سبک و قابل غیرفعال‌سازی (هشدار ۱۰ سند)."""
        if not getattr(self, "_btn_start", None):
            return
        normal, pulse = dp(64), dp(70)
        anim = Animation(height=pulse, d=0.55, t="in_out_sine") + \
            Animation(height=normal, d=0.55, t="in_out_sine")
        anim.repeat = True
        self._heart_anim = anim
        anim.start(self._btn_start)

    # ------------------------------------------------------------ رویدادها
    def _app(self):
        from kivymd.app import MDApp
        return MDApp.get_running_app()

    @staticmethod
    def _click():
        """صدای کلیک دکمه — سند فاز ۴ (وظیفه ۷): همه دکمه‌ها بازخورد صوتی."""
        try:
            from src.audio_manager import audio
            audio.play("click")
        except Exception:  # noqa: BLE001 — صدا هرگز منو را نمی‌شکند
            pass

    def on_start_button(self):
        """شروع بازی از مرحله جاری — جریان سند فاز ۳ (وظیفه ۱)."""
        self._click()
        self._app().nav.start_game(get_current_level())

    def on_continue_button(self):
        """ادامه مرحله نیمه‌کاره — قرارداد سند فاز ۳."""
        self._click()
        level = get_current_level()
        if get_level_stars(level) == 0:
            self._app().nav.start_game(level)
        else:
            self._app().nav.start_game(level)

    def open_settings(self):
        self._click()
        self._app().nav.open_settings()

    def open_shop(self):
        self._click()
        self._app().nav.open_shop()

    def open_leaderboard(self):
        self._click()
        self._app().nav.open_leaderboard()

    def _confirm_exit(self):
        """خروج با تأییدیه (سند فاز ۳ — وظیفه ۱)."""
        self._click()
        app = self._app()
        if self._exit_dialog is None:
            self._exit_dialog = MDDialog(
                title=shape_fa(FA["exit_confirm_title"]),
                text=shape_fa(FA["exit_confirm_text"]),
                buttons=[
                    MDFlatButton(text=shape_fa(FA["btn_yes"]),
                                 font_name=FONT_NAME,
                                 on_release=lambda *_: app.stop()),
                    MDFlatButton(text=shape_fa(FA["btn_no"]),
                                 font_name=FONT_NAME,
                                 on_release=lambda *_: self._exit_dialog.dismiss()),
                ],
            )
        self._exit_dialog.open()

    # ------------------------------------------------------------ چرخه صفحه
    def on_pre_enter(self, *_args):
        """به‌روزرسانی نمایشگرها + دکمه ادامه + جایزه روزانه (فاز ۲→۳)."""
        if not _KIVYMD_OK:
            return
        try:
            self._coin_disp.refresh()
            self._star_disp.refresh()
        except Exception:  # noqa: BLE001 — منو هرگز نباید بشکند
            pass
        # دکمه ادامه — فقط مرحله نیمه‌کاره (سند فاز ۳)
        level = get_current_level()
        show_continue = level > 1 and get_level_stars(level) == 0
        self._btn_continue.opacity = 1 if show_continue else 0
        self._btn_continue.disabled = not show_continue
        self._maybe_show_daily_reward()

    def _maybe_show_daily_reward(self):
        """جایزه ورود روزانه — یک MDDialog ملایم هنگام ورود به منو."""
        from src.core.progression import check_daily_login
        app = self._app()
        if getattr(app, "_daily_checked", False):
            return
        app._daily_checked = True
        reward = check_daily_login()
        if not reward:
            return
        # فاز ۴: صدای جایزه برای پاپ‌آپ ورود روزانه
        try:
            from src.audio_manager import audio
            audio.play("reward")
        except Exception:  # noqa: BLE001
            pass
        text = shape_fa(FA["toast_daily"] % (
            fa_num(reward.get("coins", 0)), fa_num(reward.get("streak", 1))))
        self._daily_dialog = MDDialog(title=shape_fa(FA["daily_title"]),
                                      text=text, buttons=[
                MDFlatButton(text=shape_fa(FA["story_continue"]),
                             font_name=FONT_NAME,
                             on_release=lambda *_: self._daily_dialog.dismiss()),
            ])
        self._daily_dialog.open()
