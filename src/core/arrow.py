# -*- coding: utf-8 -*-
"""کلاس تیر/پرتاب‌کننده — شلیک به سمت چرخ با حرکت مستقل از FPS (فاز ۱).

مسئولیت‌ها:
    - نگهداری رنگ جاری تیر (که بازیکن باید با جواهر هم‌رنگ تطبیق دهد)
    - وضعیت پرواز، حرکت عمودی با dt و ریست فوری («فقط یک بار دیگر»)

مسئولیت‌های خارج از محدوده:
    - رسم بصری و اسکین‌ها → gameplay (فاز ۱) و widgets/arrow_widget.py (فاز ۳)
    - تشخیص نتیجه برخورد → core/collision.py
"""

import logging
import random

from src.constants import ARROW_SPEED, GEM_COLORS, HIT_ANGLE_DEG

log = logging.getLogger(__name__)


class Arrow:
    """تیر پایین صفحه که با هر لمس مستقیم به بالا شلیک می‌شود (سند فاز ۱).

    Attributes:
        start_position: موقعیت پایه تیر (x, y) — نقطه ریست پس از هر شلیک
        position: موقعیت فعلی نوک تیر (x, y)
        color_name: رنگ تیر — همیشه یکی از رنگ‌های جواهرات فعال روی چرخ
        speed: سرعت حرکت به سمت بالا (پیکسل بر ثانیه)
        is_flying: آیا تیر در حال حرکت است؟
        target_y: ارتفاع هدف — لبه پایینی چرخ (مرکز چرخ − شعاع)
        angle: زاویه برخورد تیر نسبت به مرکز چرخ (ثابت = ۲۷۰°)
    """

    STATE_IDLE = "idle"      # آماده شلیک
    STATE_FLYING = "flying"  # در حال پرواز به سمت چرخ
    STATE_COOLDOWN = "cooldown"  # رزرو فاز ۴ (در فاز ۱ ریست فوری است)

    def __init__(self, start_position, color_name="magenta",
                 speed=ARROW_SPEED, target_y=0.0):
        assert color_name in GEM_COLORS, f"رنگ نامعتبر: {color_name}"
        self.start_position = (float(start_position[0]), float(start_position[1]))
        self.position = tuple(self.start_position)
        self.color_name = color_name
        self.speed = float(speed)
        self.is_flying = False
        self.target_y = float(target_y)
        self.angle = HIT_ANGLE_DEG  # شلیک همیشه مستقیم به بالاست

    # ---------------- سازگاری نام‌های فاز ۰ ----------------
    @property
    def color(self):
        """رنگ تیر (نام رشته‌ای) — نام سند فاز ۱."""
        return self.color_name

    @property
    def state(self):
        """وضعیت گسسته فاز ۰ — از پرچم is_flying استخراج می‌شود."""
        return self.STATE_FLYING if self.is_flying else self.STATE_IDLE

    @property
    def position_y(self):
        """ارتفاع نسبی پرواز نسبت به نقطه شروع — قرارداد فاز ۰."""
        return self.position[1] - self.start_position[1]

    def assign_color(self, color_name):
        """تخصیص رنگ مشخص (قرارداد فاز ۰) — نسخه تصادفی: set_random_color()."""
        assert color_name in GEM_COLORS, f"رنگ نامعتبر: {color_name}"
        self.color_name = color_name

    # ---------------- رفتار (سند فاز ۱) ----------------
    def shoot(self):
        """شروع حرکت تیر به سمت بالا (اگر هم‌اکنون در پرواز نیست)."""
        if not self.is_flying:
            self.is_flying = True
            log.debug("تیر شلیک شد — رنگ %s", self.color_name)

    def update(self, dt):
        """به‌روزرسانی موقعیت تیر در هر فریم — با dt (مستقل از FPS)."""
        if not self.is_flying or dt <= 0:
            return
        x, y = self.position
        y += self.speed * dt
        if y >= self.target_y:  # کلَمپ: تیر از لبه چرخ عبور بصری نمی‌کند
            y = self.target_y
        self.position = (x, y)

    def reset(self):
        """بازگشت فوری تیر به موقعیت پایه برای شلیک بعدی."""
        self.position = tuple(self.start_position)
        self.is_flying = False

    def has_reached_wheel(self):
        """بررسی رسیدن تیر به ارتفاع چرخ (لبه پایینی)."""
        return self.is_flying and self.position[1] >= self.target_y

    def set_random_color(self, gems):
        """انتخاب تصادفی رنگ از بین جواهرات فعال باقی‌مانده روی چرخ.

        پس از هر شلیک موفق صدا زده می‌شود تا تیر همیشه یکی از رنگ‌های
        موجود روی چرخ را داشته باشد (تضمین حل‌شدنی بودن مرحله).
        """
        colors = [g.color_name for g in gems if g.is_active]
        if colors:
            self.color_name = random.choice(colors)
        else:
            log.warning("set_random_color بدون جواهر فعال — رنگ قبلی حفظ شد")
