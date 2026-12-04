# -*- coding: utf-8 -*-
"""ویجت‌های سفارشی Kivy — لایه نمایش (View) پروژه.

تفکیک مهم معماری:
    src/core/*     → منطق خالص (بدون Kivy) — قابل تست
    src/widgets/*  → نمایش بصری با Canvas Kivy — بدون منطق بازی
جریان داده: widgets از core/ یا از رویدادهای GameManager تغذیه می‌شوند.
"""
