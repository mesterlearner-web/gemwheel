# -*- coding: utf-8 -*-
"""ویجت نمایش سکه و ستاره با شمارش انیمیشنی — فاز ۳ (وظیفه ۱۰).

قراردادهای طراحی:
    * همه اعداد با ارقام فارسی + شکل‌دهی RTL رندر می‌شوند.
    * تغییر مقدار با «شمارش افزایشی» نمایش داده می‌شود (سند فاز ۳ — برد).
    * اندازه لمس/فونت با dp/sp — هشدار ۹ سند فاز ۳.
"""

from kivy.lang import Builder
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty, ObjectProperty
from kivy.uix.boxlayout import BoxLayout

from kivy.clock import Clock

from src.constants import GOLD_RGB, UI_WHITE_RGB
from src.utils.text_utils import fa_num, shape_fa

_BUILDER_KV = """
<CoinDisplay>:
    orientation: "horizontal"
    spacing: dp(4)
    size_hint: None, None
    height: dp(28)
    width: dp(110)
    MDIcon:
        id: icon
        icon: "cash"
        theme_text_color: "Custom"
        text_color: app.ui_gold if hasattr(app, "ui_gold") else (1, 0.76, 0.03, 1)
        font_size: sp(22)
        size_hint: None, None
        size: dp(26), dp(26)
        pos_hint: {"center_y": 0.5}
    MDLabel:
        id: amount
        text: ""
        font_name: app.fa_font if hasattr(app, "fa_font") else "Roboto"
        font_size: sp(18)
        color: (0.98, 0.98, 0.98, 1)
        shorten: True
"""

Builder.load_string(_BUILDER_KV)


class CoinDisplay(BoxLayout):
    """نمایشگر سکه (یا ستاره) با آیکون و شمارش انیمیشنی — قابل استفاده مجدد."""

    value = NumericProperty(0)          # مقدار واقعی
    shown = NumericProperty(0)          # مقدار در حال نمایش (شمارش)
    icon_name = ObjectProperty("cash")
    duration = NumericProperty(0.6)     # ثانیه شمارش

    _tick = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Clock.schedule_once(self._late_init, 0)

    def _late_init(self, _dt):
        self.ids.icon.icon = self.icon_name
        self._refresh_text()

    def on_shown(self, _inst, value):
        self._refresh_text()

    def _refresh_text(self):
        try:
            self.ids.amount.text = shape_fa(fa_num(int(self.shown)))
        except Exception:  # noqa: BLE001 — رندر هرگز نباید بشکند
            pass

    def set_value(self, value, animate=True):
        """تنظیم مقدار با شمارش افزایشی (سند فاز ۳ — صفحه برد)."""
        self.value = max(0, int(value))
        self._tick and self._tick.cancel()
        if not animate or abs(self.value - self.shown) < 1:
            self.shown = self.value
            return
        start, end = self.shown, self.value
        step = max(1.0, (end - start) / max(0.05, self.duration) * (1.0 / 60.0))
        self._tick = Clock.schedule_interval(
            lambda _dt: self._count_step(end, step), 1 / 60.0)

    def _count_step(self, end, step):
        if self.shown < end:
            self.shown = min(end, self.shown + step)
        elif self.shown > end:
            self.shown = max(end, self.shown - step)
        else:
            self._tick and self._tick.cancel()
            self._tick = None
            return False
        return True

    def refresh(self, storage=None):
        """به‌روزرسانی از storage — تک‌خطی برای منو/فروشگاه."""
        from src.storage import get_player_coins, get_total_stars
        if self.icon_name == "star":
            self.set_value(get_total_stars() if storage is None
                           else storage.get_total_stars())
        else:
            self.set_value(get_player_coins() if storage is None
                           else storage.get_coins())
