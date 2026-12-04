# -*- coding: utf-8 -*-
"""سیستم ذرات شکستن جواهر — پیاده‌سازی کامل فاز ۴ (سند — وظیفه ۳ب).

قواعد عملکرد سند فاز ۴:
    * حداکثر ۵۰ ذره در هر لحظه (هشدار ۳ سند: بیشتر از این، مشکل عملکردی است)
    * بافت از «Atlas» بارگذاری می‌شود (وظیفه ۴الف) — همه ذرات یک بافت مشترک
      دارند → حداقل تغییر وضعیت GL؛ اگر Atlas نبود، Ellipse ساده (سند ۳ب).
    * «کیفیت تطبیقی»: اگر FPS مدت‌ها زیر آستانه برود، تعداد ذرات خودکار
      کاهش می‌یابد (هشدار سند: در گوشی ضعیف ذرات کم شود — تنظیم خودکار).
    * ``GEMWHEEL_LOWPERF=1`` حالت ضعیف را اجباری می‌کند (تست/گوشی قدیمی).
"""

import os
import random

from kivy.clock import Clock
from kivy.vector import Vector
from kivy.uix.widget import Widget

from src import constants as C
from src.config import ATLAS_FILE, ATLAS_PARTICLE_KEY, PARTICLE_SOFT_PNG
from src.utils.logger import get_logger

log = get_logger("particles")

LOWPERF_ENV = "GEMWHEEL_LOWPERF"


def _forced_low():
    return os.environ.get(LOWPERF_ENV) == "1"


class Particle:
    """یک ذره — موقعیت/سرعت/عمر؛ فیزیک ساده با جاذبه (سند فاز ۴)."""

    __slots__ = ("pos", "velocity", "color", "life", "initial_life", "size")

    def __init__(self, pos, color):
        self.pos = Vector(pos)
        self.velocity = Vector(random.uniform(-150, 150),
                               random.uniform(50, 250))
        self.color = color
        self.life = C.PARTICLE_LIFETIME
        self.initial_life = self.life
        self.size = random.uniform(*C.PARTICLE_SIZE_RANGE)

    def update(self, dt):
        """پیشروی فیزیک ذره — جاذبه + عمر؛ False یعنی مرده."""
        self.life -= dt / C.PARTICLE_LIFETIME * 1.0
        self.velocity.y -= C.PARTICLE_GRAVITY * dt   # جاذبه (سند)
        self.pos += self.velocity * dt
        return self.life > 0


