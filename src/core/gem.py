# -*- coding: utf-8 -*-
"""کلاس جواهر — هسته منطقی + رندر ساده Canvas (پیاده‌سازی فاز ۱).

مسئولیت‌ها:
    - نگهداری رنگ، زاویه پایه روی چرخ، شماره بخش و وضعیت شکستن
    - محاسبه زاویه فعلی با توجه به چرخش چرخ (get_current_angle)
    - رندر placeholder فاز ۱ روی Canvas (مربع رنگی — بدون پاک‌کردن Canvas)

نکته کوررنگی: شکل بصری هر رنگ از constants.COLORBLIND_SHAPES خوانده می‌شود
و در فاز ۳ توسط widgets/gem_widget.py رسم می‌شود؛ رندر این کلاس موقتی است.
"""

import logging

from src.constants import COLORBLIND_SHAPES, GEM_COLORS
from src.utils.math_utils import polar_to_cartesian

log = logging.getLogger(__name__)


class Gem:
    """یک جواهر روی چرخ — داده + زاویه + رندر ساده (سند فاز ۱).

    Attributes:
        color_name: کلید رنگ در GEM_COLORS (نسخه RGBA از همین dict خوانده می‌شود)
        base_angle: زاویه پایه جواهر روی چرخ، قبل از چرخش (۰..۳۶۰)
        slot_index: شماره بخش جواهر روی چرخ (۰ تا num_slots−۱)
        gem_shape:  شکل جواهر برای حالت کوررنگی (فاز ۳)
        broken:     پرچم شکستن — is_active = not broken
    """

    def __init__(self, color_name, base_angle, slot_index=0):
        assert color_name in GEM_COLORS, f"رنگ نامعتبر: {color_name}"
        self.color_name = color_name
        self.base_angle = float(base_angle) % 360.0
        self.slot_index = int(slot_index)
        self.gem_shape = COLORBLIND_SHAPES[color_name]
        self.broken = False
        self._instrs = None  # (InstructionGroup, Rotate, Ellipse, size) پس از draw()
        self._extras = None  # (rim, highlight)
        self._shape_lines = []  # خطوط شکل کوررنگی (فقط هنگام draw با colorblind)

    # ---------------- سازگاری نام‌ها (قرارداد فاز ۰ ↔ سند فاز ۱) ----------------
    @property
    def color(self):
        """رنگ جواهر (نام رشته‌ای) — نام سند فاز ۱."""
        return self.color_name

    @property
    def local_angle_deg(self):
        """زاویه محلی — نام فاز ۰ (مستعار base_angle)."""
        return self.base_angle

    @property
    def is_active(self):
        """آیا جواهر هنوز روی چرخ است؟ (سند فاز ۱)"""
        return not self.broken

    @property
    def is_broken(self):
        """وضعیت شکستن — نام فاز ۰ (مستعار is_active)."""
        return self.broken

    # ---------------- منطق (سند فاز ۱) ----------------
    def get_current_angle(self, wheel_angle):
        """زاویه فعلی جواهر با توجه به چرخش چرخ.

        فرمول سند:  (base_angle + wheel_angle) % 360
        """
        return (self.base_angle + wheel_angle) % 360.0

    def shatter(self):
        """علامت‌گذاری جواهر به‌عنوان شکسته‌شده."""
        self.broken = True
        log.debug("جواهر %s (بخش %s) شکست", self.color_name, self.slot_index)

    def break_gem(self):
        """شکستن جواهر — نام فاز ۰ (مستعار shatter) برای سازگاری."""
        self.shatter()

    # ---------------- رندر نهایی فاز ۳ ----------------
    # kivy.graphics «تنبل» import می‌شود تا هسته بدون Kivy هم تست‌پذیر بماند.
    # برای حفظ کارایی، دستورات رسم فقط یک‌بار ساخته می‌شوند (draw) و در
    # فریم‌های بعدی فقط position/angle به‌روزرسانی می‌شود (update_display).
    #
    # ظاهر نهایی (سند فاز ۳ — وظیفه ۱۱): جواهر دایره‌ای براق با لبه تیره‌تر
    # و هایلایت روشن؛ در حالت کوررنگی یک شکل هندسی کوچک پرکنتراست (سفید یا
    # مشکی — سند فاز ۳ وظیفه ۸) در مرکز جواهر رسم می‌شود. حالت کوررنگی
    # «فقط بصری» است و هیچ چیزی از گیم‌پلی عوض نمی‌کند (هشدار ۴ سند فاز ۳).

    # هندسه شکل‌های کوررنگی — توصیف‌گرهای خالص (بدون Kivy) برای رسم و به‌روزرسانی
    SHAPE_STROKE_RATIO = 0.30   # شعاع شکل نسبت به نصف قطر جواهر

    @classmethod
    def shape_geometry(cls, shape, cx, cy, s):
        """توصیف‌گرهای هندسی هر شکل کوررنگی — خالص و تست‌پذیر.

        Returns:
            list — هر عضو یکی از:
                ('ring', r)            دایره توخالی
                ('poly', [x,y,...])    چندضلعی بسته (مربع/مثلث/ستاره/لوزی/شش‌ضلعی)
                ('seg',  [x,y,...])    پاره‌خط باز (صلیب/خط)
        """
        import math

        def P(px, py):
            return (cx + px * s, cy + py * s)

        if shape == "circle":
            return [("ring", s)]
        if shape == "square":
            pts = [P(-0.8, -0.8), P(0.8, -0.8), P(0.8, 0.8), P(-0.8, 0.8)]
        elif shape == "triangle":
            pts = [P(-0.85, -0.75), P(0.85, -0.75), P(0.0, 0.95)]
        elif shape == "diamond":
            pts = [P(0.0, -1.0), P(0.75, 0.0), P(0.0, 1.0), P(-0.75, 0.0)]
        elif shape == "hexagon":
            pts = [P(math.cos(math.radians(a)), math.sin(math.radians(a)))
                   for a in range(0, 360, 60)]
        elif shape == "star":
            pts = []
            for k in range(10):
                radius = 1.0 if k % 2 == 0 else 0.45
                a = -90.0 + k * 36.0
                pts.append(P(math.cos(math.radians(a)) * radius,
                             math.sin(math.radians(a)) * radius))
        else:  # سقوط امن — هر شکل ناشناخته هم‌ارز «خط» رسم می‌شود
            pts = None
        if pts is not None:
            return [("poly", pts + [pts[0]])]
        if shape == "cross":
            return [("seg", [P(-1, 0), P(1, 0)]), ("seg", [P(0, -1), P(0, 1)])]
        # line و هر شکل ناشناخته → پاره‌خط مورب
        return [("seg", [P(-0.9, -0.9), P(0.9, 0.9)])]

    def shape_rgba(self):
        """رنگ شکل کوررنگی — پرکنتراست: روی رنگ روشن مشکی، روی تیره سفید."""
        r, g, b, _a = GEM_COLORS[self.color_name]["rgb01"]
        luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
        return (0.05, 0.05, 0.05, 0.95) if luminance > 0.55 else (1.0, 1.0, 1.0, 0.95)

    def draw(self, canvas, center, radius, size=36.0, colorblind=False):
        """رسم اولیه جواهر روی Canvas — ظاهر نهایی فاز ۳، یک‌بار به ازای هر جواهر."""
        if self._instrs is not None:
            return
        from kivy.graphics import (Color, Ellipse, InstructionGroup, Line,
                                   PopMatrix, PushMatrix, Rotate)

        group = InstructionGroup()
        group.add(PushMatrix())
        x, y = self._pos_for(center, radius, size)
        cx, cy = x + size / 2.0, y + size / 2.0
        # چرخش دور مرکز خود جواهر (نه مرکز چرخ) — زاویه همیشه ۰ تا شکل‌ها
        # «ایستاده» بمانند؛ مدار حرکت جواهر با محاسبه موقعیت در update_display
        # انجام می‌شود (باگ پیش از این: Rotate حول مرکز جواهر جواهر را در
        # جای ثابت می‌چرخاند و روی محیط چرخ حرکت نمی‌کرد).
        rotate = Rotate(angle=0.0, origin=(cx, cy))
        group.add(rotate)

        # بدنه جواهر — دایره رنگی براق
        br, bg, bb, _ba = GEM_COLORS[self.color_name]["rgb01"]
        group.add(Color(br, bg, bb, 1.0))
        body = Ellipse(pos=(x, y), size=(size, size))
        group.add(body)

        # لبه تیره‌تر — حجم و خوانایی روی هر پس‌زمینه
        group.add(Color(br * 0.55, bg * 0.55, bb * 0.55, 1.0))
        rim = Line(circle=(cx, cy, size / 2.0 - 1.0),
                   width=max(1.2, size * 0.05))
        group.add(rim)

        # هایلایت براق (سبک کارتونی — سند فاز ۳)
        group.add(Color(1.0, 1.0, 1.0, 0.40))
        hl_w, hl_h = size * 0.32, size * 0.22
        highlight = Ellipse(pos=(x + size * 0.16, y + size * 0.52),
                            size=(hl_w, hl_h))
        group.add(highlight)

        # شکل کوررنگی — کوچک، در مرکز، پرکنتراست (سند فاز ۳ — وظیفه ۸)
        self._shape_lines = []
        if colorblind:
            group.add(Color(*self.shape_rgba()))
            s = size / 2.0 * self.SHAPE_STROKE_RATIO
            width = max(1.4, size * 0.055)
            for kind, data in self.shape_geometry(self.gem_shape, cx, cy, s):
                if kind == "ring":
                    line = Line(circle=(cx, cy, s), width=width)
                else:
                    line = Line(points=data, width=width)
                group.add(line)
                self._shape_lines.append(line)

        group.add(PopMatrix())
        canvas.add(group)
        self._instrs = (group, rotate, body, size)
        self._extras = (rim, highlight)

    def update_display(self, wheel_angle, center, radius):
        """به‌روزرسانی موقعیت/زاویه جواهر در هر فریم — بدون ساخت دستور جدید."""
        if self._instrs is None:
            return
        _, rotate, body, size = self._instrs
        rim, highlight = self._extras
        x, y = self._pos_for(center, radius, size, wheel_angle)
        cx, cy = x + size / 2.0, y + size / 2.0
        rotate.origin = (cx, cy)
        rotate.angle = 0.0
        body.pos = (x, y)
        rim.circle = (cx, cy, size / 2.0 - 1.0)
        highlight.pos = (x + size * 0.16, y + size * 0.52)
        if self._shape_lines:
            s = size / 2.0 * self.SHAPE_STROKE_RATIO
            geoms = self.shape_geometry(self.gem_shape, cx, cy, s)
            for line, (kind, data) in zip(self._shape_lines, geoms):
                if kind == "ring":
                    line.circle = (cx, cy, s)
                else:
                    line.points = data

    def redraw(self, canvas, center, radius, size, colorblind):
        """بازرسم جواهر — برای تغییر وضعیت کوررنگی وسط مرحله (فاز ۳)."""
        self.clear_from_canvas(canvas)
        self.draw(canvas, center, radius, size, colorblind=colorblind)

    def clear_from_canvas(self, canvas):
        """حذف دستورات رسم جواهر پس از شکستن (یا بازسازی صحنه)."""
        if self._instrs is None:
            return
        group = self._instrs[0]
        try:
            canvas.remove(group)
        except (ValueError, AttributeError):
            # canvas قبلاً پاک شده (مثلاً تغییر اندازه پنجره) — بی‌خطر است
            pass
        self._instrs = None

    def reset_display(self):
        """فراموش‌کردن دستورات رسم — برای بازسازی کامل صحنه پس از resize."""
        self._instrs = None
        self._extras = None
        self._shape_lines = []

    def _pos_for(self, center, radius, size, wheel_angle=0.0):
        """موقعیت گوشه پایین-چپ مربع جواهر روی محیط چرخ.

        از «زاویه فعلی» (base + wheel) استفاده می‌شود تا موقعیت دیده‌شده دقیقاً
        با موقعیت منطقی برخورد (CollisionDetector) یکی باشد.
        """
        x, y = polar_to_cartesian(center, radius,
                                  self.get_current_angle(wheel_angle))
        return (x - size / 2.0, y - size / 2.0)

    def display_center(self, wheel_angle, center, radius):
        """مرکز بصری جواهر در مختصات صفحه (برای تست و ابزارهای کمکی)."""
        return polar_to_cartesian(center, radius,
                                  self.get_current_angle(wheel_angle))
