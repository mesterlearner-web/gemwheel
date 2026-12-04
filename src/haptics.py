# -*- coding: utf-8 -*-
"""مدیریت لرزش (بازخورد لمسی) — پیاده‌سازی کامل فاز ۴ (سند — وظیفه ۲).

الگوهای لرزش متمایز برای هر رویداد (حس بازی):
    short   (۲۰ms)                    → شلیک
    medium  (۶۰ms)                    → شکستن جواهر
    error   ([0,50,80,100])           → خطا — الگودار برای تمایز حسی
    warning (۴۰ms)                    → هشدار قبل از معکوس‌شدن چرخ
    reward  ([0,40,60,40,60,80])      → برد/جایزه — الگوی جشن

مقاوم‌سازی (سند):
    * اندروید: Vibrator از طریق jnius (autoclass) — با پشتیبانی از
      VibratorManager اندروید ۱۲+ (API ۳۱) و fallback سرویس قدیمی.
    * دسکتاپ/تست: تمام توابع vibrate_* بدون خطا نادیده گرفته می‌شوند.
    * ``GEMWHEEL_SILENT=1`` لرزش را هم برای تست هدلس خاموش می‌کند.

نکته buildozer.spec: مجوز ``VIBRATE`` الزامی است (در spec نهایی تنظیم شد).
"""

import logging
import os

from src.utils.logger import get_logger

log = get_logger("haptics")

SILENT_ENV = "GEMWHEEL_SILENT"

try:
    from kivy.utils import platform
except Exception:  # noqa: BLE001 — تست خالص بدون Kivy
    platform = None

IS_ANDROID = platform == "android"

# ---------------------------------------------------------------- jnius
_vibrator = None
_vibration_enabled = True
_VIBRATOR_READY = False

if IS_ANDROID and not os.environ.get(SILENT_ENV) == "1":
    try:
        from jnius import autoclass

        Context = autoclass("android.content.Context")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        activity = PythonActivity.mActivity

        # اندروید ۱۲+ (API ۳۱): VibratorManager — سرویس قدیمی deprecated است
        _vibrator = None
        try:
            sdk_int = activity.getApplicationInfo().targetSdkVersion
        except Exception:  # noqa: BLE001
            sdk_int = 0
        try:
            manager = activity.getSystemService(Context.VIBRATOR_MANAGER_SERVICE)
            if manager is not None:
                _vibrator = manager.getDefaultVibrator()
        except Exception:  # noqa: BLE001 — اندروید < ۳۱ یا عدم دسترسی
            _vibrator = None
        if _vibrator is None:
            _vibrator = activity.getSystemService(Context.VIBRATOR_SERVICE)

        if _vibrator is not None and hasattr(_vibrator, "hasVibrator"):
            if not _vibrator.hasVibrator():
                _vibrator = None
        _VIBRATOR_READY = _vibrator is not None
        log.info("Vibrator اندروید آماده شد: %s", _VIBRATOR_READY)
    except Exception as exc:  # noqa: BLE001 — نبود jnius/دسترسی → امن ادامه بده
        log.warning("راه‌اندازی Vibrator ناموفق: %s", exc)
        _vibrator = None
        _VIBRATOR_READY = False


def _initialize():
    """خواندن تنظیمات لرزش از storage — امن روی همه سکوها."""
    global _vibration_enabled
    try:
        from src import storage
        settings = storage.get_settings()
        _vibration_enabled = bool(settings.get("vibration_enabled", True))
    except Exception:  # noqa: BLE001 — storage هرگز لرزش را نمی‌شکند
        _vibration_enabled = True


def _vibrate(duration_ms):
    """لرزش ساده با مدت مشخص — دسکتاپ: no-op بدون خطا."""
    if not _vibration_enabled or _vibrator is None:
        return
    try:
        _vibrator.vibrate(int(duration_ms))
    except Exception as exc:  # noqa: BLE001 — لرزش هرگز بازی را نمی‌شکند
        log.debug("لرزش ناموفق: %s", exc)


def _vibrate_pattern(pattern):
    """لرزش الگودار — [تأخیر، لرزش، تأخیر، لرزش، ...] (milli‌ثانیه)."""
    if not _vibration_enabled or _vibrator is None:
        return
    try:
        _vibrator.vibrate([int(x) for x in pattern], -1)
    except Exception as exc:  # noqa: BLE001
        log.debug("لرزش الگودار ناموفق: %s", exc)


def vibrate_short():
    """لرزش کوتاه — شلیک تیر (سند: ۲۰ میلی‌ثانیه)."""
    _vibrate(20)


def vibrate_medium():
    """لرزش متوسط — شکستن جواهر (سند: ۶۰ میلی‌ثانیه)."""
    _vibrate(60)


def vibrate_error():
    """لرزش الگودار — خطای رنگ اشتباه (سند: [0, 50, 80, 100])."""
    _vibrate_pattern([0, 50, 80, 100])


def vibrate_warning():
    """لرزش کوتاه هشدار — قبل از معکوس‌شدن چرخ (سند: ۴۰ میلی‌ثانیه)."""
    _vibrate(40)


def vibrate_reward():
    """لرزش جشن — برد/جایزه (سند: [0, 40, 60, 40, 60, 80])."""
    _vibrate_pattern([0, 40, 60, 40, 60, 80])


# نام اسکلت فاز ۰ — سازگاری با کدهای قدیمی (اگر کجا استفاده شده باشد)
class HapticsManager:  # pragma: no cover — لایه سازگاری
    """لایه سازگاری اسکلت فاز ۰ — به API ماژولی سند فاز ۴ اشاره می‌کند."""

    DURATION_SHORT_MS = 20
    DURATION_MEDIUM_MS = 60
    ERROR_PATTERN_MS = (0, 50, 80, 100)

    def __init__(self, enabled=True):
        self.enabled = enabled
        if not enabled:
            set_enabled(False)

    def _vibrate(self, duration_ms):
        _vibrate(duration_ms)

    def vibrate_short(self):
        vibrate_short()

    def vibrate_medium(self):
        vibrate_medium()

    def vibrate_error_pattern(self):
        vibrate_error()

    def set_enabled(self, enabled):
        set_enabled(enabled)


def set_enabled(enabled):
    """روشن/خاموش کردن لرزش از تنظیمات — ذخیره فوری (سند فاز ۴ — وظیفه ۸)."""
    global _vibration_enabled
    _vibration_enabled = bool(enabled)
    try:
        from src import storage
        storage.update_setting("vibration_enabled", _vibration_enabled)
    except Exception:  # noqa: BLE001
        log.warning("ذخیره تنظیم لرزش ناموفق بود")


def is_available():
    """آیا سخت‌افزار لرزش در دسترس است؟ (اندروید: بله — دسکتاپ: خیر)"""
    return _VIBRATOR_READY


# راه‌اندازی در زمان import — قرارداد سند فاز ۴
_initialize()
