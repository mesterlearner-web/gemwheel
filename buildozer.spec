# ============================================================
# buildozer.spec — نسخه نهایی فاز ۴ (سند فاز ۴ — وظیفه ۵)
# هدف: APK/AAB آماده گوگل پلی — زیر ۳۵ مگابایت، مجوز VIBRATE، دو معماری
# ============================================================

[app]
# عنوان استور (فارسی — طبق سند)
title = چرخ جواهرات
package.name = gemwheel
package.domain = ir.gemwheel

source.dir = .
# فاز ۴: atlas و json هم داخل APK قرار می‌گیرند (Atlas ذرات + داده پیش‌فرض)
source.include_exts = py,png,jpg,kv,atlas,ttf,ogg,json
# پوشه‌های غیرضروری داخل APK — حذف برای کاهش حجم (هشدار ۹ سند)
source.exclude_dirs = tests,docs,bin,.buildozer,__pycache__,data,scripts,.github,.git
source.exclude_patterns = *.md,LICENSE,PROGRESS.md,mainGW.md

version = 1.0.0   # نسخه انتشار رسمی — فاز ۵

# وابستگی‌ها — فقط کتابخانه‌های لازم (هشدار ۱ سند: حذف ماژول‌های اضافی)
# نکته فاز ۴: arabic_reshaper + python-bidi برای شکل‌دهی صحیح فارسی الزامی‌اند
# • python-bidi «حتماً» ۰.۴.۲ (خالص پایتون): از ۰.۵ به بعد افزونه Rust است و
#   روی اندروید ساخته/بارگذاری نمی‌شود → شکل‌دهی فارسی بی‌صدا خاموش می‌شد.
# • six: وابستگی python-bidi ۰.۴.۲ است (p4a وابستگی‌های pip را خودکار نصب نمی‌کند)
# • cython حذف شد: ابزار «میزبان» ساخت است (pip install cython)، نه وابستگی اپ
requirements = python3,kivy==2.3.1,kivymd==1.2.0,pillow,arabic-reshaper==3.0.0,python-bidi==0.4.2,six

# نمایش عمودی — طبق مشخصات پرامپت مادر
orientation = portrait
fullscreen = 0

# ---------------- آیکون و اسپلش (سند فاز ۴ — وظیفه ۱۱) ----------------
icon.filename = assets/icons/app_icon.png
presplash.filename = assets/icons/splash.png

# ---------------- اندروید ----------------
# گوگل پلی: از ۳۱ اوت ۲۰۲۶ برنامه‌های جدید و به‌روزرسانی‌ها باید API 36
# (اندروید ۱۶) را هدف بگیرند؛ api = 34 توسط Play Console رد می‌شود.
android.api = 36
# حداقل API = 24 (اندروید ۷): پایتون ۳.۱۴ رسمی که p4a develop استفاده می‌کند
# برای API 24 ساخته می‌شود (پیش‌فرض --min-api در p4a هم ۲۴ است). ~۹۷٪ دستگاه‌ها.
android.minapi = 24
# طبق مستندات رسمی buildozer (راهنمای p4a develop): android.ndk = 29
# (28c هم مجاز است). NDK r28+ کتابخانه‌ها را با صفحه ۱۶KB تراز می‌کند
# (الزام گوگل پلی برای برنامه‌های هدف اندروید ۱۵+ روی دستگاه‌های ۶۴بیتی).
android.ndk = 29
android.ndk_api = 24
# فقط ۶۴بیتی: گوگل پلی ۶۴بیتی را الزامی می‌کند و در کد p4a develop برای
# پایتون رسمی ۳.۱۴ ۳۲بیتی «پشتیبانی‌نشده» علامت خورده؛ یک معماری = ساخت نصف‌زمان.
# (دستگاه‌های ۳۲بیتی قدیمی، ~۱۰٪ و رو به کاهش، نصب نمی‌کنند.)
android.archs = arm64-v8a
android.allow_backup = True
android.accept_sdk_license = True

# مجوزها: فقط VIBRATE (لرزش). بازی هیچ ارتباط شبکه‌ای ندارد و سیاست حریم
# خصوصی/Data safety «بدون جمع‌آوری داده» است؛ پس INTERNET حذف شد.
# (اگر در آینده شبکه اضافه شد، INTERNET را برگردانید.)
android.permissions = VIBRATE
android.features = android.hardware.touchscreen

# خروجی ساخت: AAB برای گوگل پلی (هشدار ۷ سند)، APK دیباگ برای تست
android.release_artifact = aab
android.debug_artifact = apk
android.logcat_filters = *:S python:D

# ---------------- امضای دیجیتال (فاز ۵ — سند وظیفه ۲) ----------------
# buildozer/p4a کلید release را از «متغیرهای محیطی» می‌خواند، نه از این فایل:
#   P4A_RELEASE_KEYSTORE         مسیر فایل keystore
#   P4A_RELEASE_KEYSTORE_PASSWD  پسورد keystore
#   P4A_RELEASE_KEYALIAS         نام alias (مثلاً gemwheel)
#   P4A_RELEASE_KEYALIAS_PASSWD  پسورد کلید (برای PKCS12 همان پسورد keystore)
# CI: workflow این‌ها را از Secretها می‌سازد (docs/signing.md). محلی: همان‌جا.
# (کلیدهای android.keystore* در spec توسط buildozer خوانده نمی‌شدند.)
# ⚠ هرگز مقادیر واقعی را در این فایل (Git) نگذارید.

# master آخرین انتشار رسمی قدیمی است (بدون API 36 / NDK 28)؛ develop لازم است.
# برای ساخت تکرارپذیر، بعد از یک ساخت موفق می‌توانید p4a.commit را ثابت کنید.
p4a.branch = develop
p4a.bootstrap = sdl2
p4a.local_recipes =

# حذف ماژول‌های اضافی برای کاهش حجم (سند)
android.add_compile_options =
android.add_libs_armeabi_v7a =
android.add_libs_arm64_v8a =
android.add_libs_x86 =
android.add_libs_x86_64 =

[buildozer]
log_level = 2
warn_on_root = 1
