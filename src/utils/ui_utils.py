# -*- coding: utf-8 -*-
"""ابزارهای مشترک UI فاز ۳ — توست سبک و برچسب سازگار با RTL.

چرا این فایل؟ جلوگیری از تکرار کد در فروشگاه/برد/باخت/لیدربورد.
هشدار ۱ سند فاز ۳: توست سبک است (Animation فقط شفافیت) تا گیم‌پلی کند نشود.
"""

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp, sp

from src.config import FONT_NAME
from src.constants import UI_WHITE_RGB

try:
    from kivymd.uix.label import MDLabel
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001 — تست هدلس بدون نمایشگر
    _KIVYMD_OK = False


def show_toast(screen, text, duration=1.8, y=0.12):
    """نمایش پیام گذرای شکل‌دهی‌شده روی یک صفحه — محو خودکار.

    روی صفحه‌ای که صفحه فعال باشد اضافه می‌شود؛ بعد از محو، حذف می‌شود.
    """
    from src.utils.text_utils import shape_fa
    if not _KIVYMD_OK:
        return None
    toast = MDLabel(text=shape_fa(text), font_name=FONT_NAME,
                    halign="center", font_size=sp(15), bold=True,
                    theme_text_color="Custom", text_color=UI_WHITE_RGB,
                    size_hint=(1.0, None), height=dp(32),
                    pos_hint={"center_y": y})
    screen.add_widget(toast)

    def _fade(_dt):
        anim = Animation(opacity=0, d=0.5)
        anim.bind(on_complete=lambda *_: screen.remove_widget(toast))
        anim.start(toast)

    Clock.schedule_once(_fade, duration)
    return toast


class BackgroundWidget:
    """_summary_ — جایگزین امن برای canvas.before روی Screen.

    ⚠ نکته حیاتی: Screen زیرکلاس RelativeLayout است و قانون kv آن یک
    PushMatrix/Translate در canvas.before و PopMatrix در canvas.after دارد؛
    پاک‌کردن canvas.before صفحه، PushMatrix ذاتی را حذف می‌کند و PopMatrix
    یتیم باعث «IndexError: pop_state» هنگام رندر می‌شود. به همین دلیل
    پس‌زمینه به‌صورت «ویجت فرزند» رسم می‌شود، نه روی canvas.before صفحه.
    """

    def __new__(cls, texture=None, color=None, **kwargs):
        from kivy.graphics import Color, Rectangle
        from kivy.uix.widget import Widget

        class _Impl(Widget):
            def __init__(self, texture, color):
                super().__init__(**kwargs)
                self._texture = texture
                self._color = color
                self.bind(size=lambda *_: self._draw(),
                          pos=lambda *_: self._draw())
                self._draw()

            def set_look(self, texture=None, color=None):
                self._texture = texture
                self._color = color
                self._draw()

            def _draw(self):
                self.canvas.clear()
                with self.canvas:
                    if self._texture is not None:
                        Color(1.0, 1.0, 1.0, 1.0)
                        Rectangle(texture=self._texture, pos=self.pos,
                                  size=self.size)
                    elif self._color is not None:
                        Color(*self._color)
                        Rectangle(pos=self.pos, size=self.size)

        return _Impl(texture, color)
