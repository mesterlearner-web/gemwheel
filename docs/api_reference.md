# 📚 مرجع API داخلی — چرخ جواهرات

نسخه: 0.2.0 (فاز ۱) — این سند هم‌گام با کد به‌روزرسانی می‌شود.
علامت‌ها: ✅ پیاده‌سازی کامل | 🏗️ اسکلت (پیاده‌سازی در فاز آینده ذکرشده)

نکته قراردادی فاز ۱: نام‌های کلاس‌های هسته به API سند فاز ۱ تغییر کرده
(current_angle/rotation_speed/num_slots، base_angle، is_flying و ...) و
نام‌های فاز ۰ به‌صورت property مستعار حفظ شده‌اند تا هیچ قراردادی بشکند.

---

## src/config.py ✅

| نماد | نوع | شرح |
|---|---|---|
| `BASE_DIR, ASSETS_DIR, FONTS_DIR, IMAGES_DIR, SFX_DIR, MUSIC_DIR, ATLAS_DIR, DATA_DIR` | str | مسیرهای مطلق پروژه |
| `FONT_PATH` | str | مسیر فونت فارسی Vazirmatn |
| `WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_CLEAR_COLOR, TARGET_FPS` | — | نمایش عمودی ۳۶۰×۶۴۰ |
| `DEFAULT_SETTINGS` | dict | پیش‌فرض صدا/لرزش/کوررنگی/زبان |
| `SAVE_KEY_*`, `LEADERBOARD_MAX_ENTRIES` | str/int | کلیدهای قراردادی save.json |

## src/constants.py ✅

| نماد | شرح |
|---|---|
| `GEM_COLORS` | ۸ رنگ جواهر (hex + rgb01 + نام فارسی) |
| `GEM_COLOR_ORDER` | ترتیب ثابت پیمایش رنگ‌ها |
| `COLORBLIND_SHAPES` | نگاشت رنگ → شکل کوررنگی |
| `DEFAULT_LIVES` | ۳ جان هر مرحله |
| `BASE_ROTATION_SPEED / SPEED_INCREMENT_PER_LEVEL / MAX_ROTATION_SPEED` | ۶۰ / +۱۰ / (رزرو فاز ۲) °s — فرمول سند فاز ۱ |
| `BASE_GEMS / MAX_GEMS / BASE_NUM_GEMS / MAX_NUM_GEMS / BASE_COLORS_COUNT / MAX_COLORS_COUNT` | ۴/۸ (مستعار) / ۴/۸ |
| `COLLISION_TOLERANCE / MIN_TOLERANCE / TOLERANCE_MARGIN_DEG / HIT_ANGLE_DEG` | ۵° و کف ۳° (مستعار فاز ۰) و ۲۷۰° |
| `ARROW_SPEED / ARROW_SHOOT_COOLDOWN` | ۱۰۰۰ px/s (سند فاز ۱) / رزرو فاز ۴ |
| `REVERSAL_*` | شروع مرحله ۴، بازه ۱۰→۴s، هشدار ۱.۵s |
| `GEM_BASE_SCORE, COMBO_*, STAGE_CLEAR_BONUS, REMAINING_LIFE_BONUS` | اقتصاد امتیاز |
| `CHEST_*, DAILY_REWARD_COINS` | اقتصاد سکه |

## src/core/difficulty.py ✅

```python
get_level_config(level: int) -> dict
```
فرمول سند فاز ۱: `num_gems = min(4+L//3, 8)`، `rotation_speed = 60+10L`،
`tolerance = max(5−0.2L, 3)`. کلیدهای فاز ۲ (num_colors، reversal_*) و
مستعارهای فاز ۰ (`speed_dps`، `tolerance_deg`) حفظ شده‌اند. تابع خالص و تست‌شده.

## src/utils/text_utils.py ✅ (فاز ۱)

```python
shape_fa(text) -> str   # شکل‌دهی + RTL با arabic-reshaper/bidi — fallback امن
fa_num(value) -> str    # ارقام لاتین → ارقام فارسی
```

## src/utils/math_utils.py ✅

