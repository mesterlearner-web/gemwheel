# -*- coding: utf-8 -*-
"""صفحه فروشگاه اسکین‌ها — پیاده‌سازی کامل فاز ۳ (وظیفه ۳ سند).

ساختار (سند فاز ۳):
    * دو تب: «اسکین تیر» و «اسکین چرخ» (MDTabs)
    * فیلتر: همه / خریداری‌شده / قفل
    * نمایشگر سکه بالای صفحه
    * هر آیتم: پیش‌نمایش + نام + توضیح + قیمت + دکمه خرید/انتخاب
    * اسکین‌های قفل با آیکون قفل و پیش‌نمایش کم‌رنگ

منطق خرید در src/core/shop.py است (خالص و تست‌پذیر) و این صفحه فقط View است.
اسکین‌ها فقط بصری‌اند — بدون مزیت گیم‌پلی (عدالت بازی، هشدار ۵ سند فاز ۳).
"""

import os

from kivy.metrics import dp, sp
from kivy.uix.image import Image
from kivy.uix.screenmanager import Screen

from src.config import FONT_NAME, IMAGES_DIR
from src.constants import (GOLD_RGB, UI_BLUE_RGB, UI_SUCCESS_RGB,
                           UI_WHITE_RGB)
from src.core.shop import equip_skin, filter_skins, get_skin_catalog, purchase_skin
from src.storage import get_owned_skins, get_player_coins
from src.strings_fa import FA
from src.utils.text_utils import fa_num, shape_fa
from src.utils.ui_utils import show_toast

try:
    from kivymd.uix.button import MDRaisedButton, MDFlatButton
    from kivymd.uix.card import MDCard
    from kivymd.uix.floatlayout import MDFloatLayout
    from kivymd.uix.label import MDIcon, MDLabel
    from kivymd.uix.scrollview import MDScrollView
    from kivymd.uix.tab import MDTabs, MDTabsBase
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001
    _KIVYMD_OK = False

SKIN_PREVIEW_PATH = os.path.join(IMAGES_DIR, "skins", "%s.png")

FILTERS = (("all", "shop_filter_all"), ("owned", "shop_filter_owned"),
           ("locked", "shop_filter_locked"))


if _KIVYMD_OK:
    class ShopTab(MDFloatLayout, MDTabsBase):
        """تب فروشگاه — سازگار با MDTabs نسخه ۱.۲."""
else:  # pragma: no cover
    ShopTab = None


