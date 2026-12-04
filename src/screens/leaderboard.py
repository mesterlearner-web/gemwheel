# -*- coding: utf-8 -*-
"""صفحه لیدربورد محلی — پیاده‌سازی کامل فاز ۳ (وظیفه ۴ سند).

اجزا (سند فاز ۳):
    * ۱۰ ردیف برتر: رتبه، امتیاز، مرحله، تاریخ
    * مدال طلا/نقره/برنز برای سه رتبه اول
    * دکمه پاک کردن با تأییدیه
    * فیلتر: همه / امروز / این هفته
    * ردیف‌های امروز با رنگ متفاوت برجسته می‌شوند (رکورد کاربر)
منبع داده: leaderboard محلی در storage (بدون سرور — حریم خصوصی).
"""

from kivy.metrics import dp, sp
from kivy.uix.screenmanager import Screen

from src.config import FONT_NAME
from src.constants import (MEDAL_BRONZE_RGB, MEDAL_GOLD_RGB,
                           MEDAL_SILVER_RGB, UI_BLUE_RGB, UI_WHITE_RGB)
from src.core import leaderboard as lb
from src.strings_fa import FA
from src.utils.text_utils import fa_num, shape_fa
from src.utils.ui_utils import show_toast

try:
    from kivymd.uix.button import MDRaisedButton, MDFlatButton
    from kivymd.uix.card import MDCard
    from kivymd.uix.dialog import MDDialog
    from kivymd.uix.floatlayout import MDFloatLayout
    from kivymd.uix.label import MDIcon, MDLabel
    from kivymd.uix.scrollview import MDScrollView
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001
    _KIVYMD_OK = False

FILTERS = (("all", "lb_filter_all"), ("today", "lb_filter_today"),
           ("week", "lb_filter_week"))


