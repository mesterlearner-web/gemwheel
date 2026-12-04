# -*- coding: utf-8 -*-
"""تست‌های فاز ۵ — تست، انتشار و پس از انتشار (سند فاز ۵ — وظیفه ۱).

پوشش تست‌های لبه‌ای قابل اتوماسیون سند فاز ۵:
    * تغییر ساعت گوشی به جلو/عقب (جایزه ورود روزانه + چالش روزانه)
    * خالی شدن حافظه گوشی (ذخیره‌سازی روی دیسک پر — OSError)
    * باز کردن بازی هنگام نیمه‌کاره بودن نوشتن (فایل tmp یتیم)
    * قطع اینترنت (بازی کاملاً آفلاین — اسکن ایستا importهای شبکه‌ای)
    * دکمه Back اندروید (کلید ۲۷) و تماس تلفنی (on_pause/on_resume)
    * آمادگی انتشار: نسخه ۱.۰.۰، AAB، امضا، متادیتا و مستندات استور

قرارداد ایزوله‌سازی مثل بقیه تست‌ها: StorageManager تزریقی روی
``set_default_manager`` سوار می‌شود تا data/ پروژه آلوده نشود.
اجرای کل مجموعه به نمایشگر GL نیاز دارد: ``xvfb-run -a python -m pytest``.
"""

import os
import re
import types
from datetime import date, timedelta
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def iso(tmp_path):
    """ذخیره‌سازی ایزوله برای هر تست + بازگردانی پس از پایان."""
    from src.storage import StorageManager, get_default_manager, \
        set_default_manager
    old = get_default_manager()
    set_default_manager(StorageManager(data_dir=str(tmp_path)))
    yield
    set_default_manager(old)


@pytest.fixture
def stub_audio():
    """بدل AudioManager برای تست چرخه عمر اپ (بدون ffpyplayer/GL)."""
    class _StubAudio:
        def __init__(self):
            self.calls = []

        def pause_music(self):
            self.calls.append("pause")

        def play_music(self):
            self.calls.append("play")

        def stop_music(self):
            self.calls.append("stop")
    return _StubAudio()


# ================================================================
# لبه ۱ — تغییر ساعت گوشی (سند فاز ۵ — وظیفه ۱ج)
# ================================================================
class TestClockChange:
    def test_no_double_reward_same_day(self, iso):
        """تغییر ساعت «داخل همان روز» → جایزه دوم داده نمی‌شود."""
        from src.core.progression import check_daily_login
        from src.storage import get_default_manager as gdm
        today = date(2026, 9, 29)
        first = check_daily_login(gdm(), today=today)
        assert first is not None and first["streak"] == 1
        # ساعت جلو/عقب ولی همان روز (مثلاً ۱۰ صبح → ۱۸)
        assert check_daily_login(gdm(), today=today) is None

    def test_streak_increases_next_day(self, iso):
        from src.core.progression import check_daily_login
        from src.storage import get_default_manager as gdm
        d1 = date(2026, 9, 29)
        check_daily_login(gdm(), today=d1)
        reward = check_daily_login(gdm(), today=d1 + timedelta(days=1))
        assert reward is not None and reward["streak"] == 2

    def test_streak_resets_after_gap(self, iso):
        """یک روز جا افتادن → استریک به روز ۱ ریست می‌شود (سند فاز ۲)."""
        from src.core.progression import check_daily_login
        from src.storage import get_default_manager as gdm
        d1 = date(2026, 9, 29)
        check_daily_login(gdm(), today=d1)
        reward = check_daily_login(gdm(), today=d1 + timedelta(days=2))
        assert reward["streak"] == 1

    def test_clock_back_no_crash(self, iso):
        """ساعت به عقب (قبل از آخرین ورود) → کرش ندارد؛ رفتار مشخص: روز ۱."""
        from src.core.progression import check_daily_login
        from src.storage import get_default_manager as gdm
        d1 = date(2026, 9, 29)
        check_daily_login(gdm(), today=d1)
        reward = check_daily_login(gdm(), today=d1 - timedelta(days=3))
        assert reward is not None   # رفتار آفلاینِ پذیرفته‌شده — مستند در QA
        assert reward["streak"] == 1

    def test_challenge_rotates_on_day_change(self, iso):
        """روز جدید → چالش تازه با پیشرفت صفر (تغییر نیمه‌شب/ساعت)."""
        from src.core.progression import check_daily_challenge, \
            get_today_challenge, update_daily_challenge_progress
        from src.storage import get_default_manager as gdm
        d1 = date(2026, 9, 29)
        challenge = get_today_challenge(d1)
        status = update_daily_challenge_progress(
            gdm(), challenge["type"], 1, today=d1)
        assert status["applied"] is True
        assert status["progress"] == 1
        status2 = check_daily_challenge(gdm(), today=d1 + timedelta(days=1))
        assert status2["id"] != status["id"] or status2["progress"] == 0
        assert status2["completed"] is False