class ShopScreen(Screen):
    """فروشگاه اسکین‌ها — پرداخت با سکه درون‌بازی (بدون پرداخت واقعی)."""

    SCREEN_NAME = "shop"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._filter_mode = "all"
        self._tabs = {}
        if _KIVYMD_OK:
            self._build_ui()

    # ------------------------------------------------------------ ساخت UI
    def _build_ui(self):
        root = MDFloatLayout()
        self.add_widget(root)
        self._root = root

        from kivymd.uix.boxlayout import MDBoxLayout

        title = MDLabel(text=shape_fa(FA["shop_title"]),
                        font_name=FONT_NAME, font_size=sp(28), halign="center",
                        bold=True, theme_text_color="Custom",
                        text_color=UI_WHITE_RGB,
                        size_hint=(0.7, None), height=dp(46),
                        pos_hint={"top": 0.97, "right": 0.96})

        from src.widgets.coin_display import CoinDisplay
        self._coins = CoinDisplay(icon_name="cash",
                                  pos_hint={"left": 0.03, "top": 0.965})

        # فیلترها — سه چیپ ساده (سند فاز ۳: همه/خریداری‌شده/قفل)
        chips = MDBoxLayout(orientation="horizontal", spacing=dp(8),
                            size_hint=(None, None), size=(dp(280), dp(40)),
                            pos_hint={"center_x": 0.5, "top": 0.875})
        self._chip_buttons = {}
        for mode, key in FILTERS:
            chip = MDFlatButton(text=shape_fa(FA[key]), font_name=FONT_NAME,
                                theme_text_color="Custom",
                                text_color=UI_WHITE_RGB,
                                size_hint=(None, None),
                                size=(dp(86), dp(38)))
            chip.bind(on_release=lambda btn, m=mode: self.set_filter(m))
            chips.add_widget(chip)
            self._chip_buttons[mode] = chip

        # تب‌ها (سند فاز ۳ — وظیفه ۳)
        # ⚠ باگ شناخته‌شده KivyMD 1.2: ارسال kwargs به سازنده MDTabs باعث
        # فراخوانی on_size قبل از ساخته‌شدن carousel می‌شود — پس از ساخت
        # بدون آرگومان، خصوصیت‌ها را جداگانه تنظیم می‌کنیم.
        self._tab_widget = MDTabs()
        # فاز ۵ (QA): MDTabs.add_widget فونت لیبل تب را با MDTabs.font_name
        # (پیش‌فرض Roboto) بازنویسی می‌کند → عنوان فارسی تب مربع می‌شد.
        self._tab_widget.font_name = FONT_NAME
        self._tab_widget.background_color = (0.07, 0.16, 0.34, 0.55)
        self._tab_widget.text_color_active = (1.0, 0.84, 0.0, 1.0)
        self._tab_widget.size_hint = (0.94, None)
        self._tab_widget.height = dp(560)
        self._tab_widget.pos_hint = {"center_x": 0.5, "center_y": 0.40}
        self._tab_widget.bind(on_switch_tab=self._on_switch_tab)
        self._tab_views = {}
        for category, title_key in (("arrow", "shop_arrow_tab"),
                                    ("wheel", "shop_wheel_tab")):
            # ⚠ در KivyMD 1.2 نام خصوصیت عنوان تب «title» است (نه «text»)
            tab = ShopTab(title=shape_fa(FA[title_key]))
            scroll = MDScrollView(
                size_hint=(1, 1),
                pos_hint={"center_x": 0.5, "center_y": 0.5},
                do_scroll_x=False,
                bar_width=dp(4))
            from kivymd.uix.list import MDList
            scroll.add_widget(MDList(spacing=dp(8), padding=[dp(6), dp(6)]))
            tab.add_widget(scroll)
            self._tab_widget.add_widget(tab)
            self._tab_views[category] = scroll
        self._tabs = self._tab_views

        btn_back = MDRaisedButton(
            text=shape_fa(FA["btn_back"]), font_name=FONT_NAME,
            md_bg_color=UI_BLUE_RGB,
            size_hint=(0.4, None), height=dp(48),
            pos_hint={"center_x": 0.5, "y": 0.015},
            on_release=lambda *_: self._app().nav.go_to_menu(),
            elevation=0)

        for widget in (title, self._coins, chips, self._tab_widget, btn_back):
            root.add_widget(widget)

        self._highlight_filter()

    # ------------------------------------------------------------ فیلتر
    def set_filter(self, mode):
        """تغییر فیلتر و بازسازی هر دو لیست (سند فاز ۳)."""
        self._filter_mode = mode
        self._highlight_filter()
        self._refresh_lists()

    def _highlight_filter(self):
        """بازتاب فیلتر فعال روی چیپ‌ها."""
        for mode, chip in self._chip_buttons.items():
            active = (mode == self._filter_mode)
            chip.md_bg_color = (1.0, 0.84, 0.0, 0.9) if active else \
                (1.0, 1.0, 1.0, 0.12)
            chip.text_color = (0.1, 0.15, 0.3, 1.0) if active else UI_WHITE_RGB

    def _on_switch_tab(self, tab):
        """سوییچ تب — فقط برای پایداری؛ لیست‌ها از قبل ساخته شده‌اند."""
        return True

    # ------------------------------------------------------------ لیست‌ها
    def _refresh_lists(self):
        """بازسازی آیتم‌های هر تب بر اساس فیلتر جاری (سند فاز ۳)."""
        owned = set(get_owned_skins())
        for category, scroll in self._tab_views.items():
            md_list = scroll.children[0]
            md_list.clear_widgets()
            items = filter_skins(get_skin_catalog(category),
                                 self._filter_mode, owned)
            for item in items:
                md_list.add_widget(self._build_item_row(item, owned))

    def _build_item_row(self, item, owned):
        """ساخت ردیف آیتم فروشگاه — کارت با پیش‌نمایش/نام/قیمت/دکمه."""
        from kivymd.uix.boxlayout import MDBoxLayout

        skin_id = item["id"]
        is_owned = skin_id in owned
        equipped = self._is_equipped(skin_id)

        card = MDCard(orientation="horizontal", radius=[dp(12)],
                      md_bg_color=(1.0, 1.0, 1.0, 0.95),
                      padding=dp(8), spacing=dp(10),
                      size_hint=(1, None), height=dp(86),
                      pos_hint={"center_x": 0.5},
                      elevation=1 if not is_owned else 0)

        # ---- پیش‌نمایش (تصویر تولیدشده فاز ۳) ----
        preview_path = SKIN_PREVIEW_PATH % skin_id
        preview = Image(source=preview_path if os.path.exists(preview_path)
                        else "", size_hint=(None, None),
                        size=(dp(58), dp(58)),
                        pos_hint={"center_y": 0.5})
        if not is_owned:
            preview.opacity = 0.45  # آیتم قفل کم‌رنگ (سند فاز ۳)

        texts = MDBoxLayout(orientation="vertical", size_hint_x=1)
        name_row = MDBoxLayout(orientation="horizontal", spacing=dp(4),
                               size_hint_y=None, height=dp(26))
        name = MDLabel(text=shape_fa(item["name"]), font_name=FONT_NAME,
                       font_size=sp(16), bold=True, halign="right",
                       theme_text_color="Custom",
                       text_color=(0.12, 0.2, 0.35, 1.0))
        name_row.add_widget(name)
        if not is_owned:
            name_row.add_widget(MDIcon(icon="lock",
                                       theme_text_color="Custom",
                                       text_color=(0.35, 0.38, 0.45, 1.0),
                                       font_size=sp(16),
                                       size_hint=(None, None),
                                       size=(dp(20), dp(20))))
        desc = MDLabel(text=shape_fa(item["desc"]), font_name=FONT_NAME,
                       font_size=sp(12), halign="right",
                       theme_text_color="Custom",
                       text_color=(0.45, 0.48, 0.55, 1.0))
        texts.add_widget(name_row)
        texts.add_widget(desc)

        # ---- دکمه عمل (خرید / انتخاب / در حال استفاده) ----
        action = self._build_action_button(item, is_owned, equipped)

        card.add_widget(action)
        card.add_widget(texts)
        card.add_widget(preview)
        return card

    def _build_action_button(self, item, is_owned, equipped):
        """دکمه عمل با توجه به وضعیت مالکیت/انتخاب (سند فاز ۳)."""
        from kivymd.uix.button import MDRaisedButton

        skin_id, price = item["id"], int(item["price"])
        if equipped:
            btn = MDRaisedButton(
                text=shape_fa(FA["shop_equipped"]), font_name=FONT_NAME,
                md_bg_color=(0.5, 0.52, 0.56, 1.0), disabled=True,
                size_hint=(None, None), size=(dp(104), dp(44)),
                pos_hint={"center_y": 0.5},
            elevation=0)
        elif is_owned:
            btn = MDRaisedButton(
                text=shape_fa(FA["shop_equip"]), font_name=FONT_NAME,
                md_bg_color=UI_SUCCESS_RGB,
                size_hint=(None, None), size=(dp(104), dp(44)),
                pos_hint={"center_y": 0.5},
                on_release=lambda *_: self._equip(skin_id),
            elevation=0)
        else:
            label = (shape_fa(FA["shop_free"]) if price == 0
                     else shape_fa(fa_num(price)))
            btn = MDRaisedButton(
                text=label, font_name=FONT_NAME,
                md_bg_color=UI_BLUE_RGB,
                size_hint=(None, None), size=(dp(104), dp(44)),
                pos_hint={"center_y": 0.5},
                on_release=lambda *_: self._buy(skin_id),
            elevation=0)
        btn._skin_id = skin_id
        return btn

    def _is_equipped(self, skin_id):
        """آیا این اسکین در حال استفاده است؟ (storage — equipped_*)."""
        from src.storage import load_data
        skins = load_data()["skins"]
        return skin_id in (skins["equipped_arrow"], skins["equipped_wheel"])

    # ------------------------------------------------------------ منطق
    def _app(self):
        from kivymd.app import MDApp
        return MDApp.get_running_app()

    def _buy(self, skin_id):
        """خرید اسکین — نتیجه با توست نمایش داده می‌شود (قرارداد سند فاز ۳)."""
        result = purchase_skin(skin_id)
        show_toast(self, result["message"])
        self.refresh()

    def _equip(self, skin_id):
        """انتخاب اسکین خریداری‌شده — فوراً در گیم‌پلی اعمال می‌شود."""
        if equip_skin(skin_id):
            show_toast(self, FA["shop_equipped"])
        self.refresh()

    # ------------------------------------------------------------ چرخه صفحه
    def refresh(self):
        """به‌روزرسانی سکه + لیست‌ها (پس از خرید/بازگشت به صفحه)."""
        if not _KIVYMD_OK:
            return
        try:
            self._coins.refresh()
            self._refresh_lists()
        except Exception:  # noqa: BLE001 — فروشگاه هرگز نباید بشکند
            pass

    def on_pre_enter(self, *_args):
        self.refresh()
