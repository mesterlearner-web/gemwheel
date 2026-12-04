# -*- coding: utf-8 -*-
"""مدیریت ذخیره‌سازی JSON — پیاده‌سازی کامل فاز ۲ (امن، اتمیک، نسخه‌بندی‌شده).

امنیت داده (هشدار ۱ سند فاز ۲):
    * ذخیره «اتمیک»: ابتدا در ``save.json.tmp`` نوشته و پس از fsync با
      ``os.replace()`` جایگزین می‌شود — اگر کاربر وسط ذخیره بازی را ببندد یا
      برق قطع شود، فایل قبلی سالم می‌ماند و نیمه‌نوشته هرگز دیده نمی‌شود.
    * اگر فایل موجود خراب (JSON نامعتبر) باشد، ساختار پیش‌فرض بارگذاری و
      هشدار لاگ می‌شود — بازی هرگز به‌خاطر فایل خراب کرش نمی‌کند.
    * فیلد ``version`` برای مهاجرت داده در آینده؛ ``_migrate`` نسخه ۱
      (ساختار فاز ۰) را به نسخه ۲ (ساختار سند فاز ۲) تبدیل می‌کند.

مسیر ذخیره‌سازی (سند فاز ۲ — وظیفه ۳):
    * اندروید:  ``App.get_running_app().user_data_dir``  (تزریق‌شده از main)
    * دسکتاپ/تست:  متغیر محیطی ``GEMWHEEL_DATA_DIR`` و در نبود آن ``data/`` پروژه

ساختار فایل (نسخه ۲ — قرارداد سند فاز ۲):
    version, player{coins, current_level, highest_level, total_stars, extra_lives},
    progress{level_stars, best_scores},
    daily{last_login_date, login_streak, daily_challenge_completed,
          daily_challenge_progress, daily_challenge_date, daily_challenge_id},
    rewards{boxes_opened, last_box_level},
    skins{owned, equipped_arrow, equipped_wheel},
    settings{sound_enabled, vibration_enabled, colorblind_mode, language},
    leaderboard[]   (آماده فاز ۳)

دو لایه API:
    * ``StorageManager`` — کلاس تزریق‌پذیر (تست + اندروید)
    * توابع ماژولی (``load_data``, ``add_coins``, ...) — قرارداد سند فاز ۲،
      روی نمونه پیش‌فرض کار می‌کنند تا مصرف‌کننده‌ها یک‌خطی بمانند.
"""

import copy
import json
import logging
import os
from datetime import date

from src.config import (
    DATA_DIR, DEFAULT_SETTINGS, LEADERBOARD_KEEP_ENTRIES, SAVE_FILE_NAME,
    SAVE_KEY_BEST_SCORES, SAVE_KEY_BEST_STAGE, SAVE_KEY_BOXES_OPENED,
    SAVE_KEY_CHALLENGE_COMPLETED, SAVE_KEY_CHALLENGE_DATE,
    SAVE_KEY_CHALLENGE_ID, SAVE_KEY_CHALLENGE_PROGRESS,
    SAVE_KEY_COINS, SAVE_KEY_CURRENT_LEVEL, SAVE_KEY_DAILY,
    SAVE_KEY_EQUIPPED_ARROW, SAVE_KEY_EQUIPPED_SKIN_V1,
    SAVE_KEY_EQUIPPED_WHEEL, SAVE_KEY_HIGHEST_LEVEL, SAVE_KEY_LAST_BOX_LEVEL,
    SAVE_KEY_LAST_LOGIN, SAVE_KEY_LEADERBOARD, SAVE_KEY_LEVEL_STARS,
    SAVE_KEY_LOGIN_STREAK, SAVE_KEY_OWNED_SKINS, SAVE_KEY_OWNED_SKINS_V1,
    SAVE_KEY_PLAYER, SAVE_KEY_PROGRESS, SAVE_KEY_REWARDS, SAVE_KEY_SETTINGS,
    SAVE_KEY_SKINS, SAVE_KEY_STARS, SAVE_KEY_TOTAL_STARS,
    SAVE_KEY_EXTRA_LIVES, SAVE_KEY_VERSION, SAVE_SCHEMA_VERSION,
    SAVE_TMP_SUFFIX, SETTING_COLORBLIND, SETTING_LANGUAGE,
    SETTING_MUSIC, SETTING_SOUND, SETTING_VIBRATION,
)
from src.constants import DEFAULT_OWNED_SKINS