# ================================================================
# لبه ۲ — خالی شدن حافظه گوشی (دیسیک پر)
# ================================================================
class TestFullDisk:
    def test_save_oserror_returns_false(self, iso, tmp_path, monkeypatch):
        """ENOSPC → save=False (بدون کرش) — قرارداد مقاوم‌سازی storage."""
        import errno

        from src.storage import StorageManager
        mgr = StorageManager(data_dir=str(tmp_path))
        data = mgr.load()

        def _enospc(*_a, **_kw):
            raise OSError(errno.ENOSPC, "No space left on device")

        monkeypatch.setattr(os, "replace", _enospc)
        assert mgr.save(data) is False
        monkeypatch.undo()

    def test_save_recovers_after_space_freed(self, iso, tmp_path,
                                             monkeypatch):
        """بعد از آزاد شدن فضا، همان داده دوباره ذخیره می‌شود."""
        import errno

        from src.storage import StorageManager
        mgr = StorageManager(data_dir=str(tmp_path))
        data = mgr.load()
        data["player"]["coins"] = 777

        def _enospc(*_a, **_kw):
            raise OSError(errno.ENOSPC, "No space left on device")

        monkeypatch.setattr(os, "replace", _enospc)
        assert mgr.save(data) is False
        monkeypatch.undo()
        assert mgr.save(data) is True
        assert StorageManager(data_dir=str(tmp_path)).get_coins() == 777

    def test_data_dir_is_file_no_crash(self, iso, tmp_path):
        """مسیر داده فایل باشد (حالت غیرعادی) → save=False بدون استثنا."""
        from src.storage import StorageManager
        blocker = tmp_path / "blocker"
        blocker.write_text("x", encoding="utf-8")
        mgr = StorageManager(data_dir=str(blocker))
        assert mgr.save(mgr.load()) is False


# ================================================================
# لبه ۳ — قطع اپ هنگام ذخیره (فایل tmp یتیم) + خرابی فایل
# ================================================================
class TestInterruptedSave:
    def test_stale_tmp_and_corrupt_file_repair(self, iso, tmp_path):
        """tmp یتیم + فایل خراب → بارگذاری ترمیم و ذخیره بعدی سالم است."""
        from src.storage import SAVE_TMP_SUFFIX, StorageManager
        mgr = StorageManager(data_dir=str(tmp_path))
        mgr.save(mgr.load())
        (tmp_path / ("save.json" + SAVE_TMP_SUFFIX)).write_text(
            "{\"partial\":", encoding="utf-8")
        (tmp_path / "save.json").write_text("not-json{{{" ,
                                            encoding="utf-8")
        fresh = StorageManager(data_dir=str(tmp_path))
        data = fresh.load()                      # ترمیم با ساختار پیش‌فرض
        assert "player" in data
        assert fresh.save(data) is True          # بازنویسی سالم
        assert StorageManager(data_dir=str(tmp_path)).load()["player"]


