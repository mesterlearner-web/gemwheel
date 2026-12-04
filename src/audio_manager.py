# -*- coding: utf-8 -*-
"""مدیریت متمرکز صدا و موسیقی — پیاده‌سازی کامل فاز ۴ (سند — وظیفه ۱).

چالش اصلی سند: پخش/بارگذاری صدا نباید حلقه اصلی (Main Loop) را متوقف کند
و باعث افت FPS شود. راهکار سند:
    ۱. «پیش‌بارگذاری» همه افکت‌ها و موسیقی یک‌بار در شروع (``load``)
    ۲. پخش «غیرمسدودکننده» از حافظه (SoundLoader خودش غیرمسدودکننده است؛
       بارگذاریِ مجدد در لحظه پخش مسدودکننده است — هرگز انجام نمی‌شود)
    ۳. فرمت OGG (۹۶ kbps مونو) — هر افکت ≤ ۵۰ کیلوبایت
    ۴. موسیقی پس‌زمینه ۳۰ ثانیه‌ای لوپ‌شده با حجم کم (``loop=True``)

سازگاری نام‌ها با اسکلت فاز ۰: ``AudioManager`` + ``set_enabled`` حفظ شد؛
API سند فاز ۴ (``play``/``play_music``/``set_sound_enabled``/...) اضافه شد و
نمونه «سینگلتون» ماژولی ``audio`` طبق سند در پایان فایل ساخته می‌شود.

مقاوم‌سازی (قرارداد فاز ۰):
    * نبود فایل صوتی / بک‌اند صوتی (سرور هدلس) هرگز خطا نمی‌دهد — صدا فقط
      ساکت می‌شود و بقیه بازی بدون افت کارایی ادامه می‌یابد.
    * ``GEMWHEEL_SILENT=1`` صدا را برای تست هدلس کامل غیرفعال می‌کند.
"""

import logging
import os

from src import constants as C
from src.config import MUSIC_DIR, SFX_DIR
from src.utils.logger import get_logger

log = get_logger("audio")

# پیش‌بارگذاری فقط وقتی انجام می‌شود که بک‌اند صوتی واقعی موجود باشد؛
# در محیط هدلس (تست/CI) با این متغیر کاملاً خاموش می‌شود.
SILENT_ENV = "GEMWHEEL_SILENT"


def _silent_mode():
    """آیا صدا باید کاملاً خاموش بماند؟ (تست هدلس/CI)"""
    return os.environ.get(SILENT_ENV) == "1"


