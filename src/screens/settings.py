# -*- coding: utf-8 -*-
"""صفحه تنظیمات — پیاده‌سازی کامل فاز ۳ + اتصال نهایی فاز ۴.

گزینه‌ها (سند فاز ۳ + فاز ۴):
    * صدا           — MDSwitch → audio.set_sound_enabled (فاز ۴)
    * موسیقی        — MDSwitch → audio.set_music_enabled (فاز ۴ — وظیفه ۸)
    * لرزش          — MDSwitch → haptics.set_enabled (فاز ۴ — وظیفه ۸)
                      (روی دسکتاپ غیرفعال نمایش داده می‌شود)
    * حالت کوررنگی  — MDSwitch + توضیح کوتاه؛ اعمال آنی روی جواهرات
    * زبان          — فعلاً فقط فارسی (ردیف نمایشی)
    * بازنشانی پیشرفت — دکمه خطرناک با تأییدیه «دو مرحله‌ای»
    * درباره بازی    — نسخه/سازنده/حریم خصوصی

هشدار ۷ سند فاز ۳: هر تغییر تنظیمات «فوراً» در storage ذخیره می‌شود.
هشدار ۸: تغییرات از طریق callback به ماژول‌های صدا/لرزش اعمال می‌شود.
"""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.screenmanager import Screen
from kivy.utils import platform

from src.config import FONT_NAME
from src.constants import (APP_VERSION, UI_BLUE_RGB, UI_DANGER_RGB,
                           UI_WHITE_RGB)
from src.storage import get_settings, update_setting
from src.strings_fa import FA
from src.utils.text_utils import fa_num, shape_fa

try:
    from kivymd.uix.button import MDRaisedButton, MDFlatButton
    from kivymd.uix.card import MDCard
    from kivymd.uix.dialog import MDDialog
    from kivymd.uix.floatlayout import MDFloatLayout
    from kivymd.uix.label import MDLabel
    from kivymd.uix.selectioncontrol import MDSwitch
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001
    _KIVYMD_OK = False

IS_DESKTOP = platform not in ("android", "ios")


