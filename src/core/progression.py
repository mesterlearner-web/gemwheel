# -*- coding: utf-8 -*-
"""سیستم‌های پیشرفت بازی — ستاره‌دهی، صندوق جایزه، ورود روزانه، چالش روزانه.

همه توابع «خالص و مستقل از UI» هستند (هشدار ۸ سند فاز ۲): منطق این‌جاست،
نمایش در screens/widgets. تنها وابستگی بیرونی، storage است که به‌صورت
پارامتر تزریق می‌شود (قابل تست با نمونه ایزوله).

پوشش سند فاز ۲:
    وظیفه ۴ — calculate_stars: ۳ ستاره بدون خطا + زمان هدف؛ ۲ ستاره حداکثر
              ۱ خطا و زمان ≤ ۱.۵×هدف؛ در غیر این صورت ۱ ستاره.
    وظیفه ۵ — صندوق هر ۵ مرحله با انتخاب وزنی؛ اسکین تکراری نمی‌آید؛
              اگر همه اسکین‌ها داشته باشد، سکه جایگزین می‌شود.
    وظیفه ۶ — ورود روزانه با استریک ۷ روزه؛ از دست دادن یک روز = ریست استریک.
    وظیفه ۷ — چالش روزانه با چرخش بر اساس روز و پیشرفت زنده از دل گیم‌پلی.
"""

import logging
import random
from datetime import date, timedelta

from src.constants import (
    DAILY_CHALLENGES, DAILY_LOGIN_REWARDS, REWARD_BOX_ITEMS,
    REWARD_BOX_SKIN_FALLBACK_COINS, SKIN_IDS,
)
from src.storage import get_default_manager

log = logging.getLogger(__name__)


def _storage(storage=None):
    """نمونه ذخیره‌سازی فعال — پارامتر تزریقی یا نمونه پیش‌فرض."""
    return storage if storage is not None else get_default_manager()


# ================================================================
# وظیفه ۴ — سیستم ستاره‌دهی
# ================================================================
def calculate_stars(level_config, lives_remaining, time_taken, mistakes):
    """محاسبه ستاره مرحله بر اساس معیارهای سند فاز ۲ (وظیفه ۴).

    معیارها:
        ۳ ستاره: بدون خطا و زمان ≤ target_time
        ۲ ستاره: حداکثر ۱ خطا و زمان ≤ ۱.۵ برابر target_time
        ۱ ستاره: اتمام مرحله با هر شرایطی دیگر

    Args:
        level_config: خروجی difficulty.get_level_config (نیازمند target_time)
        lives_remaining: جان باقی‌مانده (فقط برای گزارش — معیار واقعی «خطا»ست)
        time_taken: زمان صرف‌شده (ثانیه)
        mistakes: تعداد شلیک‌های خطا (رنگ اشتباه/فضای خالی)

    Returns:
        int — ۱ تا ۳
    """
    target_time = float(level_config.get("target_time", 30.0))
    mistakes = max(0, int(mistakes))

    if mistakes == 0 and time_taken <= target_time:
        return 3
    if mistakes <= 1 and time_taken <= target_time * 1.5:
        return 2
    return 1


