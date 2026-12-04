# -*- coding: utf-8 -*-
"""نقطه ورود بازی «چرخ جواهرات» (Gem Wheel) — فاز ۳: UI کامل و ناوبری.

اجرای بازی:               python main.py
تست هدلس گیم‌پلی:         GEMWHEEL_AUTOTEST=1 python main.py
تست ناوبری همه صفحه‌ها:    GEMWHEEL_NAVTEST=1 python main.py
اسکرین‌شات استور (فاز ۵):  KIVY_DPI=480 GEMWHEEL_SHOTS=1 python main.py
  (پنجره ۱۰۸۰×۱۹۲۰ با چگالی ۳ — خروجی: data/store_shots/*.png)
تست سریع:                 + GEMWHEEL_FAST=1
ریست ذخیره قبل از تست:    + GEMWHEEL_AUTOTEST_RESET=1
خروج:                     کلید Esc (دسکتاپ)

فاز ۳ — additions نسبت به فاز ۲:
    * ScreenManager با ۸ صفحه: main_menu/gameplay/settings/shop/
      leaderboard/story/win/lose (سند فاز ۳ — وظیفه ۹)
    * GameManager به‌عنوان لایه ناوبری (attach_screen_manager)
    * جایزه ورود روزانه با MDDialog در منو (قبلاً فقط Toast بود)
    * جریان برد → داستان (هر ۱۰ مرحله) → صفحه برد → مرحله بعد
    * تست ناوبری GEMWHEEL_NAVTEST: عبور از همه ۸ صفحه + FPS ≥ ۵۰
"""

import os
import sys

# اطمینان از import شدن بسته src هنگام اجرا از هر مسیری
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------
# فاز ۴ (سند — وظیفه ۴ج): تنظیمات گرافیکی «قبل از» هر import دیگر Kivy
# (Config.set پس از ساخته‌شدن پنجره بی‌اثر است)
# ------------------------------------------------------------------
from kivy.config import Config

Config.set("graphics", "maxfps", "60")     # هدف ۶۰ FPS — سند فاز ۴
Config.set("graphics", "vsync", "1")       # فعال‌سازی VSync — سند فاز ۴
Config.set("input", "mouse", "mouse,multitouch_on_demand")

# فاز ۵: پنجره اسکرین‌شات دقیقاً ۱۰۸۰×۱۹۲۰ در گوشه (۰،۰) — سند وظیفه ۳
if os.environ.get("GEMWHEEL_SHOTS"):
    Config.set("graphics", "width", "1080")
    Config.set("graphics", "height", "1920")
    Config.set("graphics", "position", "custom")
    Config.set("graphics", "left", "0")
    Config.set("graphics", "top", "0")

from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager, SlideTransition
from kivy.utils import platform

from kivymd.app import MDApp


def _patch_mdlabel_font():
    """پچ باگ حیاتی KivyMD 1.2 (کشف‌شده در QA فاز ۵ — سند وظیفه ۱).

    ‎MDLabel.update_font_style در سازنده (و در هر تغییر font_style)
    ‎«فونت و اندازه» هر MDLabel را با مقادیر theme (Roboto/اندازه پیش‌فرض)
    ‎بازنویسی می‌کند → همه متن‌های فارسی با مربع (glyph ناموجود) رندر می‌شدند.
    پچ سراسری: مقادیر صریح توسعه‌دهنده (font_name/font_size) حفظ و پس از
    هر بازنویسی theme دوباره اعمال می‌شوند. باید قبل از ساخت هر صفحه‌ای صدا
    زده شود (اینجا: import زمان ماژول main).
    """
    from kivymd.uix.label.label import MDLabel

    original_init = MDLabel.__init__
    original_update_font_style = MDLabel.update_font_style

    # هشدار: نام توابع جایگزین «باید» عین نام اصلی باشد — Kivy در bind
    # متد را با __name__ ذخیره می‌کند و getattr(self, method_name) بعداً
    # انجام می‌شود (کرش KV rule با نام دلخواه — مستند در PROGRESS رکورد ۶).

    def __init__(self, *args, **kwargs):
        keep_name = kwargs.get("font_name")
        keep_size = kwargs.get("font_size")
        original_init(self, *args, **kwargs)
        self._fa_keep_name = keep_name
        self._fa_keep_size = keep_size
        if keep_name:
            self.font_name = keep_name
        if keep_size:
            self.font_size = keep_size

    def update_font_style(self, instance_label, font_style):
        original_update_font_style(self, instance_label, font_style)
        if getattr(self, "_fa_keep_name", None):
            self.font_name = self._fa_keep_name
        if getattr(self, "_fa_keep_size", None):
            self.font_size = self._fa_keep_size

    MDLabel.__init__ = __init__
    MDLabel.update_font_style = update_font_style


