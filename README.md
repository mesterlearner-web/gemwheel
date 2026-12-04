# 🎡 چرخ جواهرات (Gem Wheel)

بازی آرکید واکنشی اندروید — چرخ طلایی، جواهرات رنگی و یک تیر سبز!
تقویت دقت، سرعت عکس‌العمل و هماهنگی چشم و دست.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue) ![Kivy](https://img.shields.io/badge/Kivy-2.x-green) ![Phase](https://img.shields.io/badge/Phase-4%20—%20Polish%20%26%20Optimization-orange) ![Tests](https://img.shields.io/badge/tests-150%20passed-brightgreen)

---

## 🎮 گیم‌پلی

- چرخ طلایی با جواهرات رنگی (۸ رنگ) در مرکز صفحه در حال چرخش است.
- در پایین صفحه، تیری با یک رنگ مشخص آماده شلیک است — **با یک Tap شلیک کن!**
- رنگ درست → جواهر می‌شکند ✨ | رنگ اشتباه → یک جان کم می‌شود 💔
- پاک کردن همه جواهرات = برد مرحله + ۱ تا ۳ ⭐ (بر اساس خطا و زمان)
- از مرحله ۱۰: جهت چرخ هر چند ثانیه معکوس می‌شود — با هشدار چشمک‌زن ۱.۵ ثانیه‌ای ⚡
- هر ۵ مرحله یک 🎁 صندوق جایزه (سکه / جان اضافی / اسکین)!
- جایزه ورود روزانه با استریک ۷ روزه + چالش روزانه با پاداش سکه
- پیشرفت شما (مرحله، ستاره، سکه) در JSON به‌صورت اتمیک ذخیره می‌شود

## ✨ حس بازی (فاز ۴)

- **صدا**: ۸ افکت سنتز‌شده + موسیقی محیطی لوپ ۳۰ ثانیه‌ای — همه OGG کم‌حجم، پیش‌بارگذاری‌شده (بدون افت FPS)
- **لرزش**: ۵ الگوی متمایز روی گوشی (شلیک/شکستن/خطا/هشدار/جشن) — قابل خاموش‌کردن
- **VFX**: ذرات رنگی شکستن جواهر (سقف ۵۰) + لرزش ملایم صفحه
- **کیفیت تطبیقی**: گوشی ضعیف خودکار → ذرات کمتر + بدون لرزش؛ VSync + سقف ۶۰ FPS

## 🖥️ صفحه‌ها (فاز ۳)

منوی اصلی با انیمیشن ورود → گیم‌پلی با HUD قلب و توقف → صفحه برد (ستاره‌های انیمیشنی + صندوق جایزه) → صفحه باخت (تلاش مجدد فوری) → **داستان هر ۱۰ مرحله** → **فروشگاه ۱۰ اسکین** (تیر و چرخ — فقط بصری) → **لیدربورد محلی** (۱۰ رکورد برتر + مدال) → **تنظیمات** (صدا/لرزش/کوررنگی با اعمال آنی)

## 🚀 اجرا (دسکتاپ)

```bash
# ۱) نصب وابستگی‌ها
pip install -r requirements.txt

# ۲) اجرا
python main.py
```

> برای تست خودکار بدون نمایشگر: `GEMWHEEL_AUTOTEST=1 python main.py`

## 🧪 تست‌های واحد

```bash
python -m pytest tests/ -v
```

## 📱 بیلد اندروید (فاز ۴ — آماده)

مشخصات نهایی در `buildozer.spec` (AAB استور + APK دیباگ، مجوز VIBRATE، api 36/minapi 24، فقط arm64-v8a):

```bash
buildozer android debug        # خروجی: bin/*.apk (تست)
buildozer android release      # خروجی: AAB (استور)
```

📖 راهنمای کامل (محلی + **ساخت ابری با GitHub Actions** + جدول عیب‌یابی): [docs/BUILD_APK.md](docs/BUILD_APK.md)
→ روی Actions مخزن، «Android Build» را Run کنید و APK را از Artifacts دانلود کنید.

## 🗂️ ساختار پروژه

```
gem_wheel/
├── main.py                 # نقطه ورود + Config گرافیکی (VSync/60FPS) + چرخه عمر صدا
├── buildozer.spec          # تنظیمات نهایی بیلد اندروید (فاز ۴)
├── GDD.md                  # سند طراحی بازی (۱۴ بخش)
├── mainGW.md               # نقشه ساختاریافته کارهای فازها
├── PROGRESS.md             # گزارش پیشرفت هر فاز
├── src/
│   ├── config.py           # مسیرها، ابعاد، کلیدهای JSON
│   ├── constants.py        # اعداد گیم‌پلی (رنگ/سرعت/امتیاز)
│   ├── strings_fa.py       # متن‌های فارسی متمرکز
│   ├── game_manager.py     # State Machine + Observer
│   ├── storage.py          # ذخیره‌سازی JSON (فاز ۲)
│   ├── audio_manager.py    # صدا — پیش‌بارگذاری + پخش غیرمسدودکننده (فاز ۴ ✅)
│   ├── haptics.py          # لرزش — jnius + fallback دسکتاپ (فاز ۴ ✅)
│   ├── core/               # منطق خالص: wheel, gem, arrow, collision, difficulty
│   ├── screens/            # ۸ صفحه UI (فاز ۳)
│   ├── widgets/            # ویجت‌های Canvas + particles (فاز ۴)
│   └── utils/              # math, color, logger
├── assets/                 # فونت (Regular+Bold)، تصاویر، صداهای نهایی OGG، Atlas
├── docs/                   # معماری، GDD کامل، مرجع API، BUILD_APK، متادیتا استور
├── scripts/                # تولید دارایی‌ها (صدا/گرافیک/Atlas) + بهینه‌ساز PNG
└── tests/                  # ۱۵۱ تست واحد (۱۵۰ پاس + ۱ skip تاریخ‌محور)
```

## 🗺️ نقشه راه

| فاز | موضوع | وضعیت |
|---|---|---|
| ۰ | پیش‌تولید (ساختار + GDD) | ✅ |
| ۱ | هسته بازی (شلیک و برخورد) | ✅ |
| ۲ | گیم‌پلی و پیشرفت (سختی/معکوس/ستاره/ذخیره/صندوق/روزانه) | ✅ |
| ۳ | UI/UX و دسترس‌پذیری | ✅ |
| ۴ | پالایش و بهینه‌سازی (صدا/لرزش/VFX/APK) | ✅ |
| ۵ | تست و انتشار (گوگل پلی) | ⏳ |

## 📖 مستندات

- [GDD.md](GDD.md) — سند طراحی بازی
- [docs/architecture.md](docs/architecture.md) — معماری و الگوها
- [docs/gdd_full.md](docs/gdd_full.md) — جداول کامل + نقاط عطف
- [docs/api_reference.md](docs/api_reference.md) — مرجع API داخلی
- [docs/BUILD_APK.md](docs/BUILD_APK.md) — راهنمای ساخت APK/AAB (محلی + CI)
- [docs/kpi_phase4.md](docs/kpi_phase4.md) — نتایج عملکرد فاز ۴
- [docs/play_store/listing.md](docs/play_store/listing.md) — متادیتای استور + [حریم خصوصی](docs/privacy_policy.html)
- [mainGW.md](mainGW.md) / [PROGRESS.md](PROGRESS.md) — پیگیری پروژه

## 📄 مجوز

MIT — فایل [LICENSE](LICENSE)
