# 📝 فرم‌های محتوایی Google Play Console — چرخ جواهرات

> سند فاز ۵ — وظیفه ۵ (mainGW 5.5): پاسخ‌های آماده فرم‌های محتوایی هنگام اولین آپلود.
> نسخه Play Console تغییر می‌کند؛ «منطق پاسخ» ثابت است — با نسخه جدید فقط مکان فرم عوض می‌شود.

## ۱) App content — سیاست‌ها

| فرم | پاسخ | دلیل |
|---|---|---|
| Privacy policy | URL صفحه سیاست حریم خصوصی (میزبانی `docs/privacy_policy.html` روی وب) | الزامی برای همه اپ‌ها |
| Ads | **No, my app does not contain ads** | نسخه ۱.۰ بدون تبلیغ |
| In-app purchases | **No** (سکه فقط درون‌بازی با سکه رایگان؛ IAP واقعی ندارد) | هشدار ۴ سند: در ۱.۰ خرید واقعی ممنوع |
| Content ratings questionnaire | خشونت: خیر / محتوای جنسی: خیر / زبان توهین‌آمیز: خیر / قمار: خیر / مواد: خیر … | نتیجه مورد انتظار: **Everyone (3+)** |
| Target audience | ۱۳+ (یا «Everyone») — دکمه انتخاب سنخ ۵-... فعال باشد | سند: دسته‌بندی ۳+ مناسب است |
| Data safety — جمع‌آوری | **No data collected / No data shared** | بازی کاملاً آفلاین؛ همه داده‌ها فقط localStorage دستگاه |
| Security practices | داده در حال انتقال/در حال استراحت نداریم | به دلیل صفر بودن جمع‌آوری |
| Deletion mechanism | لازم نیست (داده حذف‌پذیر از Settings → بازنشانی پیشرفت داخل خود بازی) | تعریف گوگل برای داده روی دستگاه |
| News app / COVID / Government | خیر | نامرتبط |
| Financial features | خیر | بدون پرداخت/وام/کریپتو |
| Health apps | خیر | بازی عمومی است (پیشنهاد تمرکز، ادعای درمانی نیست) |

## ۲) Store listing — فیلدها

| فیلد | مقدار |
|---|---|
| App name | `چرخ جواهرات - دقت و تمرکز` (۳۰ کاراکتر) |
| Short description | `سرعت عکس‌العمل و تمرکز خود را با شکستن جواهرات رنگارنگ به چالش بکشید!` (۷۵ کاراکتر) |
| Full description | متن کامل در `docs/play_store/listing.md` |
| Category — App | **Casual** / تگ Arcade |
| Tags | casual, arcade, puzzle, color, reaction, focus |
| Contact email | support@gemwheel.ir |
| Contact phone / website | اختیاری — وب: صفحه حریم خصوصی |

## ۳) Graphical assets

| آیتم | فایل آماده | الزام |
|---|---|---|
| App icon ۵۱۲ | `assets/icons/app_icon.png` | PNG 512×512 (32-bit) |
| Feature graphic | `docs/play_store/feature_graphic.png` | ۱۰۲۴×۵۰۰ ✓ |
| Phone screenshots | `docs/play_store/screenshots/` (۷ عدد) | ۱۰۸۰×۱۹۲۰ ✓ (حداقل ۴) |
| Tablet screenshots | `docs/play_store/screenshots_tablet/` (۲ عدد) | ۱۲۰۰×۱۹۲۰ (۲–۴ توصیه سند) |
| Promo video | — | اختیاری؛ YouTube ۳۰s در صورت تولید |

## ۴) Countries / availability

- کشور اول: **ایران** (+ در صورت تمایل کشورهای فارسی‌زبان: افغانستان، تاجیکستان).
- قیمت: رایگان (Free).

## ۵) نکات ترتیب کار (اولین انتشار)

1. حساب توسعه‌دهنده ($۲۵ یک‌بار) → احراز هویت (برای حساب شخصی: هویت؛ شرکت: D-U-N-S).
2. ایجاد اپ + تکمیل Store listing و App content بالا.
3. آپلود AAB در Internal testing (docs/release_strategy.md مرحله ۱).
4. فرم‌های Content rating و Data safety را قبل از هر آپلود production کامل کنید —
   گوگل بدون آن‌ها دکمه انتشار را قفل می‌کند.
