# -*- coding: utf-8 -*-
"""مدیر اصلی بازی — ماشین وضعیت (State Machine) + رویدادها (Observer).

اسکلت فاز ۰: فقط ساختار وضعیت‌ها، رویدادها و امضای متدها تعریف شده است.
پیاده‌سازی کامل در فاز ۱ (حلقه گیم‌پلی) و فاز ۲ (پیشرفت و ذخیره‌سازی) انجام می‌شود.

الگوهای طراحی:
    - State Pattern : تغییر رفتار بازی بر اساس وضعیت جاری
    - Observer      : ماژول‌های UI/صدا/لرزش بدون وابستگی مستقیم،
                      به رویدادهای بازی (gem_broken و ...) گوش می‌دهند.
"""

import logging

from src.constants import DEFAULT_LIVES

log = logging.getLogger(__name__)


class GameState:
    """وضعیت‌های ممکن بازی — هر وضعیت یک صفحه/رفتار مشخص دارد."""

    MENU = "menu"                # منوی اصلی
    PLAYING = "playing"          # در حال گیم‌پلی
    PAUSED = "paused"            # توقف موقت
    WIN = "win"                  # برد مرحله
    LOSE = "lose"                # باخت مرحله (جان صفر)
    SHOP = "shop"                # فروشگاه اسکین‌ها
    SETTINGS = "settings"        # تنظیمات
    STORY = "story"              # نمایش داستان (هر ۱۰ مرحله)
    LEADERBOARD = "leaderboard"  # لیدربورد محلی


ALL_STATES = (
    GameState.MENU, GameState.PLAYING, GameState.PAUSED,
    GameState.WIN, GameState.LOSE, GameState.SHOP,
    GameState.SETTINGS, GameState.STORY, GameState.LEADERBOARD,
)

# ---------------- رویدادهای بازی (برای Observerها) ----------------
EVENT_STATE_CHANGED = "state_changed"       # data: وضعیت جدید
EVENT_GEM_BROKEN = "gem_broken"             # data: رنگ جواهر + امتیاز
EVENT_LIFE_LOST = "life_lost"               # data: جان باقی‌مانده
EVENT_LEVEL_WON = "level_won"               # data: ستاره‌ها + امتیاز نهایی + زمان
EVENT_LEVEL_LOST = "level_lost"             # data: None
EVENT_REVERSAL_WARNING = "reversal_warning" # data: None — هشدار قبل از معکوس شدن
EVENT_REVERSAL_DONE = "reversal_done"       # data: جهت جدید — لحظه معکوس‌شدن (فاز ۲)
EVENT_CHEST_OPENED = "chest_opened"         # data: محتوای صندوق
EVENT_DAILY_REWARD = "daily_reward"         # data: جایزه ورود روزانه
EVENT_CHALLENGE_COMPLETED = "challenge_completed"  # data: چالش روزانه کامل‌شده (فاز ۲)
EVENT_STARS_EARNED = "stars_earned"         # data: ستاره‌های مرحله + بهترین بودن (فاز ۲)


