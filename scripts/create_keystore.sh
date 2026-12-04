#!/usr/bin/env bash
# ============================================================
# ساخت Keystore امضای انتشار — فاز ۵ (سند — وظیفه ۲الف)
# ============================================================
# ⚠️ هشدارهای حیاتی سند:
#   1) Keystore را هرگز گم نکنید — بدون آن هیچ‌وقت نمی‌توانید آپدیت بدهید.
#   2) Keystore را داخل پروژه/Git نسازید (پیش‌فرض: خارج از پوشه پروژه).
#   3) پسورد را در Git ذخیره نکنید — از متغیر محیطی استفاده کنید.
#   4) دو نسخه پشتیبان در دو جای امن (USB + ابر) نگه دارید.
#
# استفاده:
#   export KEYSTORE_PASS='یک-پسورد-قوی'
#   ./scripts/create_keystore.sh
#   یا:  KEYSTORE_PASS='...' KEYSTORE_PATH=~/keys/gemwheel.keystore \
#        ./scripts/create_keystore.sh
# ============================================================
set -euo pipefail

KEYSTORE_PATH="${KEYSTORE_PATH:-$HOME/gemwheel-release.keystore}"
ALIAS="${KEYSTORE_ALIAS:-gemwheel}"
VALIDITY="${KEYSTORE_VALIDITY:-10000}"   # ~۲۷ سال — عملاً دائمی

if [[ -z "${KEYSTORE_PASS:-}" ]]; then
  echo "خطا: متغیر KEYSTORE_PASS تنظیم نشده است."
  echo "  export KEYSTORE_PASS='پسورد-قوی'   و دوباره اجرا کنید."
  exit 1
fi
if [[ ${#KEYSTORE_PASS} -lt 8 ]]; then
  echo "خطا: پسورد باید حداقل ۸ کاراکتر باشد."
  exit 1
fi
if [[ -f "$KEYSTORE_PATH" ]]; then
  echo "خطا: فایل $KEYSTORE_PATH از قبل وجود دارد (بازنویسی خطرناک است)."
  exit 1
fi

keytool -genkeypair -v \
  -keystore "$KEYSTORE_PATH" \
  -alias "$ALIAS" \
  -keyalg RSA -keysize 2048 -validity "$VALIDITY" \
  -storepass "$KEYSTORE_PASS" -keypass "$KEYSTORE_PASS" \
  -dname "CN=GemWheel Developer, OU=GemWheel Studio, O=GemWheel, L=Tehran, ST=Tehran, C=IR"

echo ""
echo "✅ Keystore ساخته شد: $KEYSTORE_PATH (alias: $ALIAS)"
echo ""
echo "گام‌های بعدی الزامی:"
echo "  1) تأیید امضا:      keytool -list -v -keystore $KEYSTORE_PATH -storepass \$KEYSTORE_PASS"
echo "  2) پشتیبان ۱ (USB): cp $KEYSTORE_PATH /media/usb/"
echo "  3) پشتیبان ۲ (ابر): در gpg.encrypto گذرواژه‌دار آپلود کنید"
echo "  4) مکانیک CI:       سه Secret به نام‌های ANDROID_KEYSTORE (base64)،"
echo "     ANDROID_KEYSTORE_PASSWD و ANDROID_KEYSTORE_ALIAS در GitHub تنظیم کنید"
echo "     (راهنمای کامل: docs/signing.md)"
