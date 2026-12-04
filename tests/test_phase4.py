# -*- coding: utf-8 -*-
"""تست‌های فاز ۴ — صدا، لرزش، ذرات، ثابت‌های حس بازی و تنظیمات موسیقی.

قرارداد ایزوله‌سازی: مثل بقیه تست‌ها، StorageManager تزریقی روی
``set_default_manager`` سوار می‌شود تا هیچ تستی data/ پروژه را آلوده نکند.
"""

import pytest

from src import constants as C


@pytest.fixture
def iso(tmp_path):
    """ذخیره‌سازی ایزوله برای هر تست + بازگردانی پس از پایان."""
    from src.storage import StorageManager, get_default_manager, \
        set_default_manager
    old = get_default_manager()
    set_default_manager(StorageManager(data_dir=str(tmp_path)))
    yield
    set_default_manager(old)


def _fresh_audio():
    """نمونه تازه AudioManager (سینگلتون را برای تست بازنشانی می‌کند)."""
    from src.audio_manager import AudioManager
    AudioManager._reset_instance()
    return AudioManager()


# ================================================================
# وظیفه ۱ — AudioManager
# ================================================================

class TestAudioManager:
    def test_sfx_names_per_spec(self):
        """هشت افکت استاندارد سند فاز ۴ (شامل win/lose جدید)."""
        from src.audio_manager import AudioManager
        assert set(AudioManager.SFX_NAMES) == {
            "shoot", "break_gem", "error", "warning", "click",
            "win", "lose", "reward"}

    def test_singleton(self):
        from src.audio_manager import AudioManager
        assert AudioManager() is AudioManager()

    def test_settings_read_from_storage(self, iso):
        from src.storage import update_setting
        update_setting("sound_enabled", False)
        update_setting("music_enabled", False)
        m = _fresh_audio()
        assert m.sound_enabled is False
        assert m.music_enabled is False

    def test_defaults_true(self, iso):
        m = _fresh_audio()
        assert m.sound_enabled is True
        assert m.music_enabled is True

    def test_set_sound_enabled_persists(self, iso):
        from src.storage import get_settings
        m = _fresh_audio()
        m.set_sound_enabled(False)
        assert get_settings()["sound_enabled"] is False
        assert m.sound_enabled is False

    def test_set_music_enabled_persists(self, iso):
        from src.storage import get_settings
        m = _fresh_audio()
        m.set_music_enabled(False)
        assert get_settings()["music_enabled"] is False
        assert m.music_enabled is False

    def test_play_before_load_safe(self, iso):
        """پخش قبل از load — هرگز خطا نمی‌دهد (قرارداد مقاوم‌سازی)."""
        m = _fresh_audio()
        m.play("shoot")
        m.play("not_exist")

    def test_load_silent_mode(self, iso, monkeypatch):
        """GEMWHEEL_SILENT=1 → هیچ صوتی لود نمی‌شود و play ساکت است."""
        monkeypatch.setenv("GEMWHEEL_SILENT", "1")
        m = _fresh_audio()
        m.load()
        assert m.loaded_count == 0
        m.play("shoot")
        m.play_music()
        m.stop_music()

    def test_legacy_set_enabled_alias(self, iso):
        """نام اسکلت فاز ۰ — مستعار set_sound_enabled."""
        from src.storage import get_settings
        m = _fresh_audio()
        m.set_enabled(False)
        assert get_settings()["sound_enabled"] is False

    def test_play_sfx_alias(self, iso):
        m = _fresh_audio()
        m.play_sfx("click")   # بدون خطا


# ================================================================
# وظیفه ۲ — haptics
# ================================================================

class TestHaptics:
    def test_desktop_noop_safe(self):
        """دسکتاپ: همه الگوها بدون خطا نادیده گرفته می‌شوند (قرارداد سند)."""
        from src import haptics
        haptics.vibrate_short()
        haptics.vibrate_medium()
        haptics.vibrate_error()
        haptics.vibrate_warning()
        haptics.vibrate_reward()

    def test_set_enabled_persists(self, iso):
        from src import haptics
        from src.storage import get_settings
        haptics.set_enabled(False)
        assert get_settings()["vibration_enabled"] is False
        haptics.vibrate_medium()   # خاموش — باز هم بدون خطا
        haptics.set_enabled(True)
        assert get_settings()["vibration_enabled"] is True

    def test_is_available_returns_bool(self):
        from src import haptics
        assert isinstance(haptics.is_available(), bool)

    def test_compat_class(self):
        """لایه سازگاری اسکلت فاز ۰ — متدها بدون خطا."""
        from src import haptics
        m = haptics.HapticsManager(enabled=True)
        m.vibrate_short()
        m.vibrate_medium()
        m.vibrate_error_pattern()
        m.set_enabled(False)