class AudioManager:
    """سینگلتون مدیریت صدا — پیش‌بارگذاری + پخش غیرمسدودکننده (سند فاز ۴)."""

    _instance = None

    # نام افکت‌های استاندارد بازی (فایل: assets/sounds/sfx/<name>.ogg)
    SFX_NAMES = ("shoot", "break_gem", "error", "warning", "click",
                 "win", "lose", "reward")

    # نسخه کلاسیک اسکلت فاز ۰ — برای سازگاری حفظ شد
    _sounds = {}
    _music = None
    _sound_enabled = True
    _music_enabled = True

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    # ------------------------------------------------------------ راه‌اندازی
    def _initialize(self):
        """تنظیمات کاربر + ظرف صداها؛ بارگذاری واقعی در ``load()`` انجام
        می‌شود تا import این ماژول در تست‌های خالص سنگین نباشد."""
        self._sounds = {}
        self._music = None
        self._loaded = False
        self._sound_enabled = True
        self._music_enabled = True
        self._read_settings()

    def _read_settings(self):
        """خواندن وضعیت صدا/موسیقی از storage — خطای خواندن هرگز مرگبار نیست."""
        try:
            from src import storage
            settings = storage.get_settings()
            self._sound_enabled = bool(settings.get("sound_enabled", True))
            self._music_enabled = bool(settings.get("music_enabled", True))
        except Exception:  # noqa: BLE001 — storage هرگز صدا را نمی‌شکند
            log.warning("خواندن تنظیمات صدا ناموفق بود — مقادیر پیش‌فرض")

    # ------------------------------------------------------------ پیش‌بارگذاری
    def load(self):
        """پیش‌بارگذاری تمام صداها در حافظه — یک‌بار در شروع بازی (سند فاز ۴).

        همه فایل‌ها OGG هستند؛ اگر فایلی نبود یا بک‌اند صوتی نبود، همان
        افکت «ساکت» می‌شود و بقیه بازی ادامه می‌یابد (هشدار ۱ سند: صدا هرگز
        نباید FPS را پایین بیاورد).
        """
        if self._loaded or _silent_mode():
            self._loaded = True
            if _silent_mode():
                log.info("GEMWHEEL_SILENT=1 — بارگذاری صدا رد شد (تست هدلس)")
            return
        try:
            from kivy.core.audio import SoundLoader
        except Exception:  # noqa: BLE001 — محیط بدون Kivy (تست خالص)
            self._loaded = True
            return

        for name in self.SFX_NAMES:
            path = os.path.join(SFX_DIR, f"{name}.ogg")
            try:
                sound = SoundLoader.load(path) if os.path.exists(path) else None
                if sound:
                    sound.volume = C.SFX_VOLUME
                    self._sounds[name] = sound
                else:
                    log.debug("افکت صوتی %s بارگذاری نشد — ساکت", name)
            except Exception as exc:  # noqa: BLE001 — جدا کردن خطای هر فایل
                log.warning("خطا در بارگذاری %s: %s", name, exc)

        music_path = os.path.join(MUSIC_DIR, "background.ogg")
        try:
            if os.path.exists(music_path):
                self._music = SoundLoader.load(music_path)
                if self._music:
                    self._music.loop = True
                    self._music.volume = C.MUSIC_VOLUME
        except Exception as exc:  # noqa: BLE001
            log.warning("خطا در بارگذاری موسیقی: %s", exc)

        self._loaded = True
        log.info("پیش‌بارگذاری صدا: %s افکت + موسیقی=%s",
                 len(self._sounds), self._music is not None)

    # ------------------------------------------------------------ پخش
    def play(self, sound_name):
        """پخش یک افکت — غیرمسدودکننده، از حافظه (سند فاز ۴)."""
        if not self._sound_enabled:
            return
        sound = self._sounds.get(sound_name)
        if sound is None:
            return
        try:
            # بازنشانی موقعیت برای پخش فوری (سند) — صدای کوتاه قطع و از نو
            if sound.state == "play":
                sound.stop()
            sound.play()
        except Exception as exc:  # noqa: BLE001 — پخش هرگز بازی را نمی‌شکند
            log.debug("پخش %s ناموفق: %s", sound_name, exc)

    # نام اسکلت فاز ۰ — مستعار برای سازگاری
    def play_sfx(self, name):
        """پخش افکت کوتاه — نام اسکلت فاز ۰ (مستعار play)."""
        self.play(name)

    def play_music(self):
        """شروع موسیقی پس‌زمینه لوپ‌شده (اگر فعال باشد)."""
        if not self._music_enabled or self._music is None:
            return
        try:
            if self._music.state != "play":
                self._music.play()
        except Exception as exc:  # noqa: BLE001
            log.debug("پخش موسیقی ناموفق: %s", exc)

    def stop_music(self):
        """توقف کامل موسیقی پس‌زمینه."""
        if self._music is None:
            return
        try:
            self._music.stop()
        except Exception as exc:  # noqa: BLE001
            log.debug("توقف موسیقی ناموفق: %s", exc)

    def pause_music(self):
        """مکث موسیقی (مثلاً وقتی اپ به پس‌زمینه می‌رود)."""
        self.stop_music()

    # ------------------------------------------------------------ تنظیمات
    def set_enabled(self, enabled):
        """روشن/خاموش کردن افکت‌ها — نام اسکلت فاز ۰ (سازگاری)."""
        self.set_sound_enabled(enabled)

    def set_sound_enabled(self, enabled):
        """ذخیره فوری وضعیت افکت‌ها در storage (سند فاز ۴ — وظیفه ۸)."""
        self._sound_enabled = bool(enabled)
        try:
            from src import storage
            storage.update_setting("sound_enabled", self._sound_enabled)
        except Exception:  # noqa: BLE001
            log.warning("ذخیره تنظیم صدا ناموفق بود")

    def set_music_enabled(self, enabled):
        """ذخیره فوری وضعیت موسیقی + شروع/توقف آنی (سند فاز ۴ — وظیفه ۸)."""
        self._music_enabled = bool(enabled)
        try:
            from src import storage
            storage.update_setting("music_enabled", self._music_enabled)
        except Exception:  # noqa: BLE001
            log.warning("ذخیره تنظیم موسیقی ناموفق بود")
        if self._music_enabled:
            self.play_music()
        else:
            self.stop_music()

    # ------------------------------------------------------------ وضعیت تست
    @property
    def sound_enabled(self):
        """وضعیت فعلی افکت‌ها — برای تست/تنظیمات."""
        return self._sound_enabled

    @property
    def music_enabled(self):
        """وضعیت فعلی موسیقی — برای تست/تنظیمات."""
        return self._music_enabled

    @property
    def loaded_count(self):
        """تعداد افکت‌های پیش‌بارگذاری‌شده — برای گزارش تست."""
        return len(self._sounds)


@classmethod
def _reset_instance(cls):  # pragma: no cover — فقط تست
    """بازنشانی سینگلتون بین تست‌ها (هرگز در بازی استفاده نمی‌شود)."""
    cls._instance = None


AudioManager._reset_instance = _reset_instance

# نمونه سینگلتون ماژولی — قرارداد سند فاز ۴: ``from src.audio_manager import audio``
audio = AudioManager()