```python
normalize_angle(angle_deg) -> float        # نرمال به [0,360)
angular_difference(a_deg, b_deg) -> float  # فاصله [0,180]
angle_difference(a_deg, b_deg) -> float    # نام سند فاز ۱ (مستعار)
atan2_deg(dy, dx) -> float                 # atan2 بر حسب درجه
polar_to_cartesian(center, radius, angle_deg) -> (x, y)  # موقعیت روی چرخ
```

## src/utils/color_utils.py ✅

```python
hex_to_rgb01(hex_color) -> tuple
get_gem_rgb01(color_name) -> tuple
get_gem_hex(color_name) -> str
get_colorblind_shape(color_name) -> str
```

## src/utils/logger.py ✅

```python
get_logger(name) -> logging.Logger    # سطح از GEMWHEEL_LOGLEVEL (پیش‌فرض INFO)
```

## src/game_manager.py ✅ (فاز ۱ — پیشرفت/ذخیره در فاز ۲)

```python
class GameState:      MENU | PLAYING | PAUSED | WIN | LOSE | SHOP | SETTINGS | STORY | LEADERBOARD
EVENT_STATE_CHANGED | EVENT_GEM_BROKEN | EVENT_LIFE_LOST | EVENT_LEVEL_WON |
EVENT_LEVEL_LOST | EVENT_REVERSAL_WARNING | EVENT_CHEST_OPENED | EVENT_DAILY_REWARD

class GameManager:
    subscribe(callback) / unsubscribe(callback) / publish(event, data)   ✅
    change_state(new_state)        ✅ اعتبارسنجی + EVENT_STATE_CHANGED
    start_game(level=1)            ✅ مقداردهی جان/امتیاز/مرحله
    reset_level()                  ✅ ریست جان/امتیاز
    next_level()                   ✅ نسخه ساده (صندوق + داستان: فاز ۲)
    pause_game() / resume_game()   ✅
    exit_game()                    ✅ نسخه ساده (ذخیره: فاز ۲)
```

نکته فاز ۱: GameplayScreen وضعیت گیم‌پلی (امتیاز/جان/مرحله) را طبق سند فاز ۱
محلی نگه می‌دارد و GameManager برای وضعیت‌ماشین + انتشار رویداد مصرف می‌شود؛
ادغام کامل فیلدها در فاز ۲/۳ انجام می‌شود.

## src/core/wheel.py ✅ (API سند فاز ۱)

```python
class Wheel(center, radius, rotation_speed=60, num_slots=8, direction=1):
    center, radius, rotation_speed, rotation_direction, current_angle, num_slots, gems
    update(dt)            ✅ چرخش dt-محور + نرمال‌سازی ۰..۳۶۰
    add_gem(gem) / remove_gem(gem) / active_gems()   ✅
    world_angle_of(gem)   ✅ زاویه پایه + زاویه چرخ
    get_gem_at_angle(angle) ✅ نزدیک‌ترین جواهر فعال داخل قوس بخش (۱۸۰/N)
    reverse_direction()   ✅ آماده فاز ۲ (هشدار در سطح gameplay)
    is_empty()            ✅ شرط برد
    # مستعارهای فاز ۰: angle / speed_dps / segments / direction (property)
```

## src/core/gem.py ✅ (API سند فاز ۱ + رندر placeholder)

```python
class Gem(color_name, base_angle, slot_index=0):
    color_name, base_angle, slot_index, gem_shape, broken
    color / local_angle_deg / is_active / is_broken   propertyهای مستعار
    get_current_angle(wheel_angle)  ✅ (base_angle + wheel_angle) % 360
    shatter() / break_gem()         ✅ نام سند فاز ۱ / نام فاز ۰
    draw(canvas, center, radius, size)   ✅ دستورات رسم یک‌بار ساخته می‌شوند
    update_display(wheel_angle, center, radius)  ✅ به‌روزرسانی فقط خصوصیت‌ها
    clear_from_canvas(canvas) / reset_display()  ✅
```

نکته: kivy.graphics در draw() «تنبل» import می‌شود؛ هسته بدون Kivy تست‌پذیر است.
رندر اسکین‌دار واقعی در فاز ۳ به widgets/gem_widget.py منتقل می‌شود.

## src/core/arrow.py ✅ (API سند فاز ۱)