# ================================================================
# لبه ۴ — قطع اینترنت (بازی آفلاین — اسکن ایستا)
# ================================================================
class TestOffline:
    NETWORK_MODULES = ("requests", "urllib", "urllib3", "socket",
                       "http.client", "ftplib", "smtplib", "xmlrpc",
                       "telnetlib", "firebase", "google.analytics")

    def test_no_network_imports_in_src(self):
        """هیچ ماژول شبکه‌ای در src/ ایمپورت نمی‌شود (قطع نت بی‌اثر است)."""
        pattern = re.compile(
            r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", re.MULTILINE)
        offenders = []
        for path in sorted((REPO_ROOT / "src").rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            for match in pattern.finditer(text):
                root = match.group(1).split(".")[0]
                full = match.group(1)
                if root in self.NETWORK_MODULES or full in \
                        self.NETWORK_MODULES:
                    offenders.append(f"{path.name}: {full}")
        assert offenders == [], f"ایمپورت شبکه‌ای یافت شد: {offenders}"


# ================================================================
# لبه ۵ — دکمه Back اندروید و تماس تلفنی (چرخه عمر)
# ================================================================
class TestLifecycle:
    def test_back_from_gameplay_goes_menu(self):
        """کلید ۲۷ در گیم‌پلی → بازگشت به منو (سند فاز ۵ سناریو ۱۸)."""
        from main import GemWheelApp
        nav = types.SimpleNamespace(go_to_menu=lambda: setattr(nav, "hit",
                                                               True))
        nav.hit = False
        fake = types.SimpleNamespace(
            sm=types.SimpleNamespace(current="gameplay"),
            main_menu=None, nav=nav)
        assert GemWheelApp._on_keyboard(fake, None, 27) is True
        assert nav.hit is True

    def test_back_on_menu_confirms_exit(self):
        """کلید ۲۷ در منو → تأیید خروج (نه خروج فوری)."""
        from main import GemWheelApp
        menu = types.SimpleNamespace(exited=False,
                                     _confirm_exit=lambda: setattr(
                                         menu, "exited", True))
        fake = types.SimpleNamespace(
            sm=types.SimpleNamespace(current="main_menu"),
            main_menu=menu, nav=None)
        assert GemWheelApp._on_keyboard(fake, None, 27) is True
        assert menu.exited is True

    def test_other_key_ignored(self):
        from main import GemWheelApp
        fake = types.SimpleNamespace(
            sm=types.SimpleNamespace(current="gameplay"),
            main_menu=None, nav=None)
        assert GemWheelApp._on_keyboard(fake, None, 13) is False

    def test_on_pause_stops_music(self, stub_audio):
        """تماس تلفنی → موسیقی توقف + پاسخ True (Pause مجاز).

        در Kivy مقدار False یعنی اپ هنگام رفتن به پس‌زمینه «بسته» می‌شود؛
        نسخه قبلی این تست همان باگ را درست فرض کرده بود.
        """
        from main import GemWheelApp
        fake = types.SimpleNamespace(_audio=stub_audio)
        assert GemWheelApp.on_pause(fake) is True
        assert stub_audio.calls == ["pause"]

    def test_on_resume_restarts_music(self, stub_audio):
        from main import GemWheelApp
        fake = types.SimpleNamespace(_audio=stub_audio)
        GemWheelApp.on_resume(fake)
        assert stub_audio.calls == ["play"]

    def test_on_stop_stops_music(self, stub_audio):
        from main import GemWheelApp
        fake = types.SimpleNamespace(_audio=stub_audio)
        GemWheelApp.on_stop(fake)
        assert stub_audio.calls == ["stop"]


# ================================================================
# آمادگی انتشار — نسخه، AAB، امضا، متادیتا (سند فاز ۵ — وظایف ۲/۳/۸)
# ================================================================
class TestReleaseReadiness:
    def test_version_is_1_0_0(self):
        from src.constants import APP_VERSION
        assert APP_VERSION == "1.0.0"

    def test_buildozer_spec_release_ready(self):
        spec = (REPO_ROOT / "buildozer.spec").read_text(encoding="utf-8")
        assert "version = 1.0.0" in spec
        assert "android.release_artifact = aab" in spec
        assert "VIBRATE" in spec                       # لرزش — سند
        assert "arabic" in spec and "reshaper" in spec  # فارسی داخل APK
        assert "P4A_RELEASE_KEYSTORE" in spec          # بخش امضا (متغیرهای محیطی) مستند است

    def test_store_screenshots_exist(self):
        """اسکرین‌شات‌های واقعی استور (سند: حداقل ۴ عدد ۱۰۸۰×۱۹۲۰)."""
        shots_dir = REPO_ROOT / "docs" / "play_store" / "screenshots"
        shots = sorted(shots_dir.glob("*.png"))
        assert len(shots) >= 4, f"اسکرین‌شات کافی نیست: {shots}"
        from PIL import Image
        for shot in shots:
            with Image.open(shot) as img:
                assert img.size == (1080, 1920), \
                    f"{shot.name} ابعاد {img.size} ≠ ۱۰۸۰×۱۹۲۰"

    def test_feature_graphic_exists(self):
        from PIL import Image
        fg = REPO_ROOT / "docs" / "play_store" / "feature_graphic.png"
        assert fg.exists()
        with Image.open(fg) as img:
            assert img.size == (1024, 500)

    def test_store_listing_has_spec_metadata(self):
        listing = (REPO_ROOT / "docs" / "play_store" /
                   "listing.md").read_text(encoding="utf-8")
        assert "چرخ جواهرات - دقت و تمرکز" in listing   # عنوان ۳۰ کاراکتری
        assert "privacy_policy" in listing
        assert "Arcade" in listing

    def test_release_documents_exist(self):
        docs = REPO_ROOT / "docs"
        for name in ("qa_report.md", "signing.md", "release_strategy.md",
                     "post_launch.md", "emergency_playbook.md",
                     "roadmap.md", "release_notes.md",
                     "play_console_forms.md", "privacy_policy.html"):
            assert (docs / name).exists(), f"{name} وجود ندارد"

    def test_keystore_script_exists(self):
        script = REPO_ROOT / "scripts" / "create_keystore.sh"
        assert script.exists()
        content = script.read_text(encoding="utf-8")
        assert "keytool" in content and "gemwheel" in content
        assert "10000" in content                       # اعتبار دائمی
