# -*- coding: utf-8 -*-
"""ویجت صندوق جایزه با انیمیشن باز شدن — فاز ۳ (وظیفه ۱۰ و ۵ سند).

پاپ‌آپ صندوق هر ۵ مرحله: پس از برد مرحله‌ای که صندوق داده، صفحه برد این
پاپ‌آپ را باز می‌کند. محتوا از قبل در storage اعمال شده است (فاز ۲) و این‌جا
فقط «نمایش» است — الگوی درست View/Logic (هشدار ۸ سند فاز ۲).

انیمیشن‌ها: درِ صندوق بالا می‌رود و جایزه با مقیاس ظاهر می‌شود — سبک و
سریع تا گیم‌پلی کند نشود (هشدار ۱ سند فاز ۳).
"""

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget
from kivy.graphics import Color, Line, Rectangle, Triangle

from src.constants import GOLD_RGB, UI_CARD_BG_RGB
from src.strings_fa import FA
from src.utils.text_utils import fa_num, shape_fa

try:
    from kivymd.uix.button import MDRaisedButton
    from kivymd.uix.card import MDCard
    from kivymd.uix.label import MDIcon, MDLabel
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001 — تست هدلس بدون نمایشگر
    _KIVYMD_OK = False

WOOD_RGB = (0.45, 0.28, 0.12, 1.0)
WOOD_DARK_RGB = (0.32, 0.19, 0.08, 1.0)


class _ChestCanvas(Widget):
    """رسم صندوق چوبی با در طلایی — درِ متحرک با Animation (lid_open: ۰..۱)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.lid_open = 0.0
        self.bind(size=lambda *_: self._redraw(), pos=lambda *_: self._redraw())
        self._redraw()

    def _redraw(self):
        self.canvas.clear()
        w, h = self.size
        if w <= 0 or h <= 0:
            return
        body_top = h * 0.52
        rise = self.lid_open * h * 0.34
        with self.canvas:
            # بدنه صندوق + قاب تیره
            Color(*WOOD_RGB)
            Rectangle(pos=(self.x, self.y), size=(w, body_top))
            Color(*WOOD_DARK_RGB)
            Line(rectangle=(self.x, self.y, w, body_top), width=2.0)
            # نوار طلایی بدنه
            Color(*GOLD_RGB)
            Rectangle(pos=(self.x, self.y + body_top * 0.40),
                      size=(w, body_top * 0.16))
            # در صندوق — با lid_open بالا می‌رود
            Color(*GOLD_RGB)
            lid_h = h * 0.30
            Triangle(points=(
                self.x + w * 0.06, self.y + body_top + rise,
                self.x + w * 0.94, self.y + body_top + rise,
                self.x + w * 0.5, self.y + body_top + lid_h + rise,
            ))


class RewardBoxPopup(ModalView):
    """پاپ‌آپ صندوق جایزه — نمایش جایزه اعمال‌شده در storage (فاز ۲)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.auto_dismiss = False
        self.size_hint = (0.82, None)
        self.height = dp(340)
        self._card = None
        self._chest = None
        self._prize_icon = None
        self._prize_label = None
        if _KIVYMD_OK:
            self._build_ui()

    # ---------------- UI ----------------
    def _build_ui(self):
        self._card = MDCard(orientation="vertical", radius=[dp(18)],
                            md_bg_color=UI_CARD_BG_RGB,
                            padding=dp(14), spacing=dp(8),
                            size_hint=(1, 1))
        self.add_widget(self._card)

        title = MDLabel(text=shape_fa(FA["chest_title"]),
                        font_style="H5", halign="center", bold=True,
                        theme_text_color="Custom",
                        text_color=(0.45, 0.30, 0.08, 1.0),
                        size_hint_y=None, height=dp(38))
        self._chest = _ChestCanvas(size_hint=(None, None),
                                   size=(dp(150), dp(120)),
                                   pos_hint={"center_x": 0.5})
        self._prize_icon = MDIcon(icon="gift", theme_text_color="Custom",
                                  text_color=GOLD_RGB,
                                  font_size=sp(44), halign="center",
                                  size_hint_y=None, height=dp(56))
        self._prize_label = MDLabel(text="", font_style="H6",
                                    halign="center",
                                    theme_text_color="Custom",
                                    text_color=(0.10, 0.35, 0.20, 1.0))
        close = MDRaisedButton(
            text=shape_fa(FA["btn_close"]),
            md_bg_color=(0.16, 0.42, 0.80, 1.0),
            size_hint=(0.6, None), height=dp(48),
            pos_hint={"center_x": 0.5},
            on_release=lambda *_: self.dismiss())
        close.font_name = "Vazirmatn"

        for widget in (title, self._chest, self._prize_icon,
                       self._prize_label, close):
            self._card.add_widget(widget)

    # ---------------- نمایش جایزه ----------------
    def set_reward(self, reward):
        """تنظیم جایزه ({type: coins|extra_life|skin, ...}) — خروجی progression."""
        if not _KIVYMD_OK or self._prize_icon is None:
            return reward
        icon, label = "gift", ""
        rtype = (reward or {}).get("type", "coins")
        if rtype == "coins":
            icon = "cash"
            label = FA["chest_coins"] % fa_num(reward.get("amount", 0))
        elif rtype == "extra_life":
            icon, label = "heart", FA["chest_life"]
        elif rtype == "skin":
            from src.constants import SKINS
            skin = SKINS.get(reward.get("skin_id"), {})
            icon, label = "brush", FA["chest_skin"] % skin.get("name", "؟")
        self._prize_icon.icon = icon
        self._prize_label.text = shape_fa(label)
        return reward

    # ---------------- انیمیشن باز شدن ----------------
    def open_with_animation(self, on_shown=None):
        """باز کردن پاپ‌آپ + انیمیشن درِ صندوق و ظاهر شدن جایزه (سند فاز ۳)."""
        if not _KIVYMD_OK:
            if on_shown:
                on_shown()
            return
        self.open()
        chest = self._chest
        chest.lid_open = 0.0
        self._prize_icon.opacity = 0
        self._prize_label.opacity = 0

        def _lift(_dt):
            anim = Animation(lid_open=1.0, d=0.45, t="out_back")
            anim.bind(on_complete=lambda *_: self._reveal_prize(on_shown))
            anim.start(chest)

        Clock.schedule_once(_lift, 0.25)

    def _reveal_prize(self, on_shown=None):
        """ظاهر شدن جایزه با انیمیشن پس از باز شدن در."""
        anim = Animation(opacity=1.0, d=0.25, t="out_cubic")
        anim.start(self._prize_icon)
        anim.start(self._prize_label)
        if on_shown:
            Clock.schedule_once(lambda _dt: on_shown(), 0.4)