```python
class Arrow(start_position, color_name, speed=1000, target_y=0):
    start_position, position, color_name, speed, is_flying, target_y, angle=270
    color / state / position_y      propertyهای مستعار فاز ۰
    assign_color(color_name)        ✅ (قرارداد فاز ۰)
    shoot()                         ✅ فقط وقتی idle
    update(dt)                      ✅ حرکت با dt + کلَمپ روی target_y
    reset()                         ✅ بازگشت فوری به پایه
    has_reached_wheel()             ✅
    set_random_color(gems)          ✅ تصادفی از جواهرات فعال باقی‌مانده
```

## src/core/collision.py ✅ (قلب فاز ۱ — دو لایه API)

```python
HIT_MATCH | HIT_WRONG_COLOR | HIT_DEAD_ZONE | HIT_NO_HIT
nearest_gem(arrow_angle, gems, wheel_angle) -> (gem, gap)   ✅ فقط فعال‌ها

check_collision(arrow_angle, gems, wheel_angle, tolerance=5,
                arrow_color=None, gem_half_width=0.0) -> (gem, is_match)
# قرارداد سند فاز ۱ — مدل تحمل نقطه‌ای؛ لبه بصری با gem_half_width بخشیده می‌شود

class CollisionDetector(tolerance_deg=5.0):
    check_hit(wheel, arrow_color_name, hit_angle_deg=270) -> (outcome, gem)
# قرارداد فاز ۰ — مدل بخشی: قوس جواهر | نوار طلایی = DEAD_ZONE بدون جریمه | خالی = NO_HIT
```

## src/storage.py 🏗️ فاز ۲

```python
DEFAULT_SAVE: dict   ✅ شِمای کامل
class StorageManager(data_dir=None):    # تزریق user_data_dir اندروید
    load() / save(data) / reset()       🏗️ (نوشتن اتمی tmp+rename)
```

## src/audio_manager.py 🏗️ فاز ۴

```python
class AudioManager(enabled=True):  SFX_NAMES = (shoot, break_gem, error, warning, click, reward)
    load() / play_sfx(name) / play_music() / stop_music()  🏗️
    set_enabled(enabled)                                    ✅
```

## src/haptics.py 🏗️ فاز ۴

```python
class HapticsManager(enabled=True):
    DURATION_SHORT_MS=20 | DURATION_MEDIUM_MS=60 | ERROR_PATTERN_MS=(0,50,80,50)
    vibrate_short() / vibrate_medium() / vibrate_error_pattern()  🏗️ (jnius + fallback)
    set_enabled(enabled)                                          ✅
```

## src/screens/gameplay.py ✅ منطق فاز ۱ (UI نهایی: فاز ۳)

```python
class GameplayScreen(Screen):
    SCREEN_NAME = "gameplay"
    score / lives / level / tolerance / wheel / arrow / detector / game_manager
    update(dt)          ✅ حلقه Clock: چرخ ← تیر ← برخورد ← نمایش
    on_touch_down(t)    ✅ شلیک / ادامه از برد-باخت
    _resolve_hit()      ✅ MATCH→شکستن+امتیاز | WRONG/NO_HIT→جان−۱ | DEAD_ZONE→بی‌جریمه
    _win() / _lose() / _next_level() / _retry_level()   ✅
    _draw_static_scene() / _build_arrow_display()       ✅ رسم یک‌بار (کارایی)
    _update_gem_display() / _update_arrow_display() / _update_notch()  ✅ فقط تغییر خصوصیت‌ها
```

## src/screens/* و src/widgets/* 🏗️ فاز ۳

| کلاس | نام انتقال | فاز |
|---|---|---|
| MainMenuScreen | main_menu | ۳ |
| SettingsScreen / ShopScreen / LeaderboardScreen / StoryScreen | — | ۳ |
| WinScreen / LoseScreen | win / lose | ۳ (در فاز ۱ پیام داخلی gameplay) |
| WheelWidget / GemWidget / ArrowWidget / RewardBoxWidget | — | ۳ (در فاز ۱ رندر placeholder داخل screen/core) |

---

# 🆕 API فاز ۲ — حلقه گیم‌پلی و سیستم‌های پیشرفت (v0.3.0)

## src/core/difficulty.py — منحنی سختی tier-based (بازنویسی)

