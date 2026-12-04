# -*- coding: utf-8 -*-
"""پیکربندی مرکزی لاگ‌گیری — همه ماژول‌ها از این‌جا logger می‌گیرند.

سطح لاگ از متغیر محیطی GEMWHEEL_LOGLEVEL خوانده می‌شود (پیش‌فرض INFO).
مثال:  GEMWHEEL_LOGLEVEL=DEBUG python main.py
"""

import logging
import os

_CONFIGURED = False

_LOG_FORMAT = "[%(asctime)s] [%(name)s] %(levelname)s: %(message)s"
_LOG_DATEFMT = "%H:%M:%S"


def _ensure_configured():
    """یک‌بار پیکربندی ریشه لاگ (بدون تکرار handler)."""
    global _CONFIGURED
    if not _CONFIGURED:
        level_name = os.environ.get("GEMWHEEL_LOGLEVEL", "INFO").upper()
        level = getattr(logging, level_name, logging.INFO)
        logging.basicConfig(level=level, format=_LOG_FORMAT, datefmt=_LOG_DATEFMT)
        _CONFIGURED = True


def get_logger(name):
    """یک logger استاندارد با فرمت یکسان پروژه برمی‌گرداند."""
    _ensure_configured()
    return logging.getLogger(name)