log = logging.getLogger(__name__)

# نسخه ۲ — ساختار قراردادی سند فاز ۲ (تنها منبع حقیقت schema)
DEFAULT_SAVE = {
    SAVE_KEY_VERSION: SAVE_SCHEMA_VERSION,
    SAVE_KEY_PLAYER: {
        SAVE_KEY_COINS: 0,
        SAVE_KEY_CURRENT_LEVEL: 1,
        SAVE_KEY_HIGHEST_LEVEL: 1,
        SAVE_KEY_TOTAL_STARS: 0,
        SAVE_KEY_EXTRA_LIVES: 0,
    },
    SAVE_KEY_PROGRESS: {
        SAVE_KEY_LEVEL_STARS: {},   # {"1": 3, "2": 2, ...} — بهترین رکورد هر مرحله
        SAVE_KEY_BEST_SCORES: {},   # {"1": 150, ...}        — بهترین امتیاز هر مرحله
    },
    SAVE_KEY_DAILY: {
        SAVE_KEY_LAST_LOGIN: "",
        SAVE_KEY_LOGIN_STREAK: 0,
        SAVE_KEY_CHALLENGE_COMPLETED: False,
        SAVE_KEY_CHALLENGE_PROGRESS: 0,
        SAVE_KEY_CHALLENGE_DATE: "",
        SAVE_KEY_CHALLENGE_ID: "",
    },
    SAVE_KEY_REWARDS: {
        SAVE_KEY_BOXES_OPENED: 0,
        SAVE_KEY_LAST_BOX_LEVEL: 0,
    },
    SAVE_KEY_SKINS: {
        SAVE_KEY_OWNED_SKINS: list(DEFAULT_OWNED_SKINS),
        SAVE_KEY_EQUIPPED_ARROW: DEFAULT_OWNED_SKINS[0],
        SAVE_KEY_EQUIPPED_WHEEL: DEFAULT_OWNED_SKINS[1],
    },
    SAVE_KEY_SETTINGS: {
        SETTING_SOUND: True,
        SETTING_MUSIC: True,        # فاز ۴ — موسیقی پس‌زمینه
        SETTING_VIBRATION: True,
        SETTING_COLORBLIND: False,
        SETTING_LANGUAGE: "fa",
    },
    SAVE_KEY_LEADERBOARD: [],       # [{"score": int, "level": int, "date": iso}]
}

# نگاشت مقادیر قدیمی اسکین فاز ۰ → شناسه‌های فاز ۲
_V1_SKIN_MAP = {"default": list(DEFAULT_OWNED_SKINS)}


def get_storage_path():
    """مسیر فایل ذخیره‌سازی سازگار با اندروید و دسکتاپ (سند فاز ۲).

    اولویت:
        ۱. متغیر محیطی ``GEMWHEEL_DATA_DIR`` — ایزوله‌سازی تست/CI (همیشه برنده)
        ۲. مسیر تزریق‌شده App ``user_data_dir`` — اندروید/دسکتاپ واقعی
        ۳. پوشه ``data/`` پروژه — دسکتاپ بدون App (تست خالص)

    نکته مقاومتی: دسترسی به ``user_data_dir`` می‌تواند در محیط‌های محدود
    (سرور بدون home استاندارد) استثنا بدهد؛ هر خطا → fallback امن.
    """
    env_dir = os.environ.get("GEMWHEEL_DATA_DIR")
    if env_dir:
        return os.path.join(env_dir, SAVE_FILE_NAME)
    try:  # lazy import — هسته باید بدون Kivy هم تست‌پذیر بماند
        from kivy.app import App
        app = App.get_running_app()
        if app is not None:
            user_dir = app.user_data_dir  # property — ممکن است استثنا بدهد
            if user_dir:
                return os.path.join(user_dir, SAVE_FILE_NAME)
    except Exception:  # noqa: BLE001 — هر مشکلی → مسیر جایگزین
        log.debug("user_data_dir در دسترس نیست — fallback به مسیر محلی")
    return os.path.join(DATA_DIR, SAVE_FILE_NAME)


