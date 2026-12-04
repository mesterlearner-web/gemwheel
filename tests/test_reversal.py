# -*- coding: utf-8 -*-
"""تست‌های مکانیک معکوس‌شدن چرخ — سند فاز ۲، وظیفه ۲.

مورد حساس: معکوس‌شدن باید «نرم» باشد (زاویه پرش نمی‌کند)، هشدار دقیقاً
۱.۵ ثانیه قبل آغاز شود، callbackها یک‌بار در هر چرخه صدا زده شوند و
پس از معکوس‌شدن بازی بدون توقف ادامه یابد.
"""

import pytest

from src.constants import REVERSAL_WARNING_TIME
from src.core.wheel import Wheel


class CallbackSpy:
    """ثبت فراخوانی callbackها برای assert دقیق."""

    def __init__(self):
        self.warning_calls = 0
        self.reversal_calls = 0

    def on_warning(self):
        self.warning_calls += 1

    def on_reversal(self):
        self.reversal_calls += 1


@pytest.fixture
def reversed_wheel():
    """چرخ با معکوس‌شدن هر ۲ ثانیه و هشدار ۰.۵ ثانیه‌ای — سریع برای تست."""
    wheel = Wheel(rotation_speed=90.0, num_slots=4)
    spy = CallbackSpy()
    wheel.setup_reversal(enabled=True, interval=2.0, warning_time=0.5,
                         on_reversal=spy.on_reversal,
                         on_warning=spy.on_warning)
    return wheel, spy