```python
get_level_config(level) -> dict
    # کلیدهای سند فاز ۲: num_gems | available_colors | rotation_speed | tolerance
    #                    lives | reversal_enabled | reversal_interval | reversal_warning_time
    #                    target_time | is_boss_level | reward_multiplier
    # کلیدهای مستعار سازگاری: num_colors | reversal_interval_s | speed_dps | tolerance_deg
    # منبع اعداد: DIFFICULTY_TIERS در constants.py (۷ tier — تنها منبع حقیقت)
    # ۳۰+: speed = min(180 + (L−30)×۲, ۲۲۰) | Boss (هر ۱۰): gems=۸ + reward×۲

is_boss_level(level) -> bool
```

## src/core/wheel.py — مکانیک معکوس‌شدن (سند فاز ۲ — وظیفه ۲)

```python
Wheel.setup_reversal(enabled, interval=None, warning_time=1.5,
                     on_reversal=None, on_warning=None)
    # پیکربندی از load_level؛ ریست کامل چرخه (تایمر/هشدار) برای مرحله تازه
Wheel.update(dt)
    # ۱) چرخش عادی  ۲) هشدار ۱.۵s قبل (transition یک‌بار)  ۳) معکوس نرم در interval
Wheel.warning_active / warning_time_left / time_since_last_reversal
Wheel.reverse_direction()   # callback-safe (خطای شنونده بازی را نمی‌شکند)
```

## src/core/progression.py — سیستم‌های پیشرفت (جديد — مستقل از UI)

```python
calculate_stars(level_config, lives_remaining, time_taken, mistakes) -> 1..3
    # ۳: mistakes==0 و time ≤ target | ۲: ≤۱ خطا و ≤۱.۵×target | ۱: کف

should_give_reward_box(current_level, last_box_level) -> bool   # مرز دوره ۵تایی
pick_weighted_reward(items=REWARD_BOX_ITEMS) -> dict            # عین شبه‌کد سند
open_reward_box(storage=None) -> dict    # اعمال آنی؛ اسکین بدون تکرار؛ fallback سکه ۱۵۰
grant_reward_box(storage=None, level=None) -> dict|None  # بررسی+باز کردن+ثبت (تک‌خطی)

check_daily_login(storage=None, today=None) -> dict|None  # استریک ۷ روزه؛ تکرار امروز → None
get_today_challenge(today=None) -> dict                    # چرخش: toordinal % len
check_daily_challenge(storage=None, today=None) -> dict    # ریست خودکار با تغییر روز
update_daily_challenge_progress(storage=None, event_type, value=1) -> dict
    # event_type ∈ {gem_total, gem_streak, level_no_mistake, level_three_star}
    # خروجی + applied / reward_granted (فقط لحظه تکمیل — پاداش یک‌بارمصرف)
apply_level_challenge_events(storage=None, mistakes=0, stars=1) -> list[dict]
```

## src/storage.py — پیاده‌سازی کامل فاز ۲

```python
get_storage_path()
    # اولویت: GEMWHEEL_DATA_DIR (تست) → App.user_data_dir (اندروید) → data/ (دسکتاپ)

# کلاس تزریق‌پذیر (تست + اندروید)
StorageManager(data_dir=None)
    .load() / .save(data) / .reset()
    .get_coins() / .add_coins(amount)          # clamp ≥ ۰
    .get_current_level() / .set_current_level(level)   # + highest_level
    .get_level_stars(l) / .set_level_stars(l, stars)   # محافظت بهترین + total_stars
    .get_best_score(l) / .update_best_score(l, score)  # True = رکورد جدید
    .get_total_stars() / .get_extra_lives() / .set_extra_lives(n)
    .get_daily() / .update_daily(**fields)
    .get_last_box_level() / .mark_box_given(level)
    .get_owned_skins() / .add_owned_skin(skin_id)      # تکراری → False
    .get_settings() / .update_setting(key, value)
    .add_score_entry(score, level) / .get_top_scores(limit=10)  # آماده فاز ۳

# API ماژولی سند فاز ۲ (روی نمونه پیش‌فرض):
load_data() save_data(data) get_player_coins() add_coins(a)
get_current_level() set_current_level(l) get_level_stars(l) set_level_stars(l, s)
get_best_score(l) update_best_score(l, s) get_total_stars()
get_extra_lives() set_extra_lives(n) get_settings() update_setting(k, v)
```