class LeaderboardScreen(Screen):
    """۱۰ رکورد برتر محلی — فقط نمایش، بدون منطق بازی."""

    SCREEN_NAME = "leaderboard"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._mode = lb.FILTER_ALL
        self._clear_dialog = None
        if _KIVYMD_OK:
            self._build_ui()

    # ------------------------------------------------------------ ساخت UI
    def _build_ui(self):
        from kivymd.uix.boxlayout import MDBoxLayout

        root = MDFloatLayout()
        self.add_widget(root)

        title = MDLabel(text=shape_fa(FA["leaderboard_title"]),
                        font_name=FONT_NAME, font_size=sp(28), halign="center",
                        bold=True, theme_text_color="Custom",
                        text_color=UI_WHITE_RGB,
                        size_hint=(1.0, None), height=dp(46),
                        pos_hint={"top": 0.96, "center_x": 0.5})

        chips = MDBoxLayout(orientation="horizontal", spacing=dp(8),
                            size_hint=(None, None), size=(dp(250), dp(40)),
                            pos_hint={"center_x": 0.5, "top": 0.88})
        self._chip_buttons = {}
        for mode, key in FILTERS:
            chip = MDFlatButton(text=shape_fa(FA[key]), font_name=FONT_NAME,
                                theme_text_color="Custom",
                                text_color=UI_WHITE_RGB,
                                size_hint=(None, None),
                                size=(dp(76), dp(36)))
            chip.bind(on_release=lambda btn, m=mode: self.set_filter(m))
            chips.add_widget(chip)
            self._chip_buttons[mode] = chip

        self._list_card = MDCard(orientation="vertical", radius=[dp(14)],
                                 md_bg_color=(1.0, 1.0, 1.0, 0.94),
                                 padding=dp(8), size_hint=(0.9, None),
                                 height=dp(430),
                                 pos_hint={"center_x": 0.5, "center_y": 0.47},
                      elevation=0)
        self._rows_box = MDBoxLayout(orientation="vertical", spacing=dp(6),
                                     padding=[dp(4), dp(4)], size_hint_y=None)
        self._rows_box.bind(minimum_height=self._rows_box.setter("height"))
        scroll = MDScrollView(do_scroll_x=False, bar_width=dp(4))
        scroll.add_widget(self._rows_box)
        self._list_card.add_widget(scroll)

        btn_clear = MDFlatButton(
            text=shape_fa(FA["lb_clear"]), font_name=FONT_NAME,
            theme_text_color="Custom", text_color=(1.0, 0.75, 0.45, 1.0),
            size_hint=(None, None), size=(dp(180), dp(44)),
            pos_hint={"center_x": 0.38, "y": 0.035},
            on_release=lambda *_: self._confirm_clear())
        btn_back = MDRaisedButton(
            text=shape_fa(FA["btn_back"]), font_name=FONT_NAME,
            md_bg_color=UI_BLUE_RGB,
            size_hint=(0.34, None), height=dp(48),
            pos_hint={"center_x": 0.72, "y": 0.03},
            on_release=lambda *_: self._app().nav.go_to_menu(),
            elevation=0)

        for widget in (title, chips, self._list_card, btn_clear, btn_back):
            root.add_widget(widget)

    # ------------------------------------------------------------ فیلتر
    def set_filter(self, mode):
        """تغییر بازه زمانی (سند فاز ۳: همه/امروز/این هفته)."""
        self._mode = mode if mode in lb.FILTER_MODES else lb.FILTER_ALL
        for m, chip in self._chip_buttons.items():
            active = (m == self._mode)
            chip.md_bg_color = (1.0, 0.84, 0.0, 0.9) if active else \
                (1.0, 1.0, 1.0, 0.12)
            chip.text_color = (0.1, 0.15, 0.3, 1.0) if active else UI_WHITE_RGB
        self.refresh()

    # ------------------------------------------------------------ ردیف‌ها
    def _build_row(self, rank, entry):
        """یک ردیف رکورد — مدال سه رتبه اول + برجسته‌سازی رکوردهای امروز."""
        from kivymd.uix.boxlayout import MDBoxLayout
        from datetime import date as _date

        is_top3 = rank in (1, 2, 3)
        medal = lb.medal_rgb(rank)
        entry_date = lb.format_entry_date(entry)
        from_today = entry_date == _date.today().isoformat()

        card = MDCard(orientation="horizontal", radius=[dp(10)],
                      md_bg_color=(1.0, 0.96, 0.75, 0.95) if from_today
                      else (0.96, 0.97, 1.0, 1.0),
                      padding=[dp(10), dp(2)], spacing=dp(6),
                      size_hint=(1, None), height=dp(52),
                      elevation=2 if is_top3 else 0)

        # رتبه/مدال
        rank_color = medal if medal else (0.45, 0.48, 0.55, 1.0)
        if is_top3:
            rank_view = MDIcon(icon="medal", theme_text_color="Custom",
                               text_color=rank_color, font_size=sp(22),
                               size_hint=(None, None), size=(dp(30), dp(30)),
                               pos_hint={"center_y": 0.5})
        else:
            rank_view = MDLabel(text=shape_fa(fa_num(rank)),
                                font_name=FONT_NAME, font_size=sp(16),
                                halign="center", bold=True,
                                theme_text_color="Custom",
                                text_color=rank_color,
                                size_hint=(None, None), size=(dp(30), dp(30)),
                                pos_hint={"center_y": 0.5})

        score = MDLabel(text=shape_fa(fa_num(entry["score"])),
                        font_name=FONT_NAME, font_size=sp(16), bold=True,
                        halign="center",
                        theme_text_color="Custom",
                        text_color=(0.10, 0.25, 0.45, 1.0), size_hint_x=0.32)
        stage = MDLabel(text=shape_fa(FA["lb_stage"] + " " + fa_num(entry["level"])),
                        font_name=FONT_NAME, font_size=sp(14), halign="center",
                        theme_text_color="Custom",
                        text_color=(0.25, 0.3, 0.4, 1.0), size_hint_x=0.34)
        date_lbl = MDLabel(text=shape_fa(entry_date),
                           font_name=FONT_NAME, font_size=sp(12), halign="center",
                           theme_text_color="Custom",
                           text_color=(0.5, 0.52, 0.58, 1.0), size_hint_x=0.34)

        # ترتیب RTL: رتبه راست → امتیاز → مرحله → تاریخ چپ
        card.add_widget(date_lbl)
        card.add_widget(stage)
        card.add_widget(score)
        card.add_widget(rank_view)
        return card

    # ------------------------------------------------------------ منطق
    def _app(self):
        from kivymd.app import MDApp
        return MDApp.get_running_app()

    def refresh(self):
        """بازخوانی رکوردها از storage (پس از برد/باخت یا ورود به صفحه)."""
        if not _KIVYMD_OK:
            return
        self._rows_box.clear_widgets()
        rows = lb.get_top_scores(limit=10, mode=self._mode)
        if not rows:
            empty = MDLabel(text=shape_fa(FA["leaderboard_empty"]),
                            font_name=FONT_NAME, halign="center",
                            font_size=sp(15),
                            theme_text_color="Custom",
                            text_color=(0.5, 0.52, 0.58, 1.0),
                            size_hint_y=None, height=dp(60))
            self._rows_box.add_widget(empty)
            return
        for rank, entry in enumerate(rows, start=1):
            self._rows_box.add_widget(self._build_row(rank, entry))

    def _confirm_clear(self):
        """پاک کردن رکوردها با تأییدیه (سند فاز ۳ — وظیفه ۴)."""
        if self._clear_dialog is None:
            self._clear_dialog = MDDialog(
                title=shape_fa(FA["lb_clear"]),
                text=shape_fa(FA["lb_clear_confirm"]),
                buttons=[
                    MDFlatButton(text=shape_fa(FA["btn_yes"]),
                                 font_name=FONT_NAME,
                                 theme_text_color="Custom",
                                 text_color=(0.85, 0.25, 0.25, 1.0),
                                 on_release=lambda *_: self._do_clear()),
                    MDFlatButton(text=shape_fa(FA["btn_no"]),
                                 font_name=FONT_NAME,
                                 on_release=lambda *_: self._clear_dialog.dismiss()),
                ],
            )
        self._clear_dialog.open()

    def _do_clear(self):
        lb.clear_scores()
        self._clear_dialog.dismiss()
        self.refresh()
        show_toast(self, FA["lb_cleared"])

    def on_pre_enter(self, *_args):
        self.refresh()