class GameManager:
    """قلب بازی: نگهداری وضعیت جاری و هماهنگی بین همه ماژول‌ها.

    مسئولیت دارد: وضعیت، مرحله، جان، امتیاز، انتشار رویداد.
    مسئولیت ندارد: رسم بصری (widgets/)، ذخیره‌سازی (storage/)، صدا (audio_manager/).
    """

    def __init__(self):
        self.state = GameState.MENU
        self.level = 1
        self.lives = DEFAULT_LIVES
        self.score = 0
        self._observers = []          # لیست callback(event, data)

    # ---------------- Observer ----------------
    def subscribe(self, callback):
        """ثبت یک شنونده رویداد (UI، صدا، لرزش و ...)."""
        if callback not in self._observers:
            self._observers.append(callback)

    def unsubscribe(self, callback):
        """حذف شنونده رویداد."""
        if callback in self._observers:
            self._observers.remove(callback)

    def _notify(self, event, data=None):
        """انتشار رویداد به همه شنونده‌ها (خطای یک شنونده بقیه را نمی‌شکند)."""
        for cb in list(self._observers):
            try:
                cb(event, data)
            except Exception:  # noqa: BLE001 — جداسازی خطای شنونده‌ها
                log.exception("خطا در شنونده رویداد %s", event)

    # ---------------- انتقال وضعیت‌ها (پیاده‌سازی فاز ۱) ----------------
    def change_state(self, new_state):
        """تغییر وضعیت با اعتبارسنجی + انتشار EVENT_STATE_CHANGED. (فاز ۱)"""
        if new_state not in ALL_STATES:
            raise ValueError(f"وضعیت نامعتبر: {new_state}")
        if self.state == new_state:
            return
        self.state = new_state
        log.info("تغییر وضعیت: %s", new_state)
        self._notify(EVENT_STATE_CHANGED, new_state)

    def reset_level(self):
        """شروع مجدد همان مرحله از ابتدا (پس از باخت). (فاز ۱)"""
        self.lives = DEFAULT_LIVES
        self.score = 0
        self.change_state(GameState.PLAYING)

    def pause_game(self):
        """توقف موقت حلقه گیم‌پلی. (فاز ۱)"""
        if self.state == GameState.PLAYING:
            self.change_state(GameState.PAUSED)

    def resume_game(self):
        """ادامه بازی از حالت توقف. (فاز ۱)"""
        if self.state == GameState.PAUSED:
            self.change_state(GameState.PLAYING)

    def exit_game(self):
        """بازگشت به منوی اصلی — ذخیره پیشرفت در فاز ۲ اضافه می‌شود. (فاز ۱)"""
        self.change_state(GameState.MENU)

    def publish(self, event, data=None):
        """انتشار عمومی رویداد برای Observerهای بیرونی (صدا/لرزش — فاز ۴)."""
        self._notify(event, data)

    # ================================================================
    # ناوبری فاز ۳ — اتصال State Machine به ScreenManager (وظیفه ۹ سند)
    # ================================================================
    # صفحه‌های ثبت‌شده: main_menu | gameplay | settings | shop |
    #                   leaderboard | story | win | lose
    # انتقال‌ها SlideTransition با مدت < ۲۵۰ms (معیار mainGW 3.2).

    def attach_screen_manager(self, sm, gameplay_screen=None):
        """اتصال ScreenManager + صفحه گیم‌پلی (از main.py — فاز ۳)."""
        self.sm = sm
        self.gameplay_screen = gameplay_screen
        # صفحه گیم‌پلی برای مسیر برد/باخت/داستان/خروج-به-منو به همین
        # GameManager نیاز دارد. قبلاً gameplay.nav هرگز مقداردهی نمی‌شد (None)
        # و بازی واقعی همیشه جریان قدیمی فاز ۲ را اجرا می‌کرد: صفحه برد/باخت/
        # داستان نمایش داده نمی‌شد، لیدربورد خالی می‌ماند و «خروج به منو» در
        # توقف کاری نمی‌کرد.
        if gameplay_screen is not None:
            gameplay_screen.nav = self
        log.info("ScreenManager به GameManager متصل شد (%s صفحه)",
                 len(sm.screens) if sm is not None else 0)

    def _nav(self, screen_name, direction="left"):
        """جابه‌جایی امن بین صفحه‌ها — بدون sm (تست خالص) ساکت رد می‌شود."""
        sm = getattr(self, "sm", None)
        if sm is None:
            return False
        sm.transition.direction = direction
        sm.current = screen_name
        return True

    # ---------------- ورود/خروج گیم‌پلی ----------------
    def start_game(self, level=1):
        """شروع بازی از مرحله مشخص — مقداردهی + ناوبری به گیم‌پلی (فاز ۳)."""
        self.level = max(1, int(level))
        self.lives = DEFAULT_LIVES
        self.score = 0
        self.change_state(GameState.PLAYING)
        sm = getattr(self, "sm", None)
        if sm is not None:
            sm.transition.direction = "left"
            sm.current = "gameplay"
            gp = getattr(self, "gameplay_screen", None)
            if gp is not None:
                gp.load_level(self.level)

    def continue_game(self):
        """ادامه بازی از آخرین پیشرفت ذخیره‌شده (سند فاز ۳ — وظیفه ۱)."""
        from src.storage import get_current_level
        self.start_game(get_current_level())

    def next_level(self, level=None):
        """رفتن به مرحله بعد — دکمه «مرحله بعد» صفحه برد (فاز ۳).

        با level مشخص: مرحله بعد همان مقدار؛ بدون level (قرارداد فاز ۱):
        مرحله فعلی GameManager + ۱.
        """
        if level is None:
            level = self.level
        self.start_game(int(level) + 1)

    def retry_level(self, level=None):
        """تلاش مجدد همان مرحله — دکمه صفحه برد/باخت (فاز ۳)."""
        if level is None:
            level = self.level
        self.start_game(int(level))

    # ---------------- جریان برد/باخت/داستان (وظیفه ۹ سند فاز ۳) ----------------
    def on_win(self, win_data):
        """پس از برد: ثبت لیدربورد → داستان (هر ۱۰ مرحله) یا صفحه برد."""
        from src.storage import add_score_entry

        level = int(win_data.get("level", self.level))
        try:
            add_score_entry(int(win_data.get("score", 0)), level)
        except Exception:  # noqa: BLE001 — لیدربورد هرگز جریان برد را نمی‌شکند
            log.exception("ثبت رکورد لیدربورد ناموفق بود")

        if level % 10 == 0 and not getattr(self, "autotest_skip_story", False):
            # وظیفه ۷ سند فاز ۳: داستان هر ۱۰ مرحله — سپس صفحه برد
            self._nav("story", "left")
            story = self._screen("story")
            if story is not None:
                story.setup(level, win_data)
        else:
            self.show_win_screen(win_data)
        self.level = level

    def show_win_screen(self, win_data):
        """نمایش صفحه برد با داده کامل (داستان «ادامه» هم به این‌جا می‌رسد)."""
        self._nav("win", "left")
        win = self._screen("win")
        if win is not None:
            win.setup(**win_data)

    def on_lose(self, lose_data):
        """پس از باخت: ثبت لیدربورد → صفحه باخت (تلاش مجدد فوری)."""
        from src.storage import add_score_entry

        try:
            add_score_entry(int(lose_data.get("score", 0)),
                            int(lose_data.get("level", self.level)))
        except Exception:  # noqa: BLE001
            log.exception("ثبت رکورد لیدربورد ناموفق بود")
        self._nav("lose", "left")
        lose = self._screen("lose")
        if lose is not None:
            lose.setup(**lose_data)

    def _screen(self, name):
        """دریافت صفحه ثبت‌شده — با گارد تست خالص."""
        sm = getattr(self, "sm", None)
        if sm is None:
            return None
        try:
            return sm.get_screen(name)
        except Exception:  # noqa: BLE001
            return None

    # ---------------- صفحه‌های جانبی ----------------
    def go_to_menu(self):
        """بازگشت به منوی اصلی — دکمه‌های «منو» همه صفحه‌ها (فاز ۳)."""
        self.change_state(GameState.MENU)
        self._nav("main_menu", "right")

    def open_settings(self):
        """باز کردن تنظیمات از منو (فاز ۳)."""
        self._nav("settings", "left")

    def open_shop(self):
        """باز کردن فروشگاه از منو (فاز ۳)."""
        self._nav("shop", "left")

    def open_leaderboard(self):
        """باز کردن لیدربورد از منو (فاز ۳)."""
        self._nav("leaderboard", "left")