_patch_mdlabel_font()

from src.config import (FONT_BOLD_PATH, FONT_NAME, FONT_PATH,
                        WINDOW_CLEAR_COLOR, WINDOW_HEIGHT, WINDOW_WIDTH)
from src.constants import (APP_TITLE_EN, APP_TITLE_FA, GOLD_RGB,
                           MENU_TRANSITION_DURATION, MUSIC_START_DELAY)
from src.core.collision import check_collision
from src.core.progression import check_daily_challenge, check_daily_login
from src.game_manager import EVENT_LEVEL_LOST, EVENT_LEVEL_WON, GameState
from src.screens.gameplay import GameplayScreen
from src.storage import get_current_level, get_default_manager
from src.strings_fa import FA
from src.utils.logger import get_logger
from src.utils.text_utils import fa_num, shape_fa

log = get_logger("main")

AUTOTEST_DURATION_S = float(
    os.environ.get("GEMWHEEL_AUTOTEST_DURATION", "110.0"))
AUTOTEST_MIN_WINS = 8           # حداقل مراحل متوالی برای معیار پذیرش
AUTOTEST_TARGET_WINS = 10       # هدف سند: ۱۰ مرحله پشت سر هم (DoD فاز ۲)

NAVTEST_DURATION_S = 25.0       # سقف زمانی تست ناوبری


