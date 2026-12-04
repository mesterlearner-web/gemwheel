# -*- coding: utf-8 -*-
"""اصلاح لینک‌های بخش مستندات README (تایپوی قدیمی فاز ۰ + افزودن لینک‌های فاز ۴)."""
import io
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(BASE, "README.md")

s = io.open(P, encoding="utf-8").read()
old = "- ainGW.md](mainGW.md)"
new = (
    "- [docs/BUILD_APK.md](docs/BUILD_APK.md) — راهنمای ساخت APK/AAB (محلی + CI)\n"
    "- [docs/kpi_phase4.md](docs/kpi_phase4.md) — نتایج عملکرد فاز ۴\n"
    "- [docs/play_store/listing.md](docs/play_store/listing.md) — متادیتای استور\n"
    "- [mainGW.md](mainGW.md)"
)
idx = s.find(old)
assert idx >= 0, "typo line not found"
line_end = s.index("\n", idx)
s = s[:idx] + new + s[line_end:]
io.open(P, "w", encoding="utf-8").write(s)
print("fixed ok — new length:", len(s))