**ساختار save.json (نسخه ۲):**
```json
{"version": 2,
 "player":  {"coins": 0, "current_level": 1, "highest_level": 1, "total_stars": 0, "extra_lives": 0},
 "progress":{"level_stars": {"1": 3}, "best_scores": {"1": 150}},
 "daily":   {"last_login_date": "", "login_streak": 0, "daily_challenge_completed": false,
             "daily_challenge_progress": 0, "daily_challenge_date": "", "daily_challenge_id": ""},
 "rewards": {"boxes_opened": 0, "last_box_level": 0},
 "skins":   {"owned": ["arrow_classic", "wheel_classic"], "equipped_arrow": "arrow_classic", "equipped_wheel": "wheel_classic"},
 "settings":{"sound_enabled": true, "vibration_enabled": true, "colorblind_mode": false, "language": "fa"},
 "leaderboard": []}
```

## src/screens/gameplay.py — یکپارچه‌سازی فاز ۲

```python
GameplayScreen
    load_level(level)        ✅ عمومی — پیکربندی کامل + مصرف جان ذخیره‌شده + معکوس
    on_collision_fail()      ✅ جان−۱ / خطا+۱ / زنجیره می‌شکند → باخت یا ریست تیر
    update(dt)               ✅ چرخ+معکوس | زمان (تجمع dt) | تیر | چشمک ۰.۲s هشدار
    _win()                   ✅ ستاره→ذخیره→چالش→صندوق→ثبت مرحله بعد→پیام→خودکار بعدی
    _lose()                  ✅ پیام→تلاش مجدد خودکار (لمس=فوری)
    progression_summary()    ✅ خلاصه پیشرفت (تست هدلس / صفحات فاز ۳)
    on_touch_down(t)         ✅ شلیک / رد کردن سریع پیام برد-باخت
```

**جریان پیشرفت در برد (عین وظیفه ۸ سند):**
`calculate_stars → set_level_stars (فقط بهبود) + add_coins(STARS_REWARD_COINS×multiplier) → update_best_score → apply_level_challenge_events → grant_reward_box → set_current_level(level+1) → EVENT_LEVEL_WON`

**هوک‌های تست (فقط محیط — رفتار پیش‌فرض دست‌نخورده):**
`GEMWHEEL_AUTOTEST` (تست هدلس) | `GEMWHEEL_FAST` (مکث‌های کوتاه) | `GEMWHEEL_TIMESCALE` (مقیاس dt) | `GEMWHEEL_AUTOTEST_RESET` (ریست ذخیره) | `GEMWHEEL_DATA_DIR` (مسیر ایزوله)

---

# 🧩 فاز ۳ — UI/UX، دسترس‌پذیری و داستان (v0.4.0)

## لایه ناوبری — GameManager (تکمیل وظیفه ۹ سند)

```python
gm = GameplayScreen().game_manager          # State Machine فاز ۱/۲ + ناوبری فاز ۳
gm.attach_screen_manager(sm, gameplay)      # از main.build() — بدون sm (تست خالص) ناوبری ساکت رد می‌شود

# چرخه ناوبری (همه با SlideTransition ۰.۲۲s < ۲۵۰ms):
start_game(level)      # PLAYING + رفتن به gameplay + load_level — (level=None → self.level، قرارداد فاز ۱)
continue_game()        # start_game(get_current_level())
next_level(level=None) # start_game(level+1) — دکمه «مرحله بعد» صفحه برد
retry_level(level=None)# start_game(level)   — دکمه «تلاش مجدد» برد/باخت
on_win(win_data)       # add_score_entry(لیدربورد) → مضرب ۱۰: story→(ادامه)→win | بقیه: win
show_win_screen(data)  # win.setup(**data) + رفتن به win (مقصد «ادامه» داستان)
on_lose(lose_data)     # add_score_entry → lose.setup
go_to_menu()           # MENU + main_menu (جهت راست)
open_settings() / open_shop() / open_leaderboard()   # جهت چپ
```

**داده صفحه برد (`last_win_data` — ساخته‌شده در gameplay._win):**
`{level, stars, score, time_taken, coins_earned, is_record, reward}` — reward = خروجی grant_reward_box یا None (پاپ‌آپ صندوق در صفحه برد).
**داده صفحه باخت:** `{level, score, gems_left}`.

## صفحه‌های جدید (screens/)

