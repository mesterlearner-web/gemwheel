# -*- coding: utf-8 -*-
"""کارت نمایش داستان — فاز ۳ (وظیفه ۱۰ و ۷).

داستان مینیمال: تصویر ساده (placeholder فاز ۳) + عنوان + یک جمله کوتاه.
انیمیشن ورود: fade-in ملایم (سند فاز ۳ — وظیفه ۷).
"""

import os

from kivy.animation import Animation
from kivy.metrics import dp, sp
from kivy.uix.image import Image

from src.config import IMAGES_DIR
from src.core.story import get_story  # منطق خالص داستان (تست‌پذیر در CI)
from src.utils.text_utils import shape_fa

try:
    from kivymd.uix.card import MDCard
    from kivymd.uix.label import MDLabel
    _KIVYMD_OK = True
except Exception:  # noqa: BLE001 — تست هدلس بدون نمایشگر
    _KIVYMD_OK = False


class StoryCard(MDCard if _KIVYMD_OK else object):
    """کارت داستان با fade-in — محتوا با setup(level) پر می‌شود."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not _KIVYMD_OK:
            return
        self.orientation = "vertical"
        self.padding = dp(18)
        self.spacing = dp(12)
        self.radius = [dp(18)]
        self.md_bg_color = (1.0, 1.0, 1.0, 0.95)
        self.elevation = 2

        self._image = Image(size_hint=(1, None), height=dp(150),
                            allow_stretch=True, keep_ratio=True)
        self._title = MDLabel(font_style="H5", halign="center",
                              theme_text_color="Custom",
                              text_color=(0.10, 0.22, 0.45, 1.0),
                              bold=True)
        self._text = MDLabel(font_style="Body1", halign="center",
                             theme_text_color="Custom",
                             text_color=(0.20, 0.24, 0.32, 1.0))
        for widget in (self._image, self._title, self._text):
            self.add_widget(widget)

    def setup(self, milestone_level):
        """پر کردن کارت برای نقطه عطف — و fade-in ملایم (سند فاز ۳)."""
        story = get_story(milestone_level)
        if not _KIVYMD_OK:
            return story
        img_path = os.path.join(IMAGES_DIR, "story",
                                "story_%d.png" % story["level"])
        if os.path.exists(img_path):
            self._image.source = img_path
        from src.utils.text_utils import fa_num
        self._title.text = shape_fa(
            "%s — مرحله %s" % (story["title"], fa_num(story["level"])))
        self._text.text = shape_fa(story["text"])
        self.fade_in()
        return story

    def fade_in(self):
        """انیمیشن ورود — fade-in ملایم (سند فاز ۳)."""
        if not _KIVYMD_OK:
            return
        self.opacity = 0
        Animation(opacity=1.0, d=0.45, t="in_out_quad").start(self)