class SettingsScreen(Screen):
    """صفحه تنظیمات — ذخیره فوری هر تغییر (سند فاز ۳)."""

    SCREEN_NAME = "settings"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._reset_dialog = None
        self._about_dialog = None
        if _KIVYMD_OK:
            self._build_ui()

    # ------------------------------------------------------------ ساخت UI
    def _build_ui(self):
        root = MDFloatLayout()
        self.add_widget(root)

        title = MDLabel(text=shape_fa(FA["settings_title"]),
                        font_name=FONT_NAME, font_size=sp(30), halign="center",
                        bold=True, theme_text_color="Custom",
                        text_color=UI_WHITE_RGB,
                        size_hint=(1.0, None), height=dp(52),
                        pos_hint={"top": 0.96, "center_x": 0.5})

        card = MDCard(orientation="vertical", radius=[dp(16)],
                      md_bg_color=(1.0, 1.0, 1.0, 0.94),
                      padding=dp(16), spacing=dp(6),
                      size_hint=(0.88, None),
                      pos_hint={"center_x": 0.5, "center_y": 0.52},
                      elevation=0)

        # ⚠ باگ شناخته‌شده KivyMD 1.2: ست‌کردن active در سازنده، قبل از آماده
        # شدن ids.thumb به on_active می‌رسد و KeyError می‌دهد — پس از ساخت
        # و افزودن به درخت، وضعیت اولیه را تنظیم می‌کنیم.
        self._switch_sound = MDSwitch()
        self._switch_music = MDSwitch()
        self._switch_vib = MDSwitch()
        self._switch_cb = MDSwitch()
        if IS_DESKTOP:
            self._switch_vib.disabled = True

        self._switch_sound.bind(active=lambda _w, v: self._apply("sound_enabled", v))
        self._switch_music.bind(active=lambda _w, v: self._apply("music_enabled", v))
        self._switch_vib.bind(active=lambda _w, v: self._apply("vibration_enabled", v))
        self._switch_cb.bind(active=lambda _w, v: self._apply("colorblind_mode", v))

        card.add_widget(self._row(shape_fa(FA["settings_sound"]), self._switch_sound))
        card.add_widget(self._row(shape_fa(FA["settings_music"]), self._switch_music))
        card.add_widget(self._row(
            shape_fa(FA["settings_vibration"]),
            self._switch_vib,
            hint=shape_fa(FA["settings_desktop_vib"]) if IS_DESKTOP else None))
        card.add_widget(self._row(shape_fa(FA["settings_colorblind"]),
                                  self._switch_cb))
        card.add_widget(MDLabel(text=shape_fa(FA["settings_colorblind_hint"]),
                                font_name=FONT_NAME, font_size=sp(12),
                                halign="right",
                                theme_text_color="Custom",
                                text_color=(0.45, 0.48, 0.55, 1.0),
                                size_hint_y=None, height=dp(22)))
        card.add_widget(self._separator())
        card.add_widget(self._row(shape_fa(FA["settings_language"]),
                                  MDLabel(text=shape_fa("فارسی"),
                                          font_name=FONT_NAME, halign="center",
                                          size_hint=(None, None),
                                          size=(dp(70), dp(30)))))
        card.add_widget(self._separator())

        btn_reset = MDRaisedButton(
            text=shape_fa(FA["settings_reset"]), font_name=FONT_NAME,
            md_bg_color=UI_DANGER_RGB,
            size_hint=(0.72, None), height=dp(48),
            pos_hint={"center_x": 0.5},
            on_release=lambda *_: self._confirm_reset(),
            elevation=0)
        btn_about = MDFlatButton(
            text=shape_fa(FA["settings_about"]), font_name=FONT_NAME,
            theme_text_color="Custom", text_color=UI_BLUE_RGB,
            size_hint=(None, None), size=(dp(160), dp(44)),
            pos_hint={"center_x": 0.5},
            on_release=lambda *_: self._show_about())
        card.add_widget(btn_reset)
        card.add_widget(btn_about)

        # ارتفاع کارت بر اساس محتوا (فاز ۴: +۵۴dp ردیف موسیقی)
        card.height = dp(524)

        btn_back = MDRaisedButton(
            text=shape_fa(FA["btn_back"]), font_name=FONT_NAME,
            md_bg_color=UI_BLUE_RGB,
            size_hint=(0.5, None), height=dp(50),
            pos_hint={"center_x": 0.5, "y": 0.03},
            on_release=lambda *_: self._app().nav.go_to_menu(),
            elevation=0)

        for widget in (title, card, btn_back):
            root.add_widget(widget)

        Clock.schedule_once(self._load_switch_states, 0)

    # ------------------------------------------------------------ ردیف‌ها
    def _load_switch_states(self, _dt):
        """بارگذاری وضعیت سوییچ‌ها پس از آماده شدن درخت (رفع باگ MDSwitch)."""
        settings = get_settings()
        self._switch_sound.active = bool(settings["sound_enabled"])
        self._switch_music.active = bool(settings.get("music_enabled", True))
        self._switch_vib.active = bool(settings["vibration_enabled"])
        self._switch_cb.active = bool(settings["colorblind_mode"])

    @staticmethod
    def _separator():
        from kivy.uix.widget import Widget
        sep = Widget(size_hint_y=None, height=dp(1))
        with sep.canvas:
            from kivy.graphics import Color, Line
            Color(0.8, 0.82, 0.86, 1.0)
            Line(points=(0, sep.height, 2000, sep.height), width=1)
        return sep

    def _row(self, title, control, hint=None):
        from kivymd.uix.boxlayout import MDBoxLayout
        box = MDBoxLayout(orientation="horizontal", padding=[dp(8), dp(4)],
                          size_hint_y=None, height=dp(54))
        label = MDLabel(text=title, font_name=FONT_NAME, font_size=sp(17),
                        halign="right",
                        theme_text_color="Custom",
                        text_color=(0.15, 0.18, 0.25, 1.0))
        box.add_widget(control)
        box.add_widget(label)  # RTL: کنترل چپ، متن راست
        if hint:
            box.hint_label = MDLabel(text=hint, font_name=FONT_NAME,
                                     font_size=sp(11), halign="right",
                                     theme_text_color="Custom",
                                     text_color=(0.5, 0.52, 0.58, 1.0))
        return box

    # ------------------------------------------------------------ منطق
    def _app(self):
        from kivymd.app import MDApp
        return MDApp.get_running_app()

    def _apply(self, key, value):
        """ذخیره فوری + اتصال آنی به صدا/لرزش/کوررنگی (فاز ۴ — وظیفه ۸ سند)."""
        update_setting(key, bool(value))
        app = self._app()
        if key == "colorblind_mode":
            if app is not None:
                app.apply_colorblind(bool(value))
        elif key == "sound_enabled":
            from src.audio_manager import audio
            audio.set_sound_enabled(bool(value))
        elif key == "music_enabled":
            from src.audio_manager import audio
            audio.set_music_enabled(bool(value))
        elif key == "vibration_enabled":
            from src import haptics
            haptics.set_enabled(bool(value))

    def _confirm_reset(self):
        """تأییدیه دو مرحله‌ای بازنشانی (سند فاز ۳ — وظیفه ۲)."""
        if self._reset_dialog is None:
            self._reset_dialog = MDDialog(
                title=shape_fa(FA["settings_reset"]),
                text=shape_fa(FA["settings_reset_step1"] + "\n"
                              + FA["settings_reset_step2"]),
                buttons=[
                    MDFlatButton(text=shape_fa(FA["btn_yes"]),
                                 font_name=FONT_NAME,
                                 theme_text_color="Custom",
                                 text_color=UI_DANGER_RGB,
                                 on_release=lambda *_: self._do_reset()),
                    MDFlatButton(text=shape_fa(FA["btn_no"]),
                                 font_name=FONT_NAME,
                                 on_release=lambda *_: self._reset_dialog.dismiss()),
                ],
            )
        self._reset_dialog.open()

    def _do_reset(self):
        """اجرای بازنشانی — همه پیشرفت/سکه/اسکین/تنظیمات پاک می‌شوند."""
        from src.storage import get_default_manager
        get_default_manager().reset()
        self._reset_dialog.dismiss()
        app = self._app()
        app.apply_colorblind(False)
        # فاز ۴: بازنشانی وضعیت صدا/لرزش هم به پیش‌فرض روشن
        from src.audio_manager import audio
        from src import haptics
        audio.set_sound_enabled(True)
        audio.set_music_enabled(True)
        haptics.set_enabled(True)
        self._show_toast(shape_fa(FA["settings_reset_done"]))
        self._switch_sound.active = True
        self._switch_music.active = True
        self._switch_vib.active = True
        self._switch_cb.active = False

    def _show_about(self):
        """درباره بازی — نسخه/سازنده/حریم خصوصی (سند فاز ۳)."""
        if self._about_dialog is None:
            self._about_dialog = MDDialog(
                title=shape_fa(FA["settings_about"]),
                text=shape_fa(
                    "%s\n%s\n\n%s" % (
                        FA["about_text"],
                        FA["version_fmt"] % fa_num(APP_VERSION),
                        FA["privacy_text"])),
                buttons=[
                    MDFlatButton(text=shape_fa(FA["btn_close"]),
                                 font_name=FONT_NAME,
                                 on_release=lambda *_: self._about_dialog.dismiss()),
                ],
            )
        self._about_dialog.open()

    def _show_toast(self, text):
        """اعلان کوتاه سبک — بدون وابستگی به Snackbar (سازگار ۱.۲)."""
        from kivy.clock import Clock
        toast = MDLabel(text=text, font_name=FONT_NAME, halign="center",
                        font_size=sp(15), bold=True,
                        theme_text_color="Custom", text_color=UI_WHITE_RGB,
                        size_hint=(1.0, None), height=dp(30),
                        pos_hint={"center_y": 0.12})
        self.add_widget(toast)

        def _fade(_dt):
            from kivy.animation import Animation
            anim = Animation(opacity=0, d=0.5)
            anim.bind(on_complete=lambda *_: self.remove_widget(toast))
            anim.start(toast)

        Clock.schedule_once(_fade, 1.6)