# ================================================================
# وظیفه ۵ — صندوق جایزه تصادفی
# ================================================================
def should_give_reward_box(current_level, last_box_level):
    """آیا عبور از این مرحله صندوق دارد؟ — هر ۵ مرحله یک صندوق (سند فاز ۲).

    مقایسه «دوره ۵تایی»: عبور از مرز (مثلاً مرحله ۵ با last=۰) صندوق می‌دهد؛
    مراحل میانی همان دوره (۶ تا ۹ با last=۵) صندوق نمی‌دهند.
    """
    return (int(current_level) // 5) > (int(last_box_level) // 5)


def pick_weighted_reward(items=None):
    """انتخاب وزنی یک جایزه از فهرست آیتم‌ها — دقیقاً طبق شبه‌کد سند فاز ۲."""
    rewards = list(items if items is not None else REWARD_BOX_ITEMS)
    total = sum(int(r["weight"]) for r in rewards)
    r = random.uniform(0, total)
    upto = 0.0
    for reward in rewards:
        upto += int(reward["weight"])
        if upto >= r:
            return dict(reward)
    return dict(rewards[0])


def open_reward_box(storage=None):
    """باز کردن صندوق: انتخاب وزنی + اعمال آنی بر ذخیره‌سازی (سند فاز ۲).

    قواعد ویژه:
        * اسکین: فقط از اسکین‌های «دارا نشده»؛ اگر همه داشته باشد → سکه
          جایگزین (REWARD_BOX_SKIN_FALLBACK_COINS) تا ارزش اسکین حفظ شود.
        * اعمال آنی است (سکه/جان/اسکین بلافاصله در storage ثبت می‌شود) —
          نمایش بصری پاپ‌آپ کار UI فاز ۳ است.
    """
    storage = _storage(storage)
    reward = pick_weighted_reward()

    if reward["type"] == "skin":
        owned = set(storage.get_owned_skins())
        unowned = [skin for skin in SKIN_IDS if skin not in owned]
        if unowned:
            skin_id = random.choice(unowned)
            storage.add_owned_skin(skin_id)
            return {"type": "skin", "amount": 1, "skin_id": skin_id}
        # همه اسکین‌ها دارند → سکه جایگزین (هشدار سند: ارزش اسکین حفظ شود)
        reward = {"type": "coins", "amount": REWARD_BOX_SKIN_FALLBACK_COINS}

    if reward["type"] == "coins":
        storage.add_coins(int(reward["amount"]))
    elif reward["type"] == "extra_life":
        storage.set_extra_lives(storage.get_extra_lives() + int(reward["amount"]))

    return dict(reward)


def grant_reward_box(storage=None, level=None):
    """چرخه کامل صندوق: بررسی شایستگی → باز کردن → ثبت (تک‌خطی برای gameplay)."""
    storage = _storage(storage)
    if level is None:
        level = storage.get_current_level()
    if not should_give_reward_box(level, storage.get_last_box_level()):
        return None
    reward = open_reward_box(storage)
    storage.mark_box_given(level)
    log.info("صندوق جایزه مرحله %s باز شد: %s", level, reward)
    return reward


# ================================================================
# وظیفه ۶ — جایزه ورود روزانه (استریک ۷ روزه)
# ================================================================
def check_daily_login(storage=None, today=None):
    """بررسی ورود روزانه و اعطای جایزه — طبق شبه‌کد سند فاز ۲ (وظیفه ۶).

    قواعد:
        * جایزه امروز قبلاً گرفته شده → None (بدون تکرار).
        * فاصله دقیقاً یک روز → استریک +۱؛ فاصله بیشتر → ریست به روز ۱.
        * روز هفتم استریک جایزه ویژه دارد (سکه ۳۰۰ + جان اضافی)؛ روز هشتم
          متوالی چرخه از روز ۱ شروع می‌شود.

    Returns:
        dict جایزه ({"coins": ..., "extra_life": ?, "streak": n}) یا None.
    """
    storage = _storage(storage)
    today = today or date.today()
    daily = storage.get_daily()

    if daily["last_login_date"] == today.isoformat():
        return None  # امروز قبلاً جایزه گرفته

    # --- محاسبه استریک ---
    streak = 1
    if daily["last_login_date"]:
        try:
            last_date = date.fromisoformat(daily["last_login_date"])
            if (today - last_date).days == 1:
                streak = int(daily["login_streak"]) + 1
        except ValueError:
            log.warning("تاریخ ورود نامعتبر در ذخیره — استریک ریست می‌شود")

    # چرخه هفت‌روزه: بعد از روز ۷ دوباره روز ۱. (قبلاً سقف ثابت بود: از روز ۸
    # به بعد هر روز جایزه ویژه روز ۷ — ۳۰۰ سکه + یک جان — برای همیشه تکرار
    # می‌شد و اقتصاد بازی را از بین می‌برد.)
    if streak > 7:
        streak = 1
    streak = max(1, streak)
    reward = dict(DAILY_LOGIN_REWARDS[streak])
    reward["streak"] = streak

    # --- اعمال آنی ---
    if "coins" in reward:
        storage.add_coins(int(reward["coins"]))
    if "extra_life" in reward:
        storage.set_extra_lives(storage.get_extra_lives() + int(reward["extra_life"]))
    storage.update_daily(
        last_login_date=today.isoformat(),
        login_streak=streak,
    )
    log.info("جایزه ورود روزانه — استریک روز %s: %s", streak, reward)
    return reward


def yesterday_iso(today=None):
    """تاریخ دیروز (iso) — ابزار تست استریک روزانه."""
    return ((today or date.today()) - timedelta(days=1)).isoformat()


# ================================================================
# وظیفه ۷ — چالش روزانه
# ================================================================
def get_today_challenge(today=None):
    """چالش امروز — بر اساس شماره روز سال می‌چرخد (سند فاز ۲)."""
    today = today or date.today()
    index = today.toordinal() % len(DAILY_CHALLENGES)
    return dict(DAILY_CHALLENGES[index])


def check_daily_challenge(storage=None, today=None):
    """وضعیت چالش امروز + چرخش خودکار با تغییر روز (سند فاز ۲ — وظیفه ۷).

    اگر روز عوض شده باشد، پیشرفت و وضعیت تکمیل برای چالش جدید صفر می‌شود.
    """
    storage = _storage(storage)
    today = today or date.today()
    today_iso = today.isoformat()
    challenge = get_today_challenge(today)
    daily = storage.get_daily()

    if daily["daily_challenge_date"] != today_iso:
        # روز جدید → چالش تازه
        storage.update_daily(
            daily_challenge_date=today_iso,
            daily_challenge_id=challenge["id"],
            daily_challenge_completed=False,
            daily_challenge_progress=0,
        )
        daily = storage.get_daily()

    return {
        "id": challenge["id"],
        "title": challenge["title"],
        "progress": int(daily["daily_challenge_progress"]),
        "target": int(challenge["target"]),
        "completed": bool(daily["daily_challenge_completed"]),
        "reward": int(challenge["reward"]),
    }


def update_daily_challenge_progress(storage=None, event_type=None, value=1,
                                    today=None):
    """به‌روزرسانی زنده پیشرفت چالش از دل گیم‌پلی (سند فاز ۲ — وظیفه ۷).

    رویدادهای پشتیبانی‌شده (mapping در DAILY_CHALLENGES[*]["type"]):
        gem_total         هر جواهر شکسته‌شده (+value)
        gem_streak        بهترین زنجیره شکستن پشت سر هم (progress = max)
        level_no_mistake  اتمام مرحله بدون خطا (+value)
        level_three_star  اتمام مرحله با ۳ ستاره (+value)

    پس از تکمیل، جایزه «خودکار و فقط یک‌بار» پرداخت می‌شود.

    Returns:
        dict وضعیت کامل چالش با کلید اضافی:
            applied        — آیا این رویداد به چالش امروز مرتبط و اعمال شد؟
            reward_granted — فقط در لحظه تکمیل (پاداش یک‌بارمصرف)
    """
    storage = _storage(storage)
    status = check_daily_challenge(storage, today=today)
    challenge = get_today_challenge(today)
    if challenge["id"] != status["id"]:  # ایمنی: ناهماهنگی نادر روز/چالش
        return status
    status["applied"] = False
    if status["completed"]:
        return status  # تکرار رویداد پس از تکمیل → بدون پاداش دوباره
    if challenge["type"] != event_type:
        return status  # رویداد نامرتبط با چالش امروز

    value = max(0, int(value))
    if challenge["type"] == "gem_streak":
        progress = max(status["progress"], value)  # زنجیره = بهترین رکورد روز
    else:
        progress = status["progress"] + value
    progress = min(progress, int(challenge["target"]))

    # پیشرفت زنده چالش با هر شکستن جواهر نوشته می‌شود → بدون fsync تا فریم
    # بازی روی حافظه فلش کند نپرد (نوشتن همچنان اتمیک است)
    storage.update_daily(durable=False, daily_challenge_progress=progress)
    status["progress"] = progress
    status["applied"] = True

    # --- تکمیل خودکار + جایزه یک‌بار مصرف ---
    if progress >= int(challenge["target"]):
        storage.update_daily(daily_challenge_completed=True)
        storage.add_coins(int(challenge["reward"]))
        status["completed"] = True
        status["reward_granted"] = int(challenge["reward"])
        log.info("چالش روزانه کامل شد: %s (+%s سکه)", challenge["title"],
                 challenge["reward"])
    return status


def apply_level_challenge_events(storage=None, mistakes=0, stars=1,
                                 today=None):
    """رویدادهای چالشِ «اتمام مرحله» — تک‌خطی برای gameplay (فاز ۲).

    رویدادهای جواهری (gem_total/gem_streak) «زنده» در دل شلیک‌ها
    به‌روزرسانی می‌شوند و این‌جا نیستند؛ این‌جا فقط رویدادهای سطح مرحله:
        level_no_mistake  اگر mistakes == 0
        level_three_star  اگر stars == 3

    Returns:
        list — وضعیت چالش‌های «اعمال‌شده»؛ عضو دارای reward_granted یعنی
        همین حالا کامل شد (Toast/UI).
    """
    storage = _storage(storage)
    results = []
    if mistakes <= 0:
        results.append(update_daily_challenge_progress(
            storage, "level_no_mistake", 1, today=today))
    if stars >= 3:
        results.append(update_daily_challenge_progress(
            storage, "level_three_star", 1, today=today))
    return [r for r in results if r is not None and r.get("applied")]
