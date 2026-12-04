# -*- coding: utf-8 -*-
"""ویجت نمایش ستاره‌ها با پر شدن انیمیشنی — فاز ۳ (وظیفه ۱۰ و ۵).

صفحه برد: ۳ ستاره که «یکی‌یکی با تأخیر» پر می‌شوند (سند فاز ۳ — وظیفه ۵).
ستاره‌های خاموش با آیکون outline و روشن با ستاره طلایی + انیمیشن مقیاس.
"""

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout

from src.constants import GOLD_RGB, MEDAL_SILVER_RGB

try:
    from kivymd.uix.label import MDIcon
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001 — تست هدلس بدون نمایشگر
    _KIVYMD_OK = False

STAR_ON = GOLD_RGB
STAR_OFF = (0.55, 0.58, 0.62, 0.85)


class StarDisplay(BoxLayout):
    """سه ستاره با انیمیشن پر شدن ترتیبی — فقط نمایش، بدون منطق بازی."""

    def __init__(self, star_size=dp(44), **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.spacing = dp(10)
        self.size_hint = (None, None)
        self.height = star_size
        self._stars = []
        if not _KIVYMD_OK:
            return
        for _ in range(3):
            icon = MDIcon(icon="star-outline",
                          theme_text_color="Custom",
                          text_color=STAR_OFF,
                          font_size=sp(star_size * 0.72),
                          size_hint=(None, None),
                          size=(star_size, star_size))
            self.add_widget(icon)
            self._stars.append(icon)

    def show(self, count, animate=True, on_done=None):
        """نمایش n ستاره (۰..۳) — یکی‌یکی با تأخیر ۰.۴ ثانیه (سند فاز ۳)."""
        count = max(0, min(3, int(count)))
        if not _KIVYMD_OK or not self._stars:
            if on_done:
                on_done()
            return
        for index, icon in enumerate(self._stars):
            filled = index < count
            if filled:
                icon.icon = "star"
                icon.opacity = 0
                icon.text_color = STAR_ON
                delay = 0.35 + index * 0.45  # یکی‌یکی — سند فاز ۳
                if animate:
                    Clock.schedule_once(
                        lambda _dt, w=icon: self._pop_in(w), delay)
                else:
                    icon.opacity = 1
            else:
                icon.icon = "star-outline"
                icon.text_color = STAR_OFF
                icon.opacity = 1
        if animate:
            Clock.schedule_once(lambda _dt: on_done() if on_done else None,
                                0.35 + max(0, count - 1) * 0.45 + 0.5)
        elif on_done:
            on_done()

    @staticmethod
    def _pop_in(icon):
        """انیمیشن ظاهر شدن ستاره — مقیاس + شفافیت (سبک و سریع)."""
        icon.opacity = 1
        anim = Animation(opacity=1.0, d=0.12, t="out_cubic")
        anim &= Animation(font_size=icon.font_size * 1.25, d=0.10) + \
            Animation(font_size=icon.font_size, d=0.12)
        anim.start(icon)

    def reset(self):
        """بازگشت به حالت خاموش — پیش از هر setup جدید."""
        for icon in self._stars:
            icon.icon = "star-outline"
            icon.text_color = STAR_OFF
            icon.opacity = 1