# ================================================================
# وظیفه ۳ب — ParticleSystem
# ================================================================

class TestParticles:
    def _ps(self):
        from src.widgets.particles import ParticleSystem
        return ParticleSystem()

    def test_particle_physics(self):
        """جاذبه + کاهش عمر + حرکت — عین شبه‌کد سند."""
        from src.widgets.particles import Particle
        p = Particle((0, 0), (1, 1, 1))
        x0, y0 = p.pos.x, p.pos.y
        vy0 = p.velocity.y
        alive = p.update(0.016)
        assert alive
        assert p.life < 1.0
        assert p.velocity.y < vy0          # جاذبه ۴۰۰ (سند)
        assert (p.pos.x, p.pos.y) != (x0, y0)

    def test_particle_dies(self):
        from src.widgets.particles import Particle
        p = Particle((0, 0), (1, 1, 1))
        assert not p.update(10.0)

    def test_emit_cap_50(self):
        """سقف مطلق ۵۰ ذره هم‌زمان (هشدار ۳ سند)."""
        ps = self._ps()
        ps.set_low_quality(False)
        for _ in range(10):
            ps.emit((0, 0), (1, 1, 1), count=C.PARTICLES_PER_GEM)
        assert len(ps.particles) == C.MAX_PARTICLES

    def test_emit_default_count(self):
        ps = self._ps()
        ps.set_low_quality(False)
        ps.emit((0, 0), (1, 1, 1))
        assert len(ps.particles) == C.PARTICLES_PER_GEM

    def test_emit_low_quality_halved(self):
        """حالت ضعیف: تعداد ذرات نصف (سند — گوشی ضعیف)."""
        ps = self._ps()
        ps.set_low_quality(True)
        ps.emit((0, 0), (1, 1, 1))
        assert len(ps.particles) == C.PARTICLES_PER_GEM_LOW

    def test_adaptive_quality(self, monkeypatch):
        """FPS پایدار پایین → کاهش کیفیت خودکار (وظیفه ۱۰ سند)."""
        ps = self._ps()
        monkeypatch.setattr("kivy.clock.Clock.get_fps", lambda: 30.0)
        for _ in range(C.PERF_LOW_FPS_SAMPLES + 1):
            ps.emit((0, 0), (1, 1, 1), count=1)
        assert ps.low_quality

    def test_update_empty_safe(self):
        ps = self._ps()
        ps._update(0.016)
        ps.emit((0, 0), (1, 1, 1), count=3)
        ps._update(10.0)     # همه می‌میرند
        assert ps.particles == []

    def test_clear_all(self):
        ps = self._ps()
        ps.emit((0, 0), (1, 1, 1))
        ps.clear_all()
        assert ps.particles == []


# ================================================================
# ثابت‌های فاز ۴ + schema تنظیمات
# ================================================================

class TestPhase4Constants:
    def test_shake_within_spec(self):
        """شدت لرزش در بازه سند (۸ تا ۱۲) — بیشتر = تهوع."""
        assert 8.0 <= C.SHAKE_INTENSITY <= 12.0
        assert C.SHAKE_DURATION == 0.2

    def test_particle_caps(self):
        assert C.MAX_PARTICLES == 50
        assert C.PARTICLES_PER_GEM == 12
        assert C.PARTICLES_PER_GEM_LOW <= C.PARTICLES_PER_GEM

    def test_audio_volumes(self):
        assert C.SFX_VOLUME == 0.8
        assert C.MUSIC_VOLUME == 0.3

    def test_storage_has_music_enabled(self, iso):
        from src.storage import load_data
        assert load_data()["settings"]["music_enabled"] is True

    def test_settings_default_music(self, iso):
        from src.storage import get_settings
        assert get_settings().get("music_enabled") is True