class TestReversalMechanics:
    def test_no_reversal_when_disabled(self):
        """چرخ بدون معکوس‌شدن هرگز جهت عوض نمی‌کند (tierهای ۱–۹)."""
        wheel = Wheel(rotation_speed=60.0)
        spy = CallbackSpy()
        wheel.setup_reversal(enabled=False)
        for _ in range(100):
            wheel.update(0.1)
        assert wheel.rotation_direction == 1
        assert wheel.warning_active is False
        assert spy.reversal_calls == 0

    def test_direction_flips_after_interval(self, reversed_wheel):
        """پس از سپری شدن interval دقیقاً یک‌بار جهت معکوس می‌شود."""
        wheel, spy = reversed_wheel
        wheel.update(1.0)   # هنوز نه هشدار نه معکوس
        assert wheel.rotation_direction == 1
        assert wheel.warning_active is False

        wheel.update(0.6)   # مجموع ۱.۶s ≥ ۱.۵ → هشدار روشن
        assert wheel.warning_active is True
        assert wheel.rotation_direction == 1  # هنوز معکوس نشده

        wheel.update(0.5)   # مجموع ۲.۱s ≥ ۲.۰ → معکوس
        assert wheel.rotation_direction == -1
        assert wheel.warning_active is False
        assert spy.reversal_calls == 1

    def test_warning_timing_matches_spec(self):
        """هشدار دقیقاً ۱.۵ ثانیه مانده به معکوس‌شدن شروع می‌شود (سند فاز ۲).

        برای حذف نویز اعشاری از dt = ۰.۱۲۵ (یک‌هشتم — دقیقاً قابل نمایش
        در float) استفاده می‌شود: ۶۸ × ۰.۱۲۵ = ۸.۵ دقیقاً.
        """
        wheel = Wheel(rotation_speed=100.0)
        wheel.setup_reversal(enabled=True, interval=10.0,
                             warning_time=REVERSAL_WARNING_TIME)
        for _ in range(67):  # ۸.۳۷۵ ثانیه — هنوز بدون هشدار
            wheel.update(0.125)
        assert wheel.warning_active is False
        wheel.update(0.125)  # ۸.۵ ثانیه = ۱۰ − ۱.۵
        assert wheel.warning_active is True
        assert wheel.warning_time_left == pytest.approx(1.5, abs=0.01)

    def test_warning_fires_once_per_cycle(self, reversed_wheel):
        """callback هشدار در هر چرخه فقط یک‌بار صدا زده می‌شود."""
        wheel, spy = reversed_wheel
        for _ in range(60):  # ۶ ثانیه = ۳ چرخه کامل
            wheel.update(0.1)
        assert spy.reversal_calls == 3
        assert spy.warning_calls == 3

    def test_reversal_is_smooth_angle_continuous(self, reversed_wheel):
        """معکوس‌شدن پرش زاویه ندارد — طبق شبه‌کد سند، چرخش قدم جاری با جهت
        قبلی اعمال و سپس جهت معکوس می‌شود (قدم بعدی با جهت جدید ادامه می‌یابد)."""
        wheel, _ = reversed_wheel
        wheel.update(1.9)            # لحظه قبل از معکوس — زاویه ۱۷۱°
        angle_before = wheel.current_angle
        wheel.update(0.15)           # عبور از مرز معکوس‌شدن
        # چرخش این قدم با جهت قدیم (+۱) و از این پس جهت جدید:
        expected = (angle_before + 90.0 * 1 * 0.15) % 360.0
        assert wheel.current_angle == pytest.approx(expected, abs=0.5)
        assert wheel.rotation_direction == -1

    def test_game_continues_after_reversal(self, reversed_wheel):
        """پس از معکوس‌شدن، چرخش ادامه دارد و وضعیت پایدار است (DoD فاز ۲)."""
        wheel, _ = reversed_wheel
        for _ in range(100):  # ۱۰ ثانیه = ۵ بار معکوس
            wheel.update(0.1)
        assert 0.0 <= wheel.current_angle < 360.0
        assert wheel.warning_active in (True, False)  # حالت معتبر
        assert wheel.time_since_last_reversal < 2.0

    def test_angle_stays_normalized_with_reversal(self, reversed_wheel):
        """زاویه پس از هزاران قدم معکوس‌دار همیشه ۰..۳۶۰ می‌ماند."""
        wheel, _ = reversed_wheel
        for _ in range(2000):
            wheel.update(0.016)  # شبیه‌سازی ۶۰ FPS
        assert 0.0 <= wheel.current_angle < 360.0

    def test_dt_independence_with_reversal(self):
        """تقسیم‌بندی مختلف dt وقتی مرز معکوس دقیقاً روی مرز قدم بیفتد،
        نتیجه یکسان می‌دهد (interval = ۱.۰ ثانیه؛ مقسوم‌علیه‌های دقیق ۰.۲۵/۰.۵/۱)."""
        def build():
            w = Wheel(rotation_speed=60.0)
            w.setup_reversal(enabled=True, interval=1.0, warning_time=0.2)
            return w

        w1 = build()
        for _ in range(4):
            w1.update(0.25)   # ۴ قدم ۰.۲۵ ثانیه‌ای

        w2 = build()
        for _ in range(2):
            w2.update(0.5)    # ۲ قدم ۰.۵ ثانیه‌ای

        w3 = build()
        w3.update(1.0)        # یک قدم بلند

        # هر سه: پس از ۱ ثانیه معکوس شده‌اند و زاویه یکسان دارند
        for w in (w1, w2, w3):
            assert w.rotation_direction == -1
            assert w.current_angle == pytest.approx(60.0, abs=1e-9)

    def test_setup_resets_cycle_state(self, reversed_wheel):
        """پیکربندی مجدد (مرحله تازه) تایمر و هشدار را صفر می‌کند."""
        wheel, spy = reversed_wheel
        wheel.update(1.8)
        assert wheel.warning_active is True
        wheel.setup_reversal(enabled=True, interval=5.0, warning_time=1.5)
        assert wheel.time_since_last_reversal == 0.0
        assert wheel.warning_active is False
        assert wheel.reversal_interval == 5.0
        assert spy.reversal_calls == 0

    def test_callback_exception_does_not_crash(self, reversed_wheel):
        """خطای callback (مثلاً فاز ۴ صدا) هرگز گیم‌پلی را نمی‌شکند."""
        wheel, _ = reversed_wheel

        def broken():
            raise RuntimeError("صدا در دسترس نیست")

        wheel.on_reversal_callback = broken
        wheel.on_warning_callback = broken
        for _ in range(30):  # ۳ ثانیه — چند معکوس با callback خراب
            wheel.update(0.1)
        assert wheel.rotation_direction in (1, -1)
