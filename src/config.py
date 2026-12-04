# -*- coding: utf-8 -*-
"""تنظیمات کلی بازی — مسیرها، ابعاد پنجره و مقادیر پیش‌فرض.

قرارداد معماری:
    فقط مقادیر «تنظیمیِ زیرساختی» در این فایل قرار می‌گیرند؛
    مقادیر گیم‌پلی (سرعت، امتیاز، رنگ‌ها) در constants.py است و
    رشته‌های متنی فارسی در strings_fa.py متمرکز شده‌اند.
"""

import os

# ---------------- مسیرهای پروژه ----------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(BASE_DIR, "src")

ASSETS_DIR = os.path.join(BASE_DIR, "assets")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")
IMAGES_DIR = os.path.join(ASSETS_DIR, "images")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")
ATLAS_DIR = os.path.join(ASSETS_DIR, "atlas")

SFX_DIR = os.path.join(SOUNDS_DIR, "sfx")
MUSIC_DIR = os.path.join(SOUNDS_DIR, "music")

# فاز ۴ — Atlas ذرات (وظیفه ۴الف سند): یک بافت مشترک → حداقل Draw State
ATLAS_FILE = os.path.join(ATLAS_DIR, "game.atlas")
ATLAS_PARTICLE_KEY = "particle_soft"          # کلید بافت ذره داخل Atlas
PARTICLE_SOFT_PNG = os.path.join(IMAGES_DIR, "particles", "particle_soft.png")

DOCS_DIR = os.path.join(BASE_DIR, "docs")
DATA_DIR = os.path.join(BASE_DIR, "data")

# فونت فارسی — ثبت در main.py و استفاده در همه Labelها (از فاز ۱: HUD)
FONT_NAME = "Vazirmatn"
FONT_PATH = os.path.join(FONTS_DIR, "Vazirmatn-Regular.ttf")
# فاز ۴: فونت Bold برای تیترها (fn_bold — mainGW یادداشت ۴ فاز ۳)
FONT_BOLD_PATH = os.path.join(FONTS_DIR, "Vazirmatn-Bold.ttf")

# ---------------- ذخیره‌سازی ----------------
# ⚠ هشدار امنیتی: روی اندروید، مسیر ذخیره‌سازی واقعی باید از
#    App.get_running_app().user_data_dir خوانده شود (پیاده‌سازی در storage.py — فاز ۲).
#    مسیر data/ پروژه فقط برای اجرای دسکتاپ و تست است.
SAVE_FILE_NAME = "save.json"
SAVE_TMP_SUFFIX = ".tmp"          # ذخیره اتمیک: اول tmp، سپس os.replace
SAVE_SCHEMA_VERSION = 2           # نسخه‌بندی سند فاز ۲ (برای migration آینده)

# ---------------- پنجره / نمایش ----------------
WINDOW_WIDTH = 540            # پنجره دسکتاپ — عمودی ۹:۱۶ (۳۶۰×۶۴۰ مرجع طراحی × ۱.۵)
WINDOW_HEIGHT = 960
WINDOW_CLEAR_COLOR = (0.42, 0.65, 0.90, 1.0)   # آبی آسمانی — هماهنگ با طرح مفهومی
TARGET_FPS = 60               # هدف عملکرد روی گوشی میان‌رده

# ---------------- تنظیمات پیش‌فرض کاربر ----------------
DEFAULT_SETTINGS = {
    "sound": True,            # صدای بازی
    "music": True,            # موسیقی پس‌زمینه (فاز ۴)
    "vibration": True,        # بازخورد لمسی
    "colorblind_mode": False, # حالت کوررنگی (اشکال روی جواهرات)
    "language": "fa",         # فعلاً فقط فارسی
}

# ---------------- کلیدهای فایل ذخیره‌سازی (ساختار سند فاز ۲ — نسخه ۲) ----------------
# هر جا کلیدی لازم شد از این ثابت‌ها استفاده شود تا تایپو در JSON رخ ندهد.
SAVE_KEY_VERSION = "version"

SAVE_KEY_PLAYER = "player"
SAVE_KEY_COINS = "coins"                  # player.coins
SAVE_KEY_CURRENT_LEVEL = "current_level"  # player.current_level
SAVE_KEY_HIGHEST_LEVEL = "highest_level"  # player.highest_level
SAVE_KEY_TOTAL_STARS = "total_stars"      # player.total_stars
SAVE_KEY_EXTRA_LIVES = "extra_lives"      # player.extra_lives (جان ذخیره‌شده صندوق)

SAVE_KEY_PROGRESS = "progress"
SAVE_KEY_LEVEL_STARS = "level_stars"      # progress.level_stars {"1": 3, ...}
SAVE_KEY_BEST_SCORES = "best_scores"      # progress.best_scores {"1": 150, ...}
SAVE_KEY_STARS = "stars"                  # مستعار فاز ۰ (فقط migration v1→v2)
SAVE_KEY_BEST_STAGE = "best_stage"        # مستعار فاز ۰ (فقط migration v1→v2)

SAVE_KEY_DAILY = "daily"
SAVE_KEY_LAST_LOGIN = "last_login_date"   # daily.last_login_date
SAVE_KEY_LOGIN_STREAK = "login_streak"    # daily.login_streak
SAVE_KEY_CHALLENGE_COMPLETED = "daily_challenge_completed"
SAVE_KEY_CHALLENGE_PROGRESS = "daily_challenge_progress"
SAVE_KEY_CHALLENGE_DATE = "daily_challenge_date"   # برای چرخش چالش روزانه
SAVE_KEY_CHALLENGE_ID = "daily_challenge_id"       # شناسه چالش جاری

SAVE_KEY_REWARDS = "rewards"
SAVE_KEY_BOXES_OPENED = "boxes_opened"    # rewards.boxes_opened
SAVE_KEY_LAST_BOX_LEVEL = "last_box_level"  # rewards.last_box_level

SAVE_KEY_SKINS = "skins"
SAVE_KEY_OWNED_SKINS = "owned"            # skins.owned (سند فاز ۲)
SAVE_KEY_EQUIPPED_ARROW = "equipped_arrow"
SAVE_KEY_EQUIPPED_WHEEL = "equipped_wheel"
SAVE_KEY_OWNED_SKINS_V1 = "owned_skins"   # مستعار فاز ۰ (فقط migration v1→v2)
SAVE_KEY_EQUIPPED_SKIN_V1 = "equipped_skin"

SAVE_KEY_SETTINGS = "settings"
SAVE_KEY_LEADERBOARD = "leaderboard"      # آرایه مستقل — فاز ۳ از آن استفاده می‌کند

# کلیدهای تنظیمات کاربر (سند فاز ۲ + فاز ۴: موسیقی)
SETTING_SOUND = "sound_enabled"
SETTING_MUSIC = "music_enabled"
SETTING_VIBRATION = "vibration_enabled"
SETTING_COLORBLIND = "colorblind_mode"
SETTING_LANGUAGE = "language"

LEADERBOARD_MAX_ENTRIES = 10   # لیدربورد محلی — ۱۰ امتیاز برتر (نمایش)
LEADERBOARD_KEEP_ENTRIES = 50  # سقف نگهداری رکورد در فایل (سند فاز ۳)
