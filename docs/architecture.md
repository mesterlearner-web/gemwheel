# 🏗️ معماری پروژه — چرخ جواهرات (Gem Wheel)

نسخه: 1.0 | فاز: ۰ | تکمیل‌کننده: GDD.md بخش ۱۲

---

## ۱. نمای لایه‌ای (Layered View)

```
┌─────────────────────────────────────────────────────┐
│  main.py — GemWheelApp (نقطه ورود، چرخه عمر App)     │
├─────────────────────────────────────────────────────┤
│  screens/ (۸ صفحه UI)          فاز ۳                 │
│  widgets/ (ویجت‌های Canvas)     فاز ۱ و ۳             │
├─────────────────────────────────────────────────────┤
│  game_manager.py — State Machine + Observer          │
├─────────────────────────────────────────────────────┤
│  core/ (منطق خالص: wheel, gem, arrow,                │
│         collision, difficulty)                       │
├─────────────────────────────────────────────────────┤
│  storage │ audio_manager │ haptics   (سرویس‌ها)       │
├─────────────────────────────────────────────────────┤
│  utils/ (math, color, logger) │ constants │ config   │
└─────────────────────────────────────────────────────┘
```

قواعد وابستگی (یک‌طرفه، بدون چرخه):
- `core` فقط به `utils/constants` وابسته است و **هرگز** `kivy.uix` را import نمی‌کند → کاملاً تست‌پذیر بدون نمایشگر.
- `widgets` از `core` می‌خواند ولی `core` از `widgets` هیچ نمی‌داند.
- `screens` می‌توانند به همه لایه‌ها دسترسی داشته باشند.
- سرویس‌ها (storage/audio/haptics) توسط App ساخته و به مصرف‌کننده‌ها «تزریق» می‌شوند.

## ۲. نمودار جریان داده (Data Flow) — از لمس تا بازخورد

```
Tap کاربر
  │ (on_touch_down — حداقل تأخیر)
  ▼
GameplayScreen (فاز ۱)
  │ shoot() → تیر وارد پرواز
  ▼
CollisionDetector.check_hit(wheel, gem, ۲۷۰°)
  │ خروجی: match / wrong_color / dead_zone
  ▼
GameManager._notify(EVENT_GEM_BROKEN یا EVENT_LIFE_LOST)
  │ الگوی Observer — بدون فراخوانی مستقیم
  ├─► Audio.play_sfx("break_gem"|"error")       فاز ۴
  ├─► Haptics.vibrate_medium|error_pattern      فاز ۴
  ├─► HUD به‌روزرسانی امتیاز/جان                 فاز ۳
  └─► شرط پایان: gems خالی → EVENT_LEVEL_WON
                  lives صفر  → EVENT_LEVEL_LOST
                        │
                        ▼
              Storage.save() (فاز ۲) → save.json
```

## ۳. نمودار کلاس‌ها (Class Diagram — اسکلت فاز ۰)

```
┌──────────────────┐     subscribe/notify     ┌───────────────┐
│   GameManager    │◇─────────────────────────│  Observerها    │
│──────────────────│        (events)          │ (HUD/Audio/…)  │
│ state, level,    │                          └───────────────┘
│ lives, score     │
└───────┬──────────┘
        │ می‌سازد و هدایت می‌کند
        ▼
┌──────────┐  1..*  ┌──────────┐      ┌───────────────────┐
│  Wheel   │◆───────│   Gem    │◄─────│ CollisionDetector │
│──────────│        │──────────│      │───────────────────│
│ angle    │        │ color    │      │ tolerance_deg     │
│ speed_dps│        │ local_   │      │ check_hit(wheel,  │
│ direction│        │  angle   │      │   gem, ۲۷۰°)      │
│ gems[]   │        │ broken   │      └───────────────────┘
└──────────┘        └──────────┘
        ▲
        │ شلیک به سمت
┌──────────┐        ┌────────────────────┐
│  Arrow   │        │  difficulty.py     │
│──────────│        │ (تابع خالص)        │
│ color    │        │ get_level_config() │
│ state    │        └────────────────────┘
└──────────┘
```