def _deep_merge(default, loaded):
    """ادغام عمیق داده بارگذاری‌شده روی پیش‌فرض — کلید گمشده خودکار ترمیم می‌شود."""
    result = copy.deepcopy(default)
    for key, value in (loaded or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _migrate(data):
    """مهاجرت نسخه‌های قدیمی به ساختار جاری — فعلاً v1 (فاز ۰) → v2."""
    version = int(data.get(SAVE_KEY_VERSION, 1) or 1)
    if version >= SAVE_SCHEMA_VERSION:
        return _deep_merge(DEFAULT_SAVE, data)

    if version == 1:
        log.info("مهاجرت ذخیره نسخه ۱ → نسخه ۲")
        migrated = copy.deepcopy(DEFAULT_SAVE)
        migrated[SAVE_KEY_PLAYER][SAVE_KEY_COINS] = int(data.get(SAVE_KEY_COINS, 0) or 0)
        migrated[SAVE_KEY_PLAYER][SAVE_KEY_EXTRA_LIVES] = int(data.get("extra_lives", 0) or 0)
        best_stage = int(data.get(SAVE_KEY_BEST_STAGE, 1) or 1)
        migrated[SAVE_KEY_PLAYER][SAVE_KEY_HIGHEST_LEVEL] = best_stage
        migrated[SAVE_KEY_PLAYER][SAVE_KEY_CURRENT_LEVEL] = max(1, best_stage)
        migrated[SAVE_KEY_PROGRESS][SAVE_KEY_LEVEL_STARS] = dict(
            data.get(SAVE_KEY_STARS, {}) or {})
        migrated[SAVE_KEY_LEADERBOARD] = list(data.get(SAVE_KEY_LEADERBOARD, []) or [])

        # اسکین‌ها: «default» فاز ۰ → جفت اسکین کلاسیک فاز ۲
        v1_owned = data.get(SAVE_KEY_OWNED_SKINS_V1, []) or []
        owned = []
        for skin in v1_owned:
            owned.extend(_V1_SKIN_MAP.get(skin, [skin]))
        migrated[SAVE_KEY_SKINS][SAVE_KEY_OWNED_SKINS] = sorted(set(owned)) or list(DEFAULT_OWNED_SKINS)
        equipped = data.get(SAVE_KEY_EQUIPPED_SKIN_V1, "default")
        if equipped in ("default", None):
            migrated[SAVE_KEY_SKINS][SAVE_KEY_EQUIPPED_WHEEL] = DEFAULT_OWNED_SKINS[1]
        else:
            migrated[SAVE_KEY_SKINS][SAVE_KEY_EQUIPPED_WHEEL] = equipped

        # تنظیمات: نام‌های کلید فاز ۰ → سند فاز ۲
        v1_settings = data.get(SAVE_KEY_SETTINGS, {}) or {}
        migrated[SAVE_KEY_SETTINGS] = {
            SETTING_SOUND: bool(v1_settings.get("sound", True)),
            SETTING_VIBRATION: bool(v1_settings.get("vibration", True)),
            SETTING_COLORBLIND: bool(v1_settings.get("colorblind_mode", False)),
            SETTING_LANGUAGE: v1_settings.get("language", "fa"),
        }
        migrated[SAVE_KEY_DAILY][SAVE_KEY_LAST_LOGIN] = data.get(SAVE_KEY_LAST_LOGIN, "") or ""
        migrated[SAVE_KEY_VERSION] = SAVE_SCHEMA_VERSION
        return migrated

    # نسخه ناشناخته از آینده → امن‌ترین حالت: پیش‌فرض
    log.warning("نسخه ذخیره ناشناخته (%s) — بازگشت به پیش‌فرض", version)
    return copy.deepcopy(DEFAULT_SAVE)


class StorageManager:
    """بارگذاری و ذخیره امن فایل JSON + عملیات دامنه پیشرفت بازی.

    یک نمونه از App ساخته و تزریق می‌شود (پارامتر ``data_dir`` امکان
    ایزوله‌سازی کامل در تست‌ها را می‌دهد — قرارداد فاز ۰).
    """

    def __init__(self, data_dir=None):
        if data_dir:  # تزریق صریح مسیر (اندروید/تست) همیشه برنده است
            self.data_dir = data_dir
        else:
            self.data_dir = os.path.dirname(get_storage_path()) or DATA_DIR
        self.save_path = os.path.join(self.data_dir, SAVE_FILE_NAME)
        self._cache = None   # (امضای فایل, داده مهاجرت‌شده) — فقط کش خواندن

    # ---------------- هسته I/O ----------------
    def _signature(self):
        """امضای فایل ذخیره (mtime/اندازه/inode) برای اعتبارسنجی کش؛ ناموجود → None."""
        try:
            st = os.stat(self.save_path)
        except OSError:
            return None
        return (st.st_mtime_ns, st.st_ctime_ns, st.st_size, st.st_ino)

    def load(self):
        """خواندن فایل ذخیره؛ در نبود/خرابی فایل، مقدار پیش‌فرض برمی‌گردد.

        کارایی: بازی در هر شکستن جواهر چندین بار storage را می‌خواند (چالش
        روزانه و...). تا وقتی فایل تغییر نکرده، نتیجه تجزیه‌شده از کش داده
        می‌شود (کپی عمیق — فراخوان آزاد است آن را تغییر دهد)؛ هر تغییر فایل
        (حتی بیرونی) با امضای stat کشف و کش باطل می‌شود.
        """
        sig = self._signature()
        if sig is None:
            self._cache = None
            return copy.deepcopy(DEFAULT_SAVE)
        cached = self._cache
        if cached is not None and cached[0] == sig:
            return copy.deepcopy(cached[1])
        try:
            with open(self.save_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            migrated = _migrate(data)
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
            # خراب/ناقص/ناموجود/ساختار نامعتبر (مثلاً JSON معتبر ولی نه dict) —
            # قبلاً TypeError/AttributeError اپ را در هر شروع می‌کشت
            log.warning("فایل ذخیره خراب بود (%s) — ساختار پیش‌فرض بارگذاری شد", exc)
            self._cache = None
            return copy.deepcopy(DEFAULT_SAVE)
        self._cache = (sig, migrated)
        return copy.deepcopy(migrated)

    def save(self, data, durable=True):
        """ذخیره اتمیک: نوشتن در tmp + (fsync) + os.replace (هشدار ۱ سند فاز ۲).

        ``durable=False`` فقط fsync را حذف می‌کند (جایگزینی اتمیک می‌ماند، پس
        فایل هرگز نیمه‌نوشته نمی‌شود) — برای به‌روزرسانی‌های پرتکرار کم‌اهمیت
        مثل پیشرفت چالش روزانه که روی حافظه فلش اندروید می‌تواند فریم را بپراند.
        """
        self._cache = None
        try:
            os.makedirs(self.data_dir, exist_ok=True)
            tmp_path = self.save_path + SAVE_TMP_SUFFIX
            with open(tmp_path, "w", encoding="utf-8") as fh:
                json.dump(copy.deepcopy(data), fh, ensure_ascii=False, indent=2)
                fh.flush()
                if durable:
                    os.fsync(fh.fileno())
            os.replace(tmp_path, self.save_path)  # اتمیک — نیمه‌نوشته ممکن نیست
            return True
        except OSError as exc:
            log.error("ذخیره‌سازی ناموفق بود: %s", exc)
            return False

    def reset(self):
        """بازگرداندن به تنظیمات کارخانه‌ای (DEFAULT_SAVE)."""
        ok = self.save(copy.deepcopy(DEFAULT_SAVE))
        if ok:
            log.info("ذخیره‌سازی به حالت کارخانه بازنشانی شد")
        return ok

    # ---------------- اقتصاد ----------------
    def get_coins(self):
        """موجودی سکه بازیکن."""
        return int(self.load()[SAVE_KEY_PLAYER][SAVE_KEY_COINS])

    def add_coins(self, amount):
        """افزودن/کم‌کردن سکه (خرج) — موجودی هرگز منفی نمی‌شود؛ مانده جدید برمی‌گردد."""
        data = self.load()
        balance = int(data[SAVE_KEY_PLAYER][SAVE_KEY_COINS]) + int(amount)
        data[SAVE_KEY_PLAYER][SAVE_KEY_COINS] = max(0, balance)
        self.save(data)
        return data[SAVE_KEY_PLAYER][SAVE_KEY_COINS]

    # ---------------- پیشرفت مرحله ----------------
    def get_current_level(self):
        """مرحله‌ای که بازیکن باید در آن بازی کند (ادامه بازی)."""
        return max(1, int(self.load()[SAVE_KEY_PLAYER][SAVE_KEY_CURRENT_LEVEL]))

    def set_current_level(self, level):
        """ثبت مرحله جاری + به‌روزرسانی highest_level."""
        data = self.load()
        level = max(1, int(level))
        data[SAVE_KEY_PLAYER][SAVE_KEY_CURRENT_LEVEL] = level
        if level > int(data[SAVE_KEY_PLAYER][SAVE_KEY_HIGHEST_LEVEL]):
            data[SAVE_KEY_PLAYER][SAVE_KEY_HIGHEST_LEVEL] = level
        self.save(data)

    def get_level_stars(self, level):
        """بهترین ستاره ثبت‌شده یک مرحله (۰ = هنوز کامل نشده)."""
        stars = self.load()[SAVE_KEY_PROGRESS][SAVE_KEY_LEVEL_STARS]
        return int(stars.get(str(int(level)), 0))

    def set_level_stars(self, level, stars):
        """ثبت ستاره مرحله با «محافظت از بهترین رکورد» (هشدار ۵ سند فاز ۲).

        اگر عملکرد جدید ضعیف‌تر باشد، رکورد قبلی دست‌نخورده می‌ماند.
        Returns:
            int — بهترین ستاره پس از ثبت (برای تصمیم پاداش سکه‌ای).
        """
        data = self.load()
        stars_map = data[SAVE_KEY_PROGRESS][SAVE_KEY_LEVEL_STARS]
        key = str(int(level))
        best = max(int(stars_map.get(key, 0)), max(0, min(3, int(stars))))
        stars_map[key] = best
        total = sum(int(v) for v in stars_map.values())
        data[SAVE_KEY_PLAYER][SAVE_KEY_TOTAL_STARS] = total
        self.save(data)
        return best

    def get_best_score(self, level):
        """بهترین امتیاز ثبت‌شده یک مرحله."""
        scores = self.load()[SAVE_KEY_PROGRESS][SAVE_KEY_BEST_SCORES]
        return int(scores.get(str(int(level)), 0))

    def update_best_score(self, level, score):
        """ثبت امتیاز مرحله اگر بهتر از رکورد قبلی بود؛ True = رکورد جدید."""
        data = self.load()
        scores = data[SAVE_KEY_PROGRESS][SAVE_KEY_BEST_SCORES]
        key = str(int(level))
        old = int(scores.get(key, 0))
        if int(score) > old:
            scores[key] = int(score)
            self.save(data)
            return True
        return False

    def get_total_stars(self):
        """مجموع ستاره‌های همه مراحل."""
        return int(self.load()[SAVE_KEY_PLAYER][SAVE_KEY_TOTAL_STARS])

    def get_extra_lives(self):
        """جان‌های ذخیره‌شده (از صندوق جایزه/استریک روزانه)."""
        return int(self.load()[SAVE_KEY_PLAYER].get(SAVE_KEY_EXTRA_LIVES, 0))

    def set_extra_lives(self, count):
        """تنظیم مستقیم جان‌های ذخیره‌شده (هرگز منفی نمی‌شود)."""
        data = self.load()
        data[SAVE_KEY_PLAYER][SAVE_KEY_EXTRA_LIVES] = max(0, int(count))
        self.save(data)

    # ---------------- روزانه و چالش ----------------
    def get_daily(self):
        """بلوک کامل داده‌های روزانه (ورود + چالش)."""
        return copy.deepcopy(self.load()[SAVE_KEY_DAILY])

    def update_daily(self, durable=True, **fields):
        """به‌روزرسانی جزئی بلوک روزانه (فقط کلیدهای داده‌شده)."""
        data = self.load()
        for key, value in fields.items():
            if key in data[SAVE_KEY_DAILY]:
                data[SAVE_KEY_DAILY][key] = value
        self.save(data, durable=durable)

    # ---------------- صندوق جایزه ----------------
    def get_last_box_level(self):
        """آخرین مرحله‌ای که صندوق برایش باز شده (قاعده هر ۵ مرحله)."""
        return int(self.load()[SAVE_KEY_REWARDS][SAVE_KEY_LAST_BOX_LEVEL])

    def mark_box_given(self, level):
        """ثبت باز شدن صندوق برای یک مرحله + شمارنده کل صندوق‌ها."""
        data = self.load()
        data[SAVE_KEY_REWARDS][SAVE_KEY_LAST_BOX_LEVEL] = int(level)
        data[SAVE_KEY_REWARDS][SAVE_KEY_BOXES_OPENED] = \
            int(data[SAVE_KEY_REWARDS][SAVE_KEY_BOXES_OPENED]) + 1
        self.save(data)

    # ---------------- اسکین‌ها ----------------
    def get_owned_skins(self):
        """شناسه اسکین‌های در اختیار بازیکن."""
        return list(self.load()[SAVE_KEY_SKINS][SAVE_KEY_OWNED_SKINS])

    def add_owned_skin(self, skin_id):
        """افزودن اسکین به دارایی‌ها — اگر تکراری بود False برمی‌گردد."""
        data = self.load()
        owned = data[SAVE_KEY_SKINS][SAVE_KEY_OWNED_SKINS]
        if skin_id in owned:
            return False
        owned.append(skin_id)
        self.save(data)
        return True

    # ---------------- تنظیمات ----------------
    def get_settings(self):
        """تنظیمات کامل کاربر (صدا/لرزش/کوررنگی/زبان)."""
        return copy.deepcopy(self.load()[SAVE_KEY_SETTINGS])

    def update_setting(self, key, value):
        """تغییر یک تنظیم — بلافاصله ذخیره می‌شود (هشدار ۷ سند فاز ۳)."""
        data = self.load()
        data[SAVE_KEY_SETTINGS][key] = value
        self.save(data)

    # ---------------- لیدربورد (آماده فاز ۳) ----------------
    def add_score_entry(self, score, level, when=None):
        """ثبت امتیاز در لیدربورد محلی + نگهداری فقط برترین‌ها (سقف ۵۰)."""
        data = self.load()
        board = data[SAVE_KEY_LEADERBOARD]
        board.append({
            "score": int(score),
            "level": int(level),
            "date": when or date.today().isoformat(),
        })
        board.sort(key=lambda entry: entry["score"], reverse=True)
        data[SAVE_KEY_LEADERBOARD] = board[:LEADERBOARD_KEEP_ENTRIES]
        self.save(data)

    def get_top_scores(self, limit=10):
        """۱۰ (یا N) امتیاز برتر لیدربورد محلی."""
        board = self.load()[SAVE_KEY_LEADERBOARD]
        return sorted(board, key=lambda x: x["score"], reverse=True)[:limit]


# ================= API ماژولی — قرارداد سند فاز ۲ =================
# توابع روی نمونه پیش‌فرض کار می‌کنند (مسیر: get_storage_path()) تا
# مصرف‌کننده‌ها (progression/gameplay) یک‌خطی و خوانا بمانند.

_default_manager = None


def get_default_manager():
    """نمونه پیش‌فرض StorageManager — برای توابع ماژولی."""
    global _default_manager
    if _default_manager is None:
        _default_manager = StorageManager()
    return _default_manager


def set_default_manager(manager):
    """تزریق نمونه دلخواه (اندروید/تست) — کل توابع ماژولی همان را می‌خوانند."""
    global _default_manager
    _default_manager = manager


def load_data():
    """بارگذاری داده‌ها با مدیریت خطا و مقادیر پیش‌فرض (سند فاز ۲)."""
    return get_default_manager().load()


def save_data(data):
    """ذخیره اتمیک داده‌ها (نوشتن در فایل موقت، سپس جایگزینی) — سند فاز ۲."""
    return get_default_manager().save(data)


def get_player_coins():
    return get_default_manager().get_coins()


def add_coins(amount):
    return get_default_manager().add_coins(amount)


def get_current_level():
    return get_default_manager().get_current_level()


def set_current_level(level):
    return get_default_manager().set_current_level(level)


def get_level_stars(level):
    return get_default_manager().get_level_stars(level)


def set_level_stars(level, stars):
    return get_default_manager().set_level_stars(level, stars)


def get_best_score(level):
    return get_default_manager().get_best_score(level)


def update_best_score(level, score):
    return get_default_manager().update_best_score(level, score)


def get_total_stars():
    return get_default_manager().get_total_stars()


def get_extra_lives():
    return get_default_manager().get_extra_lives()


def set_extra_lives(count):
    return get_default_manager().set_extra_lives(count)


def get_settings():
    return get_default_manager().get_settings()


def update_setting(key, value):
    return get_default_manager().update_setting(key, value)


def get_owned_skins():
    """شناسه اسکین‌های در اختیار بازیکن (API ماژولی — فاز ۳ فروشگاه)."""
    return get_default_manager().get_owned_skins()


def add_owned_skin(skin_id):
    """افزودن اسکین به دارایی‌ها (API ماژولی — فاز ۳ فروشگاه)."""
    return get_default_manager().add_owned_skin(skin_id)


def add_score_entry(score, level):
    """ثبت رکورد در لیدربورد محلی (API ماژولی — فاز ۳ GameManager)."""
    return get_default_manager().add_score_entry(score, level)


def get_top_scores(limit=10):
    """۱۰ رکورد برتر لیدربورد محلی (API ماژولی — فاز ۳)."""
    return get_default_manager().get_top_scores(limit)