class ParticleSystem(Widget):
    """سیستم ذرات ساده و بهینه — یک بافت مشترک (Atlas) + به‌روزرسانی ۶۰Hz."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.particles = []
        self._canvas_dirty = False
        # ---- کیفیت تطبیقی (سند فاز ۴ — گوشی ضعیف) ----
        self._low_quality = _forced_low()
        self._low_fps_samples = 0
        self._texture = None          # بافت Atlas — در _load_texture
        self._texture_loaded = False
        Clock.schedule_interval(self._update, 1 / 60.0)

    # ------------------------------------------------------------ بافت Atlas
    def _load_texture(self):
        """بارگذاری یک‌باره بافت ذره از Atlas ساخته‌شده (سند فاز ۴ — وظیفه ۴الف).

        اگر Atlas موجود نبود (مثلاً مخزن ناقص)، ``None`` می‌ماند و رندر با
        Ellipse ساده انجام می‌شود — بازی هیچ‌وقت به‌خاطر Atlas نمی‌شکند.
        """
        self._texture_loaded = True
        if _forced_low() or os.environ.get("GEMWHEEL_SILENT") == "1":
            return
        # هدلس (pytest بدون نمایشگر): بافت GL قابل ساخت نیست — رندر با
        # Ellipse انجام می‌شود؛ در بازی واقعی پنجره همیشه موجود است.
        import sys
        if "kivy.core.window" not in sys.modules:
            return
        try:
            from kivy.atlas import Atlas
            if not os.path.exists(ATLAS_FILE):
                log.debug("Atlas یافت نشد — ذرات با Ellipse رسم می‌شوند")
                return
            atlas = Atlas(ATLAS_FILE)
            entry = atlas.get(ATLAS_PARTICLE_KEY)
            if entry is not None:
                self._texture = entry
                return
        except Exception:  # noqa: BLE001 — Atlas اختیاری است
            pass
        try:
            # fallback: بارگذاری مستقیم PNG نرم
            from kivy.core.image import Image as CoreImage
            if os.path.exists(PARTICLE_SOFT_PNG):
                self._texture = CoreImage(PARTICLE_SOFT_PNG).texture
        except Exception:  # noqa: BLE001
            self._texture = None

    # ------------------------------------------------------------ انتشار
    def emit(self, pos, color, count=None):
        """انتشار ذرات در نقطه شکستن جواهر — با سقف ۵۰ ذره (سند)."""
        if self._low_quality and count is None:
            count = C.PARTICLES_PER_GEM_LOW
        if count is None:
            count = C.PARTICLES_PER_GEM
        # کیفیت تطبیقی: FPS پایدار پایین → تعداد نصف (هشدار ۱۰ سند فاز ۴)
        if not self._low_quality:
            self._check_adaptive_quality()
        if self._low_quality:
            count = min(count, C.PARTICLES_PER_GEM_LOW)
        # سقف مطلق ۵۰ ذره هم‌زمان (سند — وظیفه ۳ب)
        budget = C.MAX_PARTICLES - len(self.particles)
        count = max(0, min(count, budget))
        if count == 0:
            return
        if not self._texture_loaded:
            self._load_texture()
        for _ in range(count):
            self.particles.append(Particle(pos, color))
        self._canvas_dirty = True

    def _check_adaptive_quality(self):
        """نمونه‌برداری FPS — چند نمونه متوالی پایین → کاهش کیفیت خودکار."""
        try:
            from kivy.clock import Clock as _Clock
            fps = _Clock.get_fps()
        except Exception:  # noqa: BLE001
            return
        if 0 < fps < C.PERF_FPS_THRESHOLD:
            self._low_fps_samples += 1
            if self._low_fps_samples >= C.PERF_LOW_FPS_SAMPLES:
                if not self._low_quality:
                    self._low_quality = True
                    log.info("کیفیت تطبیقی: ذرات کاهشی فعال شد (FPS=%.0f)", fps)
        else:
            self._low_fps_samples = 0

    @property
    def low_quality(self):
        """وضعیت کیفیت — برای تست/گزارش KPI."""
        return self._low_quality

    def set_low_quality(self, value):
        """تنظیم دستی کیفیت (تست یا سنجش سخت‌افزار)."""
        self._low_quality = bool(value)

    # ------------------------------------------------------------ حلقه
    def _update(self, dt):
        """به‌روزرسانی فیزیک + بازرسم — فقط وقتی ذره‌ای زنده است (کارایی)."""
        if not self.particles:
            if self._canvas_dirty:
                self.canvas.clear()
                self._canvas_dirty = False
            return
        self.particles = [p for p in self.particles if p.update(dt)]
        self.canvas.clear()
        self._canvas_dirty = True
        with self.canvas:
            if self._texture is not None:
                self._draw_textured()
            else:
                self._draw_ellipse()

    def _draw_textured(self):
        """رندر با بافت مشترک Atlas — حداقل Draw State (وظیفه ۴الف سند)."""
        from kivy.graphics import Color, Rectangle
        Color(1.0, 1.0, 1.0, 1.0)
        for p in self.particles:
            Color(*p.color[:3], min(1.0, max(0.0, p.life)))
            size = p.size * 2.2
            Rectangle(texture=self._texture,
                      pos=(p.pos.x - size / 2.0, p.pos.y - size / 2.0),
                      size=(size, size))

    def _draw_ellipse(self):
        """رندر ساده با Ellipse — دقیقاً طبق شبه‌کد سند فاز ۴ (fallback)."""
        from kivy.graphics import Color, Ellipse
        for p in self.particles:
            Color(*p.color, min(1.0, max(0.0, p.life)))
            Ellipse(pos=(p.pos.x - p.size / 2.0, p.pos.y - p.size / 2.0),
                    size=(p.size, p.size))

    def clear_all(self):
        """پاک‌سازی کامل — هنگام load_level (جلوگیری از ذرات مرحله قبل)."""
        self.particles = []
        self.canvas.clear()
        self._canvas_dirty = False