نمایش (View) جدا است: `WheelWidget/GemWidget/ArrowWidget` فقط رسم می‌کنند و وضعیت را از اشیای core می‌خوانند.

## ۴. مسئولیت ماژول‌ها (چه می‌کند / چه نمی‌کند)

| ماژول | انجام می‌دهد | انجام نمی‌دهد |
|---|---|---|
| `config.py` | مسیرها، ابعاد پنجره، کلیدهای JSON | شامل اعداد گیم‌پلی نیست |
| `constants.py` | تنها منبع اعداد گیم‌پلی | منطق ندارد؛ import نمی‌کند |
| `strings_fa.py` | تمام متن‌های فارسی UI | — |
| `game_manager.py` | وضعیت، مرحله، جان، امتیاز، رویدادها | رسم، صدا، ذخیره مستقیم |
| `core/wheel.py` | زاویه، سرعت، جهت، لیست جواهرات | رسم بصری، تشخیص برخورد |
| `core/gem.py` | داده جواهر + وضعیت شکستن | فرم/اسکین بصری |
| `core/arrow.py` | رنگ و وضعیت پرواز تیر | نتیجه برخورد |
| `core/collision.py` | تصمیم برخورد با تحمل ۶° | اعمال جریمه (کار GameManager) |
| `core/difficulty.py` | پیکربندی عددی مرحله (تابع خالص) | ساخت اشیا در حین بازی |
| `storage.py` | خواندن/نوشتن اتمی JSON | منطق اقتصاد/جایزه |
| `audio_manager.py` | بارگذاری/پخش صدا | تصمیم «کِی پخش شود» |
| `haptics.py` | الگوهای لرزش | تصمیم «کِی بلرزد» |
| `utils/*` | ریاضی، رنگ، لاگ — خالص | وابستگی به Kivy |

## ۵. قراردادهای کدنویسی

- **نام‌گذاری**: توابع/متغیرها `snake_case`، کلاس‌ها `PascalCase`، ثابت‌ها `UPPER_CASE`، فایل‌ها `snake_case.py`
- **Docstring**: هر ماژول و هر کلاس/تابع عمومی docstring فارسی دارد (چه می‌کند + کدام فاز)
- **Type hints**: برای توابع خالص (utils، difficulty) الزامی‌گونِ توصیه‌شده
- **اعداد جادویی ممنوع**: همه اعداد گیم‌پلی از `constants.py` خوانده می‌شوند
- **متن فارسی ممنوع در کد UI**: فقط از `strings_fa.py`
- **طول خط**: حداکثر ~۱۰۰ کاراکتر
- **لاگ**: `from src.utils.logger import get_logger` — نه `print`

## ۶. الگوهای طراحی مصوب

| الگو | کجا | چرا |
|---|---|---|
| State Pattern | `GameManager` + `GameState` | رفتار بازی بر اساس وضعیت تغییر می‌کند؛ انتقال‌ها متمرکز و قابل تست |
| Observer | رویدادهای `EVENT_*` + `subscribe/notify` | UI/صدا/لرزش بدون وابستگی مستقیم به منطق؛ افزودن بازخورد بدون تغییر core |
| Singleton عملی | `GemWheelApp` مالک تک‌نمونه GameManager/Storage/Audio/Haptics | جلوگیری از وضعیت‌های موازی و ناسازگاری ذخیره‌سازی |
| Dependency Injection | `StorageManager(data_dir=...)` | مسیر امن اندروید (user_data_dir) بدون تغییر کد تزریق می‌شود |

## ۷. مدل اجرا و رندر

- تک‌نخی (Main loop Kivy + Clock) — بدون Thread برای منطق بازی.
- رندر: Canvas ویجت‌ها با OpenGL ES 2.0؛ چرخش چرخ با `PushMatrix/Rotate/PopMatrix` روی گروه چرخ، نه بازرسم هر فریم.
- به‌روزرسانی: `Clock.schedule_interval(update, 0)` — همه اشیای متحرک فقط با `dt` پیش می‌روند.
- ذخیره‌سازی: فقط در نقاط عطف (برد/باخت/خرید/تغییر تنظیمات) — نه در هر فریم.