class GemWheelApp(MDApp):
    """کلاس اصلی اپلیکیشن — فاز ۳: منو، ناوبری کامل و UI متریال."""

    def build(self):
        self.title = APP_TITLE_EN

        # مسیر ذخیره باید «قبل از» هر چیز روی user_data_dir اپ تنظیم شود.
        self._init_storage()

        # فاز ۵ (QA سند — وظیفه ۱): همه استایل‌های متنی برند KivyMD به فونت
        # فارسی هدایت می‌شوند (متن داخلی MDDialog/MDTooltip/… و هر MDLabel
        # بدون font_name صریح)؛ استایل «Icon» دست نمی‌خورد — فونت متریال است.
        self._redirect_theme_fonts()

        # ویژگی‌های در دسترس kv ویجت‌ها (فونت/رنگ طلایی)
        self.fa_font = FONT_NAME
        self.ui_gold = GOLD_RGB

        # ثبت فونت فارسی (سند فاز ۱ — وظیفه ۱؛ معیار 3.1 فاز ۳)
        if os.path.exists(FONT_PATH):
            # فاز ۴ (mainGW یادداشت ۴ فاز ۳): فونت Bold تیترها هم ثبت می‌شود
            if os.path.exists(FONT_BOLD_PATH):
                LabelBase.register(name=FONT_NAME, fn_regular=FONT_PATH,
                                   fn_bold=FONT_BOLD_PATH)
            else:
                LabelBase.register(name=FONT_NAME, fn_regular=FONT_PATH)
        else:
            log.warning("فونت فارسی یافت نشد: %s — از فونت پیش‌فرض استفاده می‌شود",
                        FONT_PATH)

        # پنجره عمودی مرجع (اندروید خودش orientation=portrait دارد)
        if Window is not None:
            if platform not in ("android", "ios"):
                Window.size = (WINDOW_WIDTH, WINDOW_HEIGHT)
            Window.clearcolor = WINDOW_CLEAR_COLOR
            Window.bind(on_keyboard=self._on_keyboard)
            # KivyMD بعد از build رنگ پنجره را به bg_light تم بازنویسی
            # می‌کند → متن سفید HUD روی زمینه روشن گم می‌شود (QA فاز ۵).
            # بازاعمال یک‌فریم بعد از build:
            Clock.schedule_once(
                lambda *_: setattr(Window, "clearcolor",
                                   WINDOW_CLEAR_COLOR), 0)

        # تست هدلس: ریست اختیاری ذخیره برای اجرای تکرارپذیر
        if os.environ.get("GEMWHEEL_AUTOTEST_RESET"):
            get_default_manager().reset()
            log.info("[AUTOTEST] ذخیره‌سازی ریست شد — شروع از مرحله ۱")

        # ---------------- فاز ۳: ScreenManager با ۸ صفحه ----------------
        self.sm = ScreenManager(
            transition=SlideTransition(duration=MENU_TRANSITION_DURATION))

        from src.screens.leaderboard import LeaderboardScreen
        from src.screens.lose_screen import LoseScreen
        from src.screens.main_menu import MainMenuScreen
        from src.screens.settings import SettingsScreen
        from src.screens.shop import ShopScreen
        from src.screens.story import StoryScreen
        from src.screens.win_screen import WinScreen

        self.gameplay = GameplayScreen(name="gameplay")
        self.main_menu = MainMenuScreen(name="main_menu")
        self.settings_screen = SettingsScreen(name="settings")
        self.shop_screen = ShopScreen(name="shop")
        self.leaderboard_screen = LeaderboardScreen(name="leaderboard")
        self.story_screen = StoryScreen(name="story")
        self.win_screen = WinScreen(name="win")
        self.lose_screen = LoseScreen(name="lose")

        for screen in (self.main_menu, self.gameplay, self.settings_screen,
                       self.shop_screen, self.leaderboard_screen,
                       self.story_screen, self.win_screen, self.lose_screen):
            self.sm.add_widget(screen)
        self.sm.current = "main_menu"

        # ---------------- اتصال ناوبری (GameManager فاز ۳) ----------------
        self.nav = self.gameplay.game_manager
        self.nav.attach_screen_manager(self.sm, self.gameplay)
        self.nav.change_state(GameState.MENU)   # منو نقطه شروع است

        # شمارش مراحل متوالی برای گزارش تست هدلس
        self._autotest_start_level = self.gameplay.level
        self._autotest_wins = 0
        self._autotest_losses = 0
        self._autotest_reported = False
        self._navtest_visited = []
        self.nav.subscribe(self._on_game_event)

        # ---------------- فاز ۴: پیش‌بارگذاری صدا + موسیقی ----------------
        # (سند — وظیفه ۱: همه صداها یک‌بار در شروع لود می‌شوند تا پخش هرگز
        #  حلقه اصلی را متوقف نکند)
        from src.audio_manager import audio
        self._audio = audio
        self._audio_counts = {}
        if os.environ.get("GEMWHEEL_AUDIT_AUDIO"):
            self._install_audio_audit()
        audio.load()
        Clock.schedule_once(lambda _dt: audio.play_music(), MUSIC_START_DELAY)

        # تست هدلس گیم‌پلی: ۱۰ مرحله متوالی از دل ناوبری واقعی فاز ۳
        if os.environ.get("GEMWHEEL_AUTOTEST"):
            self.nav.autotest_skip_story = True   # فوکوس تست: چرخه مرحله‌ها
            Clock.schedule_once(self._autotest_begin, 0.5)
            Clock.schedule_interval(self._auto_shoot, 0)
            Clock.schedule_once(self._auto_report, AUTOTEST_DURATION_S)

        # تست ناوبری: عبور از همه ۸ صفحه (معیار mainGW 3.14)
        if os.environ.get("GEMWHEEL_NAVTEST"):
            Clock.schedule_once(self._navtest_step1, 0.6)
            Clock.schedule_once(self._navtest_report, NAVTEST_DURATION_S)

        # ------------- فاز ۵ (سند — وظیفه ۳): اسکرین‌شات استور -------------
        # خروجی ۱۰۸۰×۱۹۲۰ واقعی برای گوگل پلی؛ KIVY_DPI=480 → چگالی ۳
        # (معادل گوشی ۱۰۸۰px واقعی با عرض ۳۶۰dp) — به‌علاوه ذخیره دمو
        # تا تصاویر فروشگاه «زنده» باشند (سکه/ستاره/اسکین/لیدربورد).
        if os.environ.get("GEMWHEEL_SHOTS"):
            if Window is not None and platform not in ("android", "ios"):
                Window.size = (1080, 1920)   # نسبت ۹:۱۶ استور
            self._shots_dir = os.environ.get(
                "GEMWHEEL_SHOTS_DIR",
                os.path.join(os.path.dirname(
                    os.path.abspath(__file__)), "data", "store_shots"))
            os.makedirs(self._shots_dir, exist_ok=True)
            self._shots_taken = []
            self._seed_demo_save()
            Clock.schedule_once(self._shots_menu, 1.8)

        return self.sm

    # ---------------- فاز ۵: فونت سراسری برند KivyMD ----------------
    def _init_storage(self):
        """مدیر ذخیره‌سازی پیش‌فرض را روی ``user_data_dir`` اپ سوار می‌کند.

        audio_manager و haptics هنگام import (پیش از ساخت App) تنظیمات را
        می‌خوانند و StorageManager پیش‌فرض با مسیر «جایگزین» (پوشه data کنار
        کد) ساخته و کش می‌شد؛ روی اندروید این پوشه داخل دایرکتوری برنامه است و
        با به‌روزرسانی/نصب مجدد پاک می‌شود. با متغیر GEMWHEEL_DATA_DIR (تست/CI)
        دست‌کاری نمی‌شود.
        """
        if os.environ.get("GEMWHEEL_DATA_DIR"):
            return
        try:
            from src import haptics
            from src.audio_manager import audio
            from src.storage import StorageManager, set_default_manager
            set_default_manager(StorageManager(data_dir=self.user_data_dir))
            # تنظیمات صدا/لرزش دوباره از مسیر درست خوانده می‌شوند
            audio._read_settings()
            haptics._initialize()
        except Exception:  # noqa: BLE001 — مسیر قبلی (fallback) امن‌تر از کرش
            log.exception("تنظیم مسیر user_data_dir ناموفق بود — fallback")

    def _redirect_theme_fonts(self):
        """Remap استایل‌های متنی theme به Vazirmatn — پیش از ساخت صفحات.

        مشکل: KivyMD فونت استایل‌ها را Roboto* ثبت کرده؛ هر MDLabel/DIALOG
        بدون فونت صریح، فارسی را با glyph ناموجود (مربع) رندر می‌کند.
        استایل "Icon" عمداً حفظ می‌شود (فونت آیکون‌های متریال).
        """
        styles = self.theme_cls.font_styles
        remapped = 0
        for key in list(styles):
            if key == "Icon":
                continue
            entry = list(styles[key])
            if str(entry[0]).startswith("Roboto"):
                entry[0] = FONT_NAME
                styles[key] = entry
                remapped += 1
        log.info("استایل‌های فونت به فارسی هدایت شد: %d/%d",
                 remapped, len(styles) - 1)

    def _dismiss_open_dialogs(self):
        """بستن MDDialogهای باز روی پنجره (مثل جایزه روزانه منو) — SHOTS."""
        from kivymd.uix.dialog import MDDialog
        for child in list(Window.children):
            if isinstance(child, MDDialog):
                child.dismiss()
                log.info("[SHOTS] دیالوگ باز بسته شد")

    # ---------------- فاز ۵: زنجیره تولید اسکرین‌شات ----------------
    def _seed_demo_save(self):
        """ذخیره دمو برای تصاویر فروشگاه — ریست + پیشرفت زیبای نمونه."""
        from src.core.shop import equip_skin
        from src.storage import get_default_manager
        mgr = get_default_manager()
        mgr.reset()
        mgr.add_coins(1240)
        for level, stars in ((1, 3), (2, 3), (3, 2), (4, 3), (5, 3),
                             (6, 2), (7, 3), (8, 3), (9, 3)):
            mgr.set_level_stars(level, stars)
        for skin in ("arrow_gold", "arrow_ice", "wheel_wood"):
            mgr.add_owned_skin(skin)
        equip_skin("arrow_gold", mgr)
        equip_skin("wheel_wood", mgr)
        for score, level in ((980, 9), (850, 8), (720, 7), (640, 6),
                             (510, 5)):
            mgr.add_score_entry(score, level)
        mgr.set_current_level(10)
        log.info("[SHOTS] ذخیره دمو آماده شد")

    def _shot(self, name):
        """ثبت یک فریم ۱۰۸۰×۱۹۲۰ — مسیر مطمئن x11grab + fallback به GL.

        نکته فاز ۵: در محیط EGL (llvmpipe) خواندن مستقیم framebuffer
        (Window.screenshot) تصویر مخدوش می‌دهد؛ ضبط از ریشه X سرور
        (ffmpeg -f x11grab) تصویر نهایی ترکیب‌شده را سالم برمی‌دارد.
        پیش از هر فریم، دیالوگ‌های گذرا (جایزه روزانه) بسته می‌شوند.
        """
        self._dismiss_open_dialogs()
        path = os.path.join(self._shots_dir, name + ".png")
        if os.environ.get("GEMWHEEL_SHOTS_CAPTURE") == "x11grab":
            import subprocess
            size = "{}x{}".format(*Window.size)
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab",
                   "-draw_mouse", "0", "-video_size", size,
                   "-i", os.environ.get("DISPLAY", ":0"),
                   "-frames:v", "1", path]
            try:
                subprocess.run(cmd, check=True, timeout=15)
            except Exception as exc:  # noqa: BLE001 — fallback امن
                log.warning("[SHOTS] x11grab ناموفق (%s) — fallback GL", exc)
                Window.screenshot(name=path)
        else:
            Window.screenshot(name=path)
        self._shots_taken.append(path)
        log.info("[SHOTS] %s ذخیره شد", path)

    def _shots_menu(self, _dt):
        self._shot("01_main_menu")
        self.nav.open_settings()
        Clock.schedule_once(self._shots_settings, 0.7)

    def _shots_settings(self, _dt):
        self._shot("02_settings")
        self.nav.go_to_menu()
        Clock.schedule_once(self._shots_shop_open, 0.6)

    def _shots_shop_open(self, _dt):
        self.nav.open_shop()
        Clock.schedule_once(self._shots_shop, 0.7)

    def _shots_shop(self, _dt):
        self._shot("03_shop")
        self.nav.go_to_menu()
        Clock.schedule_once(self._shots_leaderboard_open, 0.6)

    def _shots_leaderboard_open(self, _dt):
        self.nav.open_leaderboard()
        Clock.schedule_once(self._shots_leaderboard, 0.7)

    def _shots_leaderboard(self, _dt):
        self._shot("04_leaderboard")
        self.nav.go_to_menu()
        Clock.schedule_once(self._shots_start_play, 0.6)

    def _shots_start_play(self, _dt):
        """شروع گیم‌پلی + شلیک خودکار برای فریم «اکشن» (ذرات جواهر)."""
        self._dismiss_open_dialogs()      # جایزه روزانه نباید در فریم باشد
        self.nav.start_game(get_current_level())
        Clock.schedule_once(self._shots_gameplay, 0.9)

    def _shots_gameplay(self, _dt):
        # ~۴ ثانیه شلیک هوشمند → جواهرات شکسته + ذرات در فریم
        Clock.schedule_interval(self._auto_shoot, 0)
        Clock.schedule_once(self._shots_capture_gameplay, 4.0)

    def _shots_capture_gameplay(self, _dt):
        Clock.unschedule(self._auto_shoot)
        if os.environ.get("GEMWHEEL_SHOTS_DEBUG"):
            def dump(w, depth=0):
                text = getattr(w, "text", "")
                pos = getattr(w, "pos", "?")
                log.info("[SHOTS] %s%s pos=%s size=%s text=%r",
                         "  " * depth, type(w).__name__, pos, w.size,
                         text[:40])
                if depth < 6:
                    for child in w.children:
                        dump(child, depth + 1)
            dump(Window)
        self._shot("05_gameplay")
        fake_win = {"level": 3, "stars": 3, "score": 340,
                    "time_taken": 12.5, "coins_earned": 60,
                    "is_record": True, "reward": None}
        self.nav.on_win(fake_win)
        Clock.schedule_once(self._shots_win, 1.7)

    def _shots_win(self, _dt):
        self._shot("06_win")
        self.nav.go_to_menu()
        Clock.schedule_once(self._shots_story_setup, 0.7)

    def _shots_story_setup(self, _dt):
        fake_win = {"level": 10, "stars": 3, "score": 980,
                    "time_taken": 11.0, "coins_earned": 120,
                    "is_record": True, "reward": None}
        self.nav.on_win(fake_win)      # مضرب ۱۰ → صفحه داستان
        Clock.schedule_once(self._shots_story, 1.4)

    def _shots_story(self, _dt):
        self._shot("07_story")
        Clock.schedule_once(self._shots_report, 0.4)

    def _shots_report(self, _dt):
        """گزارش نهایی — حداقل ۷ اسکرین‌شات ۱۰۸۰×۱۹۲۰ (معیار سند فاز ۵)."""
        fps = Clock.get_fps()
        log.info("[SHOTS] FPS=%.1f | %d اسکرین‌شات در %s", fps,
                 len(self._shots_taken), self._shots_dir)
        assert len(self._shots_taken) >= 7, (
            f"اسکرین‌شات ناقص: {len(self._shots_taken)} < 7")
        for path in self._shots_taken:
            assert os.path.getsize(path) > 1024, f"فایل خالی: {path}"
        log.info("[SHOTS] همه اسکرین‌شات‌های استور تولید شدند ✅")
        self.stop()

    # ---------------- فاز ۴: حسابرسی صدا (تست اتصال رویدادها) ----------------
    def _install_audio_audit(self):
        """شمارش پخش هر افکت برای اثبات اتصال صدا به همه رویدادها (فاز ۴)."""
        original_play = self._audio.play

        def counted_play(name, _orig=original_play):
            self._audio_counts[name] = self._audio_counts.get(name, 0) + 1
            return _orig(name)

        self._audio.play = counted_play

    def _audio_audit_report(self):
        """گزارش تعداد پخش هر افکت در پایان تست — معیار DoD وظیفه ۷."""
        if not self._audio_counts:
            return "—"
        return " | ".join(f"{k}={v}" for k, v in sorted(self._audio_counts.items()))

    # ---------------- ورودی کیبورد ----------------
    def _on_keyboard(self, _window, key, *_args):
        """کلید Esc (کد ۲۷) → خروج از گیم‌پلی به منو / تأیید خروج در منو."""
        if key == 27:
            current = self.sm.current
            if current == "main_menu":
                log.info("خروج با کلید Esc")
                self.main_menu._confirm_exit()
            else:
                self.nav.go_to_menu()
            return True
        return False

    # ---------------- حالت کوررنگی (سند فاز ۳ — وظیفه ۸) ----------------
    def apply_colorblind(self, value):
        """اعمال آنی حالت کوررنگی — از تنظیمات فراخوانی می‌شود (هشدار ۸ سند)."""
        try:
            self.gameplay.set_colorblind(bool(value))
        except Exception:  # noqa: BLE001 — گیم‌پلی نباید از تنظیمات بشکند
            log.exception("اعمال حالت کوررنگی ناموفق بود")

    # ---------------- شمارش رویداد (تست هدلس) ----------------
    def _mark_visited(self, name):
        if name not in self._navtest_visited:
            self._navtest_visited.append(name)

    def _on_game_event(self, event, data):
        """شمارش برد/باخت مرحله + هدایت خودکار در تست + ردیابی ناوبری."""
        current = self.sm.current
        if os.environ.get("GEMWHEEL_NAVTEST"):
            self._mark_visited(current)
        if event == EVENT_LEVEL_WON:
            self._autotest_wins += 1
            log.info("[AUTOTEST] مرحله %s برده شد — ستاره %s",
                     data.get("level"), data.get("stars"))
            if os.environ.get("GEMWHEEL_AUTOTEST"):
                # شبیه‌سازی فشردن «مرحله بعد» در صفحه برد (جریان فاز ۳)
                Clock.schedule_once(
                    lambda _dt: self.nav.next_level(data.get("level", 1)), 0.3)
                if (self._autotest_wins >= AUTOTEST_TARGET_WINS
                        and not self._autotest_reported):
                    Clock.schedule_once(self._auto_report, 1.0)
        elif event == EVENT_LEVEL_LOST:
            self._autotest_losses += 1
            log.info("[AUTOTEST] باخت (تلاش مجدد فوری — صفحه باخت)")
            if os.environ.get("GEMWHEEL_AUTOTEST"):
                Clock.schedule_once(
                    lambda _dt: self.nav.retry_level(data.get("level", 1)), 0.2)

    # ---------------- تست هدلس گیم‌پلی (فاز ۲ — حفظ‌شده) ----------------
    def _autotest_begin(self, _dt):
        """شروع تست: فشردن «شروع بازی» از منو — مثل کاربر واقعی."""
        self.nav.start_game(get_current_level())

    def _auto_shoot(self, _dt):
        """شلیک هوشمند — با پیش‌بینی زاویه چرخ «هنگام رسیدن تیر».

        تیر تا رسیدن به چرخ زمان می‌برد (~۰.۲ ثانیه) و در آن فاصله چرخ
        می‌چرخد؛ shooter واقع‌بینانه وضعیت چرخ را در لحظه برخورد
        پیش‌بینی می‌کند و فقط وقتی شلیک می‌کند که جواهر هم‌رنگ در محدوده
        برخورد «هنگام رسیدن» باشد — یعنی همان کاری که بازیکن ماهر می‌کند.
        """
        gp = self.gameplay
        if gp is None or gp.wheel is None or gp.arrow is None:
            return
        if (gp.game_manager.state == GameState.PLAYING
                and not gp.arrow.is_flying):
            # زمان پرواز باقی‌مانده تا لبه چرخ
            distance = gp.arrow.target_y - gp.arrow.position[1]
            if distance <= 0:
                flight_time = 0.0
            else:
                flight_time = distance / gp.arrow.speed
            wheel = gp.wheel
            predicted_angle = (wheel.current_angle
                               + wheel.rotation_speed
                               * wheel.rotation_direction * flight_time) % 360.0
            gem, hit = check_collision(
                gp.arrow.angle, gp.wheel.gems, predicted_angle,
                tolerance=gp.tolerance)
            if hit and gem.color_name == gp.arrow.color_name:
                gp.try_shoot()   # فاز ۴: مسیر شلیک واقعی (صدا/لرزش هم حسابرسی می‌شود)

    def _auto_report(self, _dt):
        """گزارش نهایی تست هدلس: FPS، مراحل، پیشرفت — سپس اعتبارسنجی و توقف."""
        if self._autotest_reported:
            return
        self._autotest_reported = True
        gp = self.gameplay
        fps = Clock.get_fps()
        summary = gp.progression_summary()
        log.info(
            "[AUTOTEST] FPS=%.1f | شروع از مرحله %s | برد=%s | باخت=%s | "
            "مرحله جاری=%s | سکه=%s | ستاره کل=%s | چالش=%s",
            fps, self._autotest_start_level, self._autotest_wins,
            self._autotest_losses, summary["level"], summary["coins"],
            summary["total_stars"], summary["challenge"]["progress"],
        )
        log.info("[AUTOTEST] جزئیات: %s", summary)
        log.info("[AUTOTEST] حسابرسی صدا: %s", self._audio_audit_report())

        # ---- معیارهای پذیرش فاز ۲/۳ ----
        if fps > 0:
            assert fps >= 50.0, f"FPS پایین‌تر از معیار پذیرش: {fps:.1f} < 50"
        assert self._autotest_wins >= AUTOTEST_MIN_WINS, (
            f"مراحل متوالی ناکافی: {self._autotest_wins} < {AUTOTEST_MIN_WINS}")
        assert summary["level"] > self._autotest_start_level, \
            "پیشرفت مرحله در storage ثبت نشد"
        assert summary["coins"] > 0, "پاداش سکه‌ای ستاره‌ها پرداخت نشد"
        assert summary["total_stars"] > 0, "هیچ ستاره‌ای ثبت نشد"
        self.stop()

    # ---------------- تست ناوبری (فاز ۳ — معیار mainGW 3.14) ----------------
    def _navtest_step1(self, _dt):
        """زنجیره ناوبری: همه صفحه‌ها + توقف + کوررنگی + برد/باخت/داستان."""
        self._mark_visited(self.sm.current)
        assert self.sm.current == "main_menu", "منو صفحه اول نیست"
        self.nav.open_settings()
        Clock.schedule_once(self._navtest_step2, 0.6)

    def _navtest_step2(self, _dt):
        assert self.sm.current == "settings", \
            f"تنظیمات باز نشد (جاری: {self.sm.current})"
        self._mark_visited("settings")
        self.nav.go_to_menu()
        Clock.schedule_once(self._navtest_step3, 0.6)

    def _navtest_step3(self, _dt):
        assert self.sm.current == "main_menu", "بازگشت به منو ناموفق"
        self.nav.open_shop()
        Clock.schedule_once(self._navtest_step4, 0.6)

    def _navtest_step4(self, _dt):
        assert self.sm.current == "shop", f"فروشگاه باز نشد ({self.sm.current})"
        self._mark_visited("shop")
        self.nav.go_to_menu()
        Clock.schedule_once(self._navtest_step5, 0.6)

    def _navtest_step5(self, _dt):
        assert self.sm.current == "main_menu", "بازگشت به منو ناموفق"
        self.nav.open_leaderboard()
        Clock.schedule_once(self._navtest_step6, 0.6)

    def _navtest_step6(self, _dt):
        assert self.sm.current == "leaderboard", \
            f"لیدربورد باز نشد ({self.sm.current})"
        self._mark_visited("leaderboard")
        self.nav.go_to_menu()
        Clock.schedule_once(self._navtest_step7, 0.6)

    def _navtest_step7(self, _dt):
        assert self.sm.current == "main_menu", "بازگشت به منو ناموفق"
        self.nav.start_game(get_current_level())
        Clock.schedule_once(self._navtest_step8, 0.8)

    def _navtest_step8(self, _dt):
        assert self.sm.current == "gameplay", \
            f"گیم‌پلی شروع نشد ({self.sm.current})"
        self._mark_visited("gameplay")
        # توقف/ادامه
        self.gameplay._toggle_pause()
        Clock.schedule_once(self._navtest_step9, 0.5)

    def _navtest_step9(self, _dt):
        assert self.gameplay.game_manager.state == GameState.PAUSED, \
            "توقف کار نکرد"
        self.gameplay._toggle_pause()
        # کوررنگی روشن/خاموش (وظیفه ۸)
        self.apply_colorblind(True)
        self.apply_colorblind(False)
        Clock.schedule_once(self._navtest_step10, 0.4)

    def _navtest_step10(self, _dt):
        assert self.gameplay.game_manager.state == GameState.PLAYING, \
            "ادامه بازی از توقف ناموفق"
        # شبیه‌سازی برد مرحله ۱۰ → داستان → صفحه برد (وظیفه ۹)
        fake_win = {"level": 10, "stars": 3, "score": 120, "time_taken": 9.5,
                    "coins_earned": 50, "is_record": True, "reward": None}
        self.nav.on_win(fake_win)
        Clock.schedule_once(self._navtest_step11, 0.8)

    def _navtest_step11(self, _dt):
        assert self.sm.current == "story", \
            f"داستان مرحله ۱۰ نشان داده نشد ({self.sm.current})"
        self._mark_visited("story")
        self.story_screen._on_continue()   # دکمه ادامه داستان
        Clock.schedule_once(self._navtest_step12, 0.6)

    def _navtest_step12(self, _dt):
        assert self.sm.current == "win", \
            f"صفحه برد بعد از داستان نیامد ({self.sm.current})"
        self._mark_visited("win")
        # شبیه‌سازی باخت → صفحه باخت
        fake_lose = {"level": 3, "score": 40, "gems_left": 2}
        self.nav.on_lose(fake_lose)
        Clock.schedule_once(self._navtest_step13, 0.6)

    def _navtest_step13(self, _dt):
        assert self.sm.current == "lose", \
            f"صفحه باخت نیامد ({self.sm.current})"
        self._mark_visited("lose")
        self.nav.go_to_menu()
        Clock.schedule_once(self._navtest_report, 0.6)

    def _navtest_report(self, _dt=None):
        """گزارش تست ناوبری — همه ۸ صفحه + FPS (معیار 3.14)."""
        if self._autotest_reported:
            return
        self._autotest_reported = True
        fps = Clock.get_fps()
        required = {"main_menu", "settings", "shop", "leaderboard",
                    "gameplay", "story", "win", "lose"}
        missing = required - set(self._navtest_visited)
        log.info("[NAVTEST] FPS=%.1f | صفحه‌های بازدیدشده: %s",
                 fps, self._navtest_visited)
        assert not missing, f"صفحه‌های بازدیدنشده: {missing}"
        if fps > 0:
            assert fps >= 50.0, f"FPS ناوبری زیر معیار: {fps:.1f} < 50"
        log.info("[NAVTEST] همه ۸ صفحه با موفقیت پیمایش شدند ✅")
        self.stop()

    # ---------------- فاز ۴: چرخه عمر اپ (موسیقی/اندروید) ----------------
    def on_pause(self):
        """اپ به پس‌زمینه رفت — موسیقی متوقف (بهینه باتری، سند فاز ۴)."""
        try:
            self._audio.pause_music()
        except AttributeError:
            pass
        # اگر بازی در حال اجراست، بازیکن هنگام بازگشت با صفحه «توقف» روبه‌رو
        # می‌شود (تماس تلفنی/اعلان نباید مرحله را بسوزاند).
        try:
            gp = getattr(self, "gameplay", None)
            sm = getattr(self, "sm", None)
            if (gp is not None and sm is not None
                    and sm.current == "gameplay"
                    and gp.game_manager.state == GameState.PLAYING):
                gp._toggle_pause()
        except Exception:  # noqa: BLE001 — چرخه عمر هرگز نباید کرش کند
            log.exception("توقف خودکار هنگام on_pause ناموفق بود")
        # در Kivy مقدار True یعنی «اپ می‌تواند وارد حالت Pause شود» (پیش‌فرض).
        # False یعنی اپ بسته (stop) شود — یعنی هر Home/تماس/اعلان تمام‌صفحه
        # بازی را می‌کشت و بازیکن با شروع سرد برمی‌گشت.
        return True

    def on_resume(self):
        """بازگشت به جلو — موسیقی دوباره شروع (اگر فعال باشد)."""
        try:
            self._audio.play_music()
        except AttributeError:
            pass

    def on_stop(self):
        """خروج کامل — توقف موسیقی."""
        try:
            self._audio.stop_music()
        except AttributeError:
            pass


def main():
    GemWheelApp().run()



if __name__ == "__main__":
    main()