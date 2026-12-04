# -*- coding: utf-8 -*-
"""ابزار متن فارسی برای Kivy — شکل‌دهی حروف + راست‌به‌چپ + ارقام فارسی (فاز ۱).

Kivy حروف عربی/فارسی را چسبیده و راست‌به‌چپ رندر نمی‌کند؛ اگر بسته‌های
اختیاری arabic-reshaper و python-bidi نصب باشند، متن به‌درستی شکل‌دهی
می‌شود؛ در غیر این صورت متن خام برمی‌گردد (اجرای برنامه و تست هدلس
نباید به نبودِ بسته اختیاری حساس باشد — fallback امن).

استفاده در فاز ۱: HUD (امتیاز/جان/مرحله) و پیام برد/باخت.
"""

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

try:  # pragma: no cover — وابسته به محیط نصب
    import arabic_reshaper
    from bidi.algorithm import get_display

    _SHAPING_OK = True
except Exception:  # noqa: BLE001 — نبود بسته اختیاری نباید برنامه را بشکند
    _SHAPING_OK = False


def shape_fa(text):
    """شکل‌دهی + راست‌به‌چپ‌سازی متن فارسی برای رندر صحیح در Kivy.

    اگر بسته‌های اختیاری نصب نباشند، همان متن خام برمی‌گردد.
    """
    if not _SHAPING_OK or not text:
        return text
    try:
        return get_display(arabic_reshaper.reshape(text))
    except Exception:  # noqa: BLE001 — هیچ متنی نباید رندر را بشکند
        return text


def fa_num(value):
    """تبدیل ارقام لاتین به ارقام فارسی (۱۲۳ → ۱۲۳) برای نمایش HUD."""
    return str(value).translate(FA_DIGITS)
