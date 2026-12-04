# -*- coding: utf-8 -*-
"""صفحه داستان مینیمال — پیاده‌سازی کامل فاز ۳ (وظیفه ۷ سند).

هر ۱۰ مرحله یک بار، پس از برد مراحل ۱۰/۲۰/۳۰/... نمایش داده می‌شود:
    * یک تصویر ساده (placeholder فاز ۳) + عنوان + یک جمله کوتاه
    * دکمه «ادامه» برای بستن → صفحه برد
    * انیمیشن fade-in ملایم
داستان «اختیاری» است: همان دکمه ادامه آن را رد می‌کند (هشدار ۶ سند فاز ۳).
"""

from kivy.core.image import Image as CoreImage
from kivy.metrics import dp, sp
from kivy.uix.screenmanager import Screen

from src.config import FONT_NAME
from src.constants import GOLD_RGB, UI_BLUE_RGB, UI_WHITE_RGB
from src.strings_fa import FA
from src.utils.text_utils import shape_fa

try:
    from kivymd.uix.button import MDRaisedButton
    from kivymd.uix.floatlayout import MDFloatLayout
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001
    _KIVYMD_OK = False


class StoryScreen(Screen):
    """نمایش نقطه عطف داستان — بین گیم‌پلی و صفحه برد."""

    SCREEN_NAME = "story"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._pending_win_data = None
        if _KIVYMD_OK:
            self._build_ui()

    # ------------------------------------------------------------ ساخت UI
    def _build_ui(self):
        from kivy.graphics import Color, Rectangle

        root = MDFloatLayout()
        self.add_widget(root)
        self._root = root

        # پس‌زمینه شبِ آبی تیره — حال‌وهوای روایت
        with self.canvas.before:
            Color(0.05, 0.09, 0.22, 1.0)
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=lambda *_: setattr(self._bg_rect, "pos", self.pos),
                  size=lambda *_: setattr(self._bg_rect, "size", self.size))

        from src.widgets.story_card import StoryCard
        self._card = StoryCard(size_hint=(0.82, None), height=dp(360),
                               pos_hint={"center_x": 0.5, "center_y": 0.56})
        root.add_widget(self._card)

        from kivymd.uix.button import MDRaisedButton
        btn = MDRaisedButton(
            text=shape_fa(FA["story_continue"]), font_name=FONT_NAME,
            font_size=sp(18), md_bg_color=UI_BLUE_RGB,
            size_hint=(0.5, None), height=dp(54),
            pos_hint={"center_x": 0.5, "y": 0.05},
            on_release=lambda *_: self._on_continue(),
            elevation=0)
        root.add_widget(btn)

    # ------------------------------------------------------------ داده
    def setup(self, level, win_data=None):
        """پر کردن کارت برای نقطه عطف + نگهداری داده برد (برای صفحه برد)."""
        self._pending_win_data = win_data or {"level": level}
        if not _KIVYMD_OK:
            return
        self._card.setup(level)

    def _on_continue(self):
        """ادامه → نمایش صفحه برد با همان داده برد (سند فاز ۳ — وظیفه ۹)."""
        data = self._pending_win_data or {}
        self._app().nav.show_win_screen(data)

    def _app(self):
        from kivymd.app import MDApp
        return MDApp.get_running_app()
