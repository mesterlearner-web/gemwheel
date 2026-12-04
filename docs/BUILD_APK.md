# 📱 راهنمای ساخت APK/AAB — فاز ۴

> سند فاز ۴ — وظیفه ۹: ساخت APK دیباگ برای تست + AAB ریلیز برای گوگل پلی.
> اولین ساخت ۳۰ تا ۶۰ دقیقه طول می‌کشد (دانلود SDK/NDK)؛ ساخت‌های بعدی ۵ تا ۱۰ دقیقه.

## راه ۱ — ساخت در GitHub Actions (توصیه‌شده، بدون نیاز به لینوکس محلی)

1. این مخزن را روی GitHub push کنید.
2. به `Actions → Android Build` بروید و **Run workflow** را بزنید
   (`build_type=debug` برای APK تست، `release` برای AAB استور).
3. پس از پایان اجرا، فایل خروجی را از بخش **Artifacts** دانلود کنید.
4. ساخت خودکار با push کردن تگ نسخه هم فعال می‌شود: `git tag v1.0.0 && git push --tags` (ساخت release امضاشده — Secretها: docs/signing.md)

این روش همان دستورهای `buildozer android debug/release` را روی اوبونتوی تمیز
با JDK 17 اجرا می‌کند و کش SDK/NDK را بین اجراها نگه می‌دارد.

## راه ۲ — ساخت محلی روی لینوکس (Ubuntu 22.04+)

```bash
# ۱. پیش‌نیازهای سیستمی
sudo apt update
sudo apt install -y build-essential ccache git zip unzip openjdk-17-jdk \
    python3-pip python3-setuptools autoconf libtool pkg-config \
    zlib1g-dev libncurses5-dev libncursesw5-dev cmake libffi-dev libssl-dev

# ۲. Buildozer
# طبق مستندات رسمی buildozer برای p4a develop: پایتون ۳.۱۴ (venv) + buildozer از git
python3.14 -m venv venv_p4a && source venv_p4a/bin/activate
pip install git+https://github.com/kivy/buildozer
pip install legacy-cgi setuptools "cython==0.29.34" virtualenv
# همچنین Rust (rustup) و بسته‌های سیستمی: automake autopoint gettext libtinfo6 ...
export PATH="$HOME/.local/bin:$PATH"

# ۳. ساخت APK دیباگ (برای تست روی گوشی)
buildozer -v android debug
# خروجی: bin/gemwheel-1.0.0-*.apk

# ۴. ساخت AAB ریلیز (برای آپلود در گوگل پلی)
buildozer -v android release
# خروجی: bin/*.aab

# ۵. نصب و اجرای مستقیم روی گوشی متصل (USB Debugging فعال)
buildozer android deploy run logcat
```

## تست روی گوشی

* حداقل ۳ گوشی (ضعیف / میان‌رده / قوی) — هشدار ۵ سند فاز ۴
* نصب APK: `adb install bin/*.apk` یا کپی دستی و باز کردن فایل
* لاگ زنده: `adb logcat -s python:D`
* مصرف حافظه: `adb shell dumpsys meminfo ir.gemwheel`
* بررسی FPS: در اجرای تستی `GEMWHEEL_AUTOTEST=1` خروجی `FPS=` را ببینید

## چک‌لیست KPI فاز ۴ (سند — وظیفه ۱۰)

| مورد | هدف |
|---|---|
| FPS گیم‌پلی (گوشی میان‌رده) | ≥ 60 |
| FPS منو | ≥ 60 |
| مصرف RAM | < 150 MB |
| حجم APK | < 35 MB |
| حجم AAB | < 30 MB |
| بارگذاری اولیه | < 3 ثانیه |
| شروع مرحله | < 0.5 ثانیه |
| تأخیر لمس | < 100 ms |

نتایج اندازه‌گیری‌شده در محیط توسعه: `docs/kpi_phase4.md`.

## مشکلات رایج و راهکار (سند فاز ۴)

| مشکل | راهکار |
|---|---|
| خطای NDK | نسخه NDK را در `buildozer.spec` تغییر دهید (`29` → `28c`)؛ زیر r28 صفحه ۱۶KB پشتیبانی نمی‌شود |
| خطای Java | JDK 17 نصب کنید (`sudo apt install openjdk-17-jdk`) |
| خطای Buildozer | `pip install --upgrade buildozer` |
| APK نصب نمی‌شود | `android.archs` را با CPU گوشی بسنجید (اغلب arm64-v8a) |
| کرش در اجرا | با `buildozer android deploy run logcat` یا `adb logcat` خطا را ببینید |
| فونت فارسی نمایش نمی‌شود | مسیر `ttf` در `source.include_exts` باشد (تنظیم است) + `arabic_reshaper`/`python-bidi` در requirements هستند |
| صدا پخش نمی‌شود | فرمت OGG و مسیر `assets/sounds/...` را بررسی کنید |
| لرزش کار نمی‌کند | مجوز `VIBRATE` در spec (تنظیم است) + سوییچ لرزش در تنظیمات بازی روشن باشد |
| حجم زیاد APK | `source.exclude_dirs` را کامل نگه دارید؛ Atlas/صداها را بهینه کنید (هشدار ۹ سند) |
| FPS پایین روی گوشی ضعیف | کیفیت تطبیقی خودکار فعال می‌شود (ذرات کم + بدون لرزش)؛ اجباری: `GEMWHEEL_LOWPERF=1` |

## الزامات ساخت برای گوگل پلی (بازبینی ۲۰۲۶)

* `android.api = 36` — از ۳۱ اوت ۲۰۲۶ برنامه‌های جدید و به‌روزرسانی‌ها باید API 36 را هدف بگیرند.
* `android.ndk = 29` (28c هم مجاز) — کتابخانه‌های بومی با صفحه ۱۶KB تراز می‌شوند (الزام پلی برای هدف اندروید ۱۵+).
* `android.minapi = 24` و `android.archs = arm64-v8a` — پایتون ۳.۱۴ رسمی (p4a develop) برای API 24 و ۶۴بیتی ساخته می‌شود.
* روی CI: `actions/setup-python` با 3.14 + buildozer از git + `cython==0.29.34` + `legacy-cgi` (مستندات رسمی؛ با پایتون ۳.۱۱ ساخت develop کار نمی‌کند).
* `p4a.branch = develop` — شاخه `master` از API 36/NDK 28 پشتیبانی نمی‌کند.
* `python-bidi==0.4.2` + `six` — نسخه‌های ≥ ۰.۵ افزونه Rust هستند و روی اندروید کار نمی‌کنند
  (شکل‌دهی فارسی بی‌صدا خاموش می‌شد). `arabic-reshaper==3.0.0` ثابت است.
* مجوز `INTERNET` حذف شده (بازی شبکه ندارد). فقط `VIBRATE`.

⚠ این تنظیمات روی ماشین توسعه آزمایش نشده‌اند (SDK/NDK آنجا نبود). اولین اجرای
workflow را با `build_type=debug` بزنید و خطاها را بخوانید؛ اگر p4a روی `develop`
ناپایدار بود، بعد از یک ساخت موفق `p4a.commit` را در spec ثابت کنید.

## نکات امضا (فاز ۵)

کلید release از **متغیرهای محیطی** `P4A_RELEASE_KEYSTORE*` خوانده می‌شود، نه از
`buildozer.spec`. workflow آنها را از Secretها می‌سازد؛ راهنمای کامل: `docs/signing.md`.
فایل keystore را **هرگز** در مخزن کامیت نکنید (`.gitignore` آن را رد می‌کند).
