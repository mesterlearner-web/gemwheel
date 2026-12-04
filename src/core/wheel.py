# -*- coding: utf-8 -*-
"""کلاس چرخ — چرخش مستقل از FPS، مدیریت جواهرات و مکانیک معکوس‌شدن (فاز ۲).

مسئولیت‌ها:
    - نگهداری مرکز/شعاع، زاویه فعلی، سرعت و جهت چرخش (به‌روزرسانی با dt)
    - مدیریت لیست جواهرات: افزودن/حذف/جست‌وجوی زاویه‌ای/بررسی خالی بودن
    - معکوس‌شدن دوره‌ای چرخش با هشدار ۱.۵ ثانیه‌ای (سند فاز ۲ — وظیفه ۲)

مسئولیت‌های خارج از محدوده:
    - رسم بصری            → gameplay (placeholder فاز ۱) و widgets (فاز ۳)
    - تشخیص برخورد        → core/collision.py
    - سیاست سختی/پیکربندی  → core/difficulty.py (setup_reversal از آن تغذیه می‌شود)
"""

import logging

from src.constants import (BASE_ROTATION_SPEED, DEFAULT_SEGMENTS,
                           REVERSAL_WARNING_TIME)
from src.utils.math_utils import angular_difference, normalize_angle

log = logging.getLogger(__name__)


