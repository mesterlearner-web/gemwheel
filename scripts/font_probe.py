# -*- coding: utf-8 -*-
"""پروب رندر فونت فارسی — تشخیص دقیق ترکیب خراب (فاز ۵ — QA).

چهار برچسب A/B/C/D: kivy Label معمولی/Bold، MDLabel معمولی/Bold
همه با فونت Vazirmatn و متن فارسی شکل‌دهی‌شده. خروجی PNG زیر Xvfb.
اجرا:
    Xvfb :77 ... & DISPLAY=:77 KIVY_DPI=480 python scripts/font_probe.py
سپس با ffmpeg x11grab عکس گرفته می‌شود (خودکار).
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kivy.config import Config

Config.set("graphics", "maxfps", "60")
Config.set("graphics", "width", "1080")
Config.set("graphics", "height", "1920")
Config.set("graphics", "position", "custom")
Config.set("graphics", "left", "0")
Config.set("graphics", "top", "0")

from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from kivymd.app import MDApp
from kivymd.uix.label import MDLabel

from src.config import FONT_BOLD_PATH, FONT_NAME, FONT_PATH
from src.utils.text_utils import shape_fa

TEXT = shape_fa("چرخ جواهرات — شروع بازی")


class ProbeApp(MDApp):
    def build(self):
        from kivy.core.window import Window
        Window.clearcolor = (1, 1, 0.9, 1)
        print("PROBE_WINDOW_SIZE", Window.size, flush=True)
        if os.path.exists(FONT_PATH):
            if os.path.exists(FONT_BOLD_PATH):
                LabelBase.register(name=FONT_NAME, fn_regular=FONT_PATH,
                                   fn_bold=FONT_BOLD_PATH)
            else:
                LabelBase.register(name=FONT_NAME, fn_regular=FONT_PATH)
        box = BoxLayout(orientation="vertical", spacing=10, padding=10)
        box.add_widget(Label(text="A kivy-Label " + TEXT,
                             font_name=FONT_NAME, font_size="28sp",
                             color=(0, 0, 0, 1)))
        box.add_widget(Label(text="B kivy-Label bold " + TEXT,
                             font_name=FONT_NAME, bold=True,
                             font_size="28sp", color=(0, 0, 0, 1)))
        box.add_widget(MDLabel(text="C MDLabel " + TEXT,
                               font_name=FONT_NAME, font_size="28sp",
                               theme_text_color="Custom",
                               text_color=(0, 0, 0, 1)))
        box.add_widget(MDLabel(text="D MDLabel bold " + TEXT,
                               font_name=FONT_NAME, bold=True,
                               font_size="28sp", theme_text_color="Custom",
                               text_color=(0, 0, 0, 1)))
        Clock.schedule_once(self._capture, 4.0)
        return box

    def _capture(self, _dt):
        out = "/tmp/font_probe.png"
        from kivy.core.window import Window
        print("PROBE_FINAL_SIZE", Window.size,
              "left/top", Window.left, Window.top, flush=True)
        size = "1080x1920"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab",
                 "-draw_mouse", "0", "-video_size", size,
                 "-i", os.environ.get("DISPLAY", ":0"), "-frames:v", "1",
                 out], check=True)
        except Exception as exc:
            print("PROBE_GRAB_FAIL", exc, flush=True)
            Window.screenshot(name=out)
        print("PROBE_SAVED", out, flush=True)
        self.stop()


if __name__ == "__main__":
    ProbeApp().run()