| صفحه | SCREEN_NAME | متدهای کلیدی |
|---|---|---|
| MainMenuScreen | main_menu | on_start_button / on_continue_button (فقط مرحله stars==0 و >۱) / open_* / _confirm_exit / play_entrance_animation |
| SettingsScreen | settings | _apply(key,value) → ذخیره فوری + apply_colorblind / _confirm_reset (دو مرحله) / _show_about |
| ShopScreen | shop | set_filter(all/owned/locked) / _buy→purchase_skin / _equip→equip_skin / refresh |
| LeaderboardScreen | leaderboard | set_filter(all/today/week) / _build_row (مدال ۱..۳) / _confirm_clear / refresh |
| WinScreen | win | setup(level, stars, score, time_taken, coins_earned, is_record, reward) |
| LoseScreen | lose | setup(level, score, gems_left) — دکمه retry از لحظه اول فعال |
| StoryScreen | story | setup(level, win_data) → _on_continue → gm.show_win_screen |

## ماژول‌های خالص جدید (بدون Kivy — تست‌پذیر در CI)

```python
# core/shop.py
get_skin_catalog(category=None) → [{"id","name","category","price","desc","shaft"|"ring"...}]
purchase_skin(skin_id, storage=None) → {"success": bool, "message": str}   # عین قرارداد سند
equip_skin(skin_id, storage=None) → bool
filter_skins(items, mode, owned) → list        # mode: all/owned/locked
get_equipped_id(storage, category) → skin_id   # category: arrow/wheel

# core/leaderboard.py
get_top_scores(limit=10, mode="all", storage=None, today=None) → list
filter_scores(board, mode, today=None) → list  # today: == امروز | week: ۷ روز اخیر
medal_rgb(rank) → tuple|None                    # ۱..۳ → طلا/نقره/برنز
clear_scores(storage=None) → bool

# core/story.py
get_story(milestone_level) → {"level","title","text","image"}  # ۶۰+ → افسانه

# utils/ui_utils.py
show_toast(screen, text, duration=1.8)          # توست مشترک سبک
BackgroundWidget(texture=…, color=…)            # ⚠ پس‌زمینه فقط به‌صورت ویجت فرزند —
                                                # پاک‌کردن canvas.before روی Screen ممنوع
                                                # (PushMatrix ذاتی RelativeLayout حذف → pop_state crash)
```

## گیم‌پلی — افزوده‌های فاز ۳

```
GameplayScreen
    set_colorblind(bool)     ✅ اعمال/حذف آنی شکل‌ها روی جواهرات (gem.redraw)
    _update_hearts()         ✅ جان‌ها به‌صورت قلب (Canvas — بازسازی فقط هنگام تغییر)
    _build_pause_button()    ✅ دکمه توقف (MDIconButton + fallback) → _toggle_pause
    _toggle_pause()          ✅ PLAYING↔PAUSED + رویه توقف (MDCard) — update() در PAUSED فریز کامل
    _exit_to_menu()          ✅ خروج به منو از توقف
    nav                      ✅ اشاره‌گر GameManager ناوبری — None → جریان خودکار فاز ۲ (fallback)
    last_win_data/last_lose_data ✅ داده صفحات برد/باخت

Gem
    draw(canvas, center, radius, size, colorblind=False)  ✅ بدنه براق + لبه + هایلایت + شکل کوررنگی
    redraw(canvas, center, radius, size, colorblind)      ✅ بازرسم برای تغییر وضعیت کوررنگی
    shape_geometry(shape, cx, cy, s) → [("ring"|"poly"|"seg", data)]  ✅ خالص/تست‌پذیر
    shape_rgba() → سفید یا مشکی بر اساس luminance رنگ
```

## اسکین‌ها (constants.SKINS — فقط بصری، هشدار ۵ سند)

```
arrow:  classic(رایگان) fire(۲۰۰) ice(۲۰۰) gold(۵۰۰) galaxy(۱۰۰۰)  → رنگ ساقه تیر
wheel:  classic(رایگان) wood(۳۰۰) stone(۳۰۰) crystal(۸۰۰) royal(۱۵۰۰) → ring/ring_dark/separator
نوک تیر همیشه رنگ جواهر هدف (خوانایی گیم‌پلی) | اعمال در _draw_static_scene و _build_arrow_display
```