class Wheel:
    """چرخ دایره‌ای طلایی با N بخش؛ روی هر بخش یک جواهر (سند فاز ۱ + فاز ۲).

    Attributes:
        center: مرکز چرخ (x, y)
        radius: شعاع چرخ (پیکسل)
        rotation_speed: سرعت زاویه‌ای (درجه بر ثانیه)
        rotation_direction: جهت چرخش (+1 یا -1)
        current_angle: زاویه فعلی چرخ — همیشه در بازه ۰..۳۶۰ (ضد سرریز)
        num_slots: تعداد بخش‌ها (۴ تا ۸)
        gems: لیست جواهرات روی چرخ
        reversal_enabled: آیا معکوس‌شدن دوره‌ای فعال است؟ (فاز ۲)
        reversal_interval: فاصله زمانی بین معکوس‌ها (ثانیه)
        warning_active: آیا هشدار قبل از معکوس‌شدن در حال نمایش است؟
        warning_time_left: زمان باقی‌مانده تا معکوس‌شدن (ثانیه؛ فقط هنگام هشدار)
        on_reversal_callback: callback لحظه معکوس‌شدن — آماده صدا/لرزش فاز ۴
        on_warning_callback: callback شروع هشدار — آماده صدا/لرزش فاز ۴
    """

    def __init__(self, center=(0.0, 0.0), radius=100.0,
                 rotation_speed=BASE_ROTATION_SPEED, num_slots=DEFAULT_SEGMENTS,
                 direction=1):
        assert direction in (1, -1), "جهت فقط ۱ (ساعتگرد) یا -۱ (پادساعتگرد)"
        assert int(num_slots) >= 1, "تعداد بخش‌ها باید حداقل ۱ باشد"
        self.center = (float(center[0]), float(center[1]))
        self.radius = float(radius)
        self.rotation_speed = float(rotation_speed)
        self.rotation_direction = int(direction)
        self.current_angle = 0.0
        self.num_slots = int(num_slots)
        self.gems = []

        # ---------------- معکوس‌شدن (سند فاز ۲ — وظیفه ۲) ----------------
        self.reversal_enabled = False
        self.reversal_interval = 0.0
        self.reversal_warning_time = REVERSAL_WARNING_TIME
        self.time_since_last_reversal = 0.0
        self.warning_active = False
        self.warning_time_left = 0.0
        self.on_reversal_callback = None
        self.on_warning_callback = None

    # ---------------- سازگاری نام‌های فاز ۰ ----------------
    @property
    def angle(self):
        """نام فاز ۰ زاویه چرخ (مستعار current_angle)."""
        return self.current_angle

    @angle.setter
    def angle(self, value):
        self.current_angle = normalize_angle(value)

    @property
    def speed_dps(self):
        """نام فاز ۰ سرعت (مستعار rotation_speed)."""
        return self.rotation_speed

    @speed_dps.setter
    def speed_dps(self, value):
        self.rotation_speed = float(value)

    @property
    def segments(self):
        """نام فاز ۰ تعداد بخش‌ها (مستعار num_slots)."""
        return self.num_slots

    @property
    def direction(self):
        """نام فاز ۰ جهت (مستعار rotation_direction)."""
        return self.rotation_direction

    # ---------------- چرخش (سند فاز ۱) ----------------
    def update(self, dt):
        """پیشروی زاویه چرخ + مدیریت معکوس‌شدن — همه با dt (مستقل از FPS).

        فرمول سند: current_angle += rotation_speed * rotation_direction * dt
        برای جلوگیری از سرریز عددی، زاویه همیشه با % 360 نرمال می‌شود.

        منطق معکوس‌شدن (سند فاز ۲ — وظیفه ۲):
            ۱. پس از سپری شدن ``interval − warning_time`` هشدار شروع می‌شود
               (یک‌بار — با transition False→True تا callback تکراری نشود).
            ۲. در لحظه رسیدن به ``interval``: معکوس‌شدن نرم (بدون پرش زاویه)،
               ریست تایمر و خاموشی هشدار؛ بازی ادامه پیدا می‌کند (بدون توقف).
        """
        if not dt:
            return
        dt = float(dt)
        # ۱. به‌روزرسانی چرخش عادی
        self.current_angle = normalize_angle(
            self.current_angle
            + self.rotation_speed * self.rotation_direction * dt
        )

        # ۲. مدیریت معکوس‌شدن
        if not self.reversal_enabled or self.reversal_interval <= 0:
            return
        self.time_since_last_reversal += dt

        # شروع هشدار (فقط یک‌بار در هر چرخه — transition False→True)
        if (self.time_since_last_reversal
                >= self.reversal_interval - self.reversal_warning_time):
            if not self.warning_active:
                self.warning_active = True
                log.debug("هشدار معکوس‌شدن آغاز شد (%.2fs مانده)",
                          self.reversal_interval - self.time_since_last_reversal)
                if self.on_warning_callback:
                    try:
                        self.on_warning_callback()
                    except Exception:  # noqa: BLE001 — خطای شنونده بازی را نمی‌شکند
                        log.exception("خطا در on_warning_callback")
            self.warning_time_left = max(
                0.0, self.reversal_interval - self.time_since_last_reversal)

        # اجرای معکوس‌شدن — نرم و بدون توقف بازی
        if self.time_since_last_reversal >= self.reversal_interval:
            self.reverse_direction()
            self.time_since_last_reversal = 0.0
            self.warning_active = False
            self.warning_time_left = 0.0

    def setup_reversal(self, enabled, interval=None,
                       warning_time=REVERSAL_WARNING_TIME,
                       on_reversal=None, on_warning=None):
        """پیکربندی معکوس‌شدن برای مرحله جاری (از gameplay.load_level).

        Args:
            enabled: فعال/غیرفعال (از difficulty.get_level_config)
            interval: فاصله بین معکوس‌ها (ثانیه) — الزاماً مثبت هنگام فعال بودن
            warning_time: مدت هشدار قبل از معکوس (پیش‌فرض ۱.۵ — سند فاز ۲)
            on_reversal: callback لحظه معکوس‌شدن (صدا/لرزش — فاز ۴)
            on_warning: callback شروع هشدار (صدا/لرزش — فاز ۴)
        """
        self.reversal_enabled = bool(enabled)
        self.reversal_interval = float(interval) if (enabled and interval) else 0.0
        self.reversal_warning_time = float(warning_time)
        self.on_reversal_callback = on_reversal
        self.on_warning_callback = on_warning
        # ریست وضعیت چرخه معکوس‌شدن برای مرحله تازه
        self.time_since_last_reversal = 0.0
        self.warning_active = False
        self.warning_time_left = 0.0

    def reverse_direction(self):
        """معکوس‌کردن جهت چرخش با حفظ زاویه فعلی — تغییر نرم، بدون پرش (فاز ۲)."""
        self.rotation_direction *= -1
        log.debug("جهت چرخش معکوس شد → %s", self.rotation_direction)
        if self.on_reversal_callback:
            try:
                self.on_reversal_callback()
            except Exception:  # noqa: BLE001 — جداسازی خطای شنونده‌ها
                log.exception("خطا در on_reversal_callback")

    # ---------------- جواهرات (سند فاز ۱) ----------------
    def add_gem(self, gem):
        """افزودن جواهر به چرخ."""
        self.gems.append(gem)

    def remove_gem(self, gem):
        """حذف جواهر پس از شکستن (اگر در لیست باشد)."""
        if gem in self.gems:
            self.gems.remove(gem)

    def active_gems(self):
        """فهرست جواهرات فعال — بهینه‌سازی: فقط فعال‌ها برمی‌گردند."""
        return [g for g in self.gems if g.is_active]

    def world_angle_of(self, gem):
        """زاویه جهانی جواهر = زاویه محلی + زاویه چرخ (قرارداد فاز ۰)."""
        return gem.get_current_angle(self.current_angle)

    def get_gem_at_angle(self, angle):
        """یافتن جواهر فعالی که در یک زاویه مشخص قرار دارد.

        نزدیک‌ترین جواهر فعال انتخاب می‌شود؛ اگر فاصله‌اش از نیم‌قوس بخش
        (180/num_slots) بیشتر باشد یعنی در قوس هیچ جواهری نیست → None.
        """
        half_slot = 180.0 / self.num_slots
        best, best_gap = None, None
        for gem in self.gems:
            if not gem.is_active:
                continue
            gap = angular_difference(gem.get_current_angle(self.current_angle), angle)
            if best_gap is None or gap < best_gap:
                best, best_gap = gem, gap
        if best is not None and best_gap <= half_slot:
            return best
        return None

    def is_empty(self):
        """بررسی خالی شدن چرخ از جواهرات فعال (شرط برد)."""
        return not any(g.is_active for g in self.gems)
