# 🔑 راهنمای امضای دیجیتال — چرخ جواهرات

> سند فاز ۵ — وظیفه ۲: ایجاد Keystore، ساخت AAB امضاشده و تأیید امضا.
> پیش‌نیاز مطالعه: هشدارهای حیاتی پایین همین صفحه.

## ۱) ایجاد Keystore (یک‌بار برای همیشه)

اسکریپت آماده: `scripts/create_keystore.sh` (همان دستور keytool سند، خودکار با `-dname`):

```bash
export KEYSTORE_PASS='پسورد-قوی-خودت'
./scripts/create_keystore.sh
# خروجی: ~/gemwheel-release.keystore  (alias: gemwheel، RSA-2048، اعتبار ۱۰۰۰۰ روز)
```

معادل دستی (اگر اسکریپت را نمی‌خواهید):

```bash
keytool -genkeypair -v -keystore ~/gemwheel-release.keystore \
  -alias gemwheel -keyalg RSA -keysize 2048 -validity 10000
# سؤالات:  OU=GemWheel Studio | O=GemWheel | L/ST=Tehran | C=IR
```

تأیید ساخت:

```bash
keytool -list -v -keystore ~/gemwheel-release.keystore -storepass "$KEYSTORE_PASS"
```

## ۲) قواعد امنیتی (غیرقابل مذاکره)

| قاعده | دلیل |
|---|---|
| Keystore هرگز وارد Git نشود | نشت فایل = نشت هویت اپ |
| پسورد هرگز در Git/spec واقعی نباشد | فقط متغیر محیطی/Secret |
| دو پشتیبان در دو جای امن (USB + ابر گذرواژه‌دار) | گم‌شدن = عدم امکان آپدیت برای همیشه |
| Keystore «دائمی» است | همه نسخه‌های آینده با همان امضا می‌شوند |
| اگر گم شد | گوگل فقط با «App signing by Google» و درخواست پشتیبانی شاید کمک کند — تضمینی نیست |

پروژه یک `.gitignore` مناسب دارد (`*.keystore`/`*.jks` رد می‌شوند)؛ فایل keystore فقط بیرون پوشه پروژه ساخته می‌شود.

## ۳) ساخت AAB امضاشده در CI (مسیر توصیه‌شده)

workflow آماده: `.github/workflows/android-build.yml`

گام ۱ — Secretها را در GitHub بسازید (Settings → Secrets → Actions):

| نام Secret | مقدار |
|---|---|
| `ANDROID_KEYSTORE` | خروجی `base64 -w0 ~/gemwheel-release.keystore` |
| `ANDROID_KEYSTORE_PASSWD` | همان پسورد keystore |
| `ANDROID_KEYSTORE_ALIAS` | `gemwheel` |
| `ANDROID_KEY_PASSWD` | (اختیاری) پسورد کلید؛ اگر خالی باشد از پسورد keystore استفاده می‌شود (PKCS12) |

گام ۲ — اجرا: push تگ `v1.0.0` یا Actions → Android Build → Run workflow (release).

گام ۳ — workflow خودکار: decode keystore → ساخت متغیرهای محیطی `P4A_RELEASE_KEYSTORE`/`_KEYSTORE_PASSWD`/`_KEYALIAS`/`_KEYALIAS_PASSWD` → `buildozer android release` → تأیید با `jarsigner -verify` → AAB در Artifacts.

اگر Secretها تنظیم نشده باشند، ساخت release **با خطا متوقف می‌شود** (قبلاً AAB بدون امضای معتبر می‌ساخت و فقط هشدار می‌داد)؛ برای تست از `build_type=debug` استفاده کنید.

## ۴) ساخت AAB امضاشده روی دستگاه محلی

```bash
export KEYSTORE_PASS='پسورد-قوی-خودت'
cp ~/gemwheel-release.keystore /home/user/gemwheel-release.keystore   # مسیر دلخواه

export P4A_RELEASE_KEYSTORE=/home/user/gemwheel-release.keystore
export P4A_RELEASE_KEYSTORE_PASSWD="$KEYSTORE_PASS"
export P4A_RELEASE_KEYALIAS=gemwheel
export P4A_RELEASE_KEYALIAS_PASSWD="$KEYSTORE_PASS"

buildozer -v android release
# چیزی در buildozer.spec تغییر نمی‌کند؛ رمزها فقط در محیط همین ترمینال می‌مانند.
```

## ۵) تأیید امضا (سند — وظیفه ۲ج)

```bash
# روش ۱ — jarsigner
jarsigner -verify -verbose -certs bin/gemwheel-1.0.0-release.aab

# روش ۲ — bundletool (دقیق‌تر برای AAB)
bundletool validate --bundle=bin/gemwheel-1.0.0-release.aab

# روش ۳ — تطابق اثر انگشت با keystore
keytool -list -v -keystore ~/gemwheel-release.keystore | grep SHA256
```

اثر انگشت SHA256 نمایش‌داده‌شده باید با «App signing key certificate» در
Play Console (Setup → App signing) یکی باشد.

## ۶) چک‌لیست نهایی قبل از آپلود

- [ ] `keytool -list` alias صحیح و اعتبار ۱۰۰۰۰ روز را نشان می‌دهد
- [ ] دو پشتیبان از keystore در دو مکان فیزیکی جدا ثبت شده است
- [ ] Secretهای GitHub سه‌گانه تنظیم شده‌اند
- [ ] `version = 1.0.0` + `versionCode` (خودکار از buildozer) درست است
- [ ] `jarsigner -verify` پیام «jar verified» می‌دهد
- [ ] اندازه AAB < ۳۵ مگابایت (هدف سند فاز ۴)