## هوک‌های تست فاز ۳

`GEMWHEEL_NAVTEST=1` (پیمایش هر ۸ صفحه + pause/colorblind/fake win→story→win/lose + FPS≥۵۰) | `GEMWHEEL_AUTOTEST_DURATION=160` (سقف زمانی هدلس) | هوک‌های قبلی فاز ۲ حفظ شده‌اند.

## فاز ۴ — صدا، لرزش، VFX و بهینه‌سازی (v0.5.0)

```
AudioManager (سینگلتون — src/audio_manager.py)
    audio                     ← نمونه ماژولی (قرارداد سند فاز ۴)
    load()                    ← پیش‌بارگذاری ۸ افکت + موسیقی (یک‌بار در شروع)
    play(name)                ← پخش غیرمسدودکننده از حافظه (shoot/break_gem/error/
                                warning/click/win/lose/reward)
    play_music()/stop_music()/pause_music()
    set_sound_enabled(v)/set_music_enabled(v)  ← ذخیره فوری در storage + اثر آنی
    set_enabled(v)/play_sfx(n) ← مستعارهای سازگاری اسکلت فاز ۰
    GEMWHEEL_SILENT=1         ← خاموشی کامل برای تست هدلس

haptics (ماژول — src/haptics.py)
    vibrate_short/medium/error/warning/reward   ← ۵ الگوی متمایز سند
    set_enabled(v)            ← ذخیره فوری + no-op امن روی دسکتاپ
    is_available()            ← آیا Vibrator اندروید واقعی در دسترس است؟
    HapticsManager            ← لایه سازگاری اسکلت فاز ۰
    اندروید ۱۲+: VibratorManager → fallback VIBRATOR_SERVICE (سند)

ParticleSystem (src/widgets/particles.py)
    emit(pos, color, count=12) ← سقف مطلق ۵۰ ذره + کیفیت تطبیقی (۶ در حالت ضعیف)
    set_low_quality(v)/low_quality
    بافت: Atlas (assets/atlas/game.atlas ← کلید particle_soft) با fallback Ellipse
    GEMWHEEL_LOWPERF=1        ← اجبار حالت ضعیف

GameplayScreen (اضافات فاز ۴)
    try_shoot()               ← شلیک + صدا + لرزش (مشترک لمس و تست هدلس)
    screen_shake(intensity, duration) ← Animation روی «لایه لرزش» (فرزند
                                FloatLayout) — خود Screen هرگز دست نمی‌خورد
    _gem_center(gem)          ← مرکز صفحه‌ای جواهر برای انتشار ذرات
    _check_adaptive_quality(dt) ← ۵ نمونه FPS < ۴۵ → ذرات کم + لرزش خاموش

main.py (فاز ۴)
    Config maxfps=60 + vsync=1 «قبل از» importهای Kivy
    ثبت فونت Bold (Vazirmatn-Bold → fn_bold) — تکمیل یادداشت ۴ فاز ۳
    audio.load() + play_music با تأخیر ۰.۸s + on_pause/on_resume/on_stop
    GEMWHEEL_AUDIT_AUDIO=1    ← شمارش پخش هر افکت در AUTOTEST (اثبات اتصال)

دارایی‌های فاز ۴ (قابل بازتولید با scripts/)
    gen_phase4_audio.py       ← ۸ افکت + موسیقی لوپ ۳۰s (OGG مونو — ffmpeg)
    gen_phase4_graphics.py    ← particle_soft.png + آیکون ۵۱۲ + اسپلش ۱۰۸۰×۱۹۲۰
    gen_phase4_atlas.py       ← Atlas ذرات (زیر Xvfb)
    optimize_pngs.py          ← فشرده‌سازی بی‌اتلاف همه PNGها
```

## هوک‌های تست فاز ۴

`GEMWHEEL_AUDIT_AUDIO=1` (حسابرسی صدا در AUTOTEST) | `GEMWHEEL_LOWPERF=1` (حالت ضعیف اجباری) | `GEMWHEEL_SILENT=1` (بدون صدا/لرزش — تست هدلس) | نکته: اجرای pytest نیازمند پنجره GL است → `xvfb-run -a python -m pytest tests/ -q` (تست ویجتی بدون GL کرش بومی دارد)
