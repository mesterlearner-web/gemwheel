"""فاز ۶ — بازبینی پیش از انتشار: تست‌های رگرسیون باگ‌های پیدا‌شده.

* بخش «headless»: tests/support/headless_checks.py را در یک subprocess با
  شبیه‌ساز Kivy (tests/support/kivy_stub.py) اجرا می‌کند و هر بررسی را جداگانه
  گزارش می‌دهد. شبیه‌ساز تقریبی از Kivy است؛ جایگزین تست روی دستگاه نیست.
  (subprocess برای این است که با Kivy واقعی در همان جلسه pytest تداخل نکند.)
* بخش storage/progression: منطق خالص — بدون Kivy.
* بخش release: تنظیمات ساخت/CI که گوگل پلی ۲۰۲۶ می‌خواهد.
"""
import ast
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tests" / "support" / "headless_checks.py"

from src.core.progression import (check_daily_challenge,  # noqa: E402
                                  get_today_challenge,
                                  update_daily_challenge_progress)
from src.storage import StorageManager  # noqa: E402

# ---------------------------------------------------------------- headless
_RESULTS = {}


def _headless():
    if not _RESULTS:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GEMWHEEL_")}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        proc = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True,
                              text=True, timeout=180, env=env, cwd=str(ROOT))
        marker = "RESULTS_JSON="
        assert marker in proc.stdout, "headless_checks failed:\n" + proc.stderr[-2000:]
        line = proc.stdout[proc.stdout.index(marker) + len(marker):].splitlines()[0]
        _RESULTS.update(json.loads(line))
    return _RESULTS


HEADLESS_CHECKS = [
    "storage_uses_user_data_dir",                       # مسیر ذخیره = user_data_dir
    "extra_lives_survive_startup",                      # جان اضافه در ساخت اولیه هدر نمی‌رود
    "extra_lives_applied_on_first_start_game",
    "hud_and_particles_stay_attached_after_level_load",  # HUD نامرئی نشود
    "hud_labels_fit_to_text",                           # متن‌ها وسط صفحه روی هم نیفتند
    "gameplay_nav_is_wired",                            # صفحه برد/باخت/داستان/لیدربورد
    "gems_orbit_with_wheel_and_match_collision_angle",  # جواهر روی محیط چرخ می‌چرخد
    "reversal_warning_fires_on_gameplay_screen",
    "wheel_rotates_on_gameplay_screen",
    "no_reversal_warning_while_on_menu",                # صدا/لرزش روی منو نه
    "wheel_frozen_while_on_menu",
    "frame_dt_is_clamped",
    "screen_shake_moves_scene_then_returns",
    "shake_reset_on_level_load",
    "win_goes_through_nav_screen",
    "win_records_leaderboard",
    "win_unlocks_next_level",
    "lose_goes_through_nav_screen",
    "pause_exit_to_menu_navigates",
    "on_pause_returns_true",                            # False = بستن اپ هنگام Home/تماس
    "on_pause_auto_pauses_running_game",
    "on_pause_ok_when_not_playing",
]


def _make(name):
    def test():
        ok, detail = _headless()[name]
        assert ok, detail
    test.__name__ = "test_headless_" + name
    return test


for _name in HEADLESS_CHECKS:
    globals()["test_headless_" + _name] = _make(_name)


def test_headless_every_check_ran_and_nothing_crashed():
    results = _headless()
    assert [k for k in results if k.endswith("_crashed")] == []
    assert set(HEADLESS_CHECKS) <= set(results)


# ---------------------------------------------------------------- storage
@pytest.fixture
def sm(tmp_path):
    return StorageManager(data_dir=str(tmp_path))


def test_load_returns_independent_copies(sm):
    sm.add_coins(7)
    first = sm.load()
    first.clear()                       # تغییر نتیجه نباید کش را خراب کند
    assert sm.load() != {}
    assert sm.get_coins() == 7


def test_cache_sees_changes_made_by_another_instance(sm, tmp_path):
    assert sm.get_coins() == 0          # کش پر می‌شود
    StorageManager(data_dir=str(tmp_path)).add_coins(5)
    assert sm.get_coins() == 5


def test_save_invalidates_cache(sm):
    sm.add_coins(3)
    assert sm.get_coins() == 3
    sm.add_coins(4)
    assert sm.get_coins() == 7


def test_non_dict_json_falls_back_to_defaults(sm):
    sm.add_coins(9)
    Path(sm.save_path).write_text("[1, 2, 3]", encoding="utf-8")
    assert sm.get_coins() == 0          # قبلاً AttributeError → کرش در هر شروع


def test_garbage_file_falls_back_to_defaults(sm):
    sm.add_coins(9)
    Path(sm.save_path).write_text("{not json", encoding="utf-8")
    assert sm.get_coins() == 0


def test_save_fsync_only_when_durable(sm, monkeypatch):
    calls = []
    real = os.fsync
    monkeypatch.setattr(os, "fsync", lambda fd: (calls.append(fd), real(fd))[1])
    sm.save(sm.load(), durable=False)
    assert calls == []
    sm.save(sm.load())
    assert len(calls) == 1
    assert sm.load() is not None        # فایل خوانا و کامل است


def test_live_challenge_progress_saves_without_fsync(tmp_path, monkeypatch):
    """هر شکستن جواهر نباید یک fsync روی رشته UI بزند."""
    chosen = None
    for day in range(1, 29):
        manager = StorageManager(data_dir=str(tmp_path / f"d{day}"))
        today = date(2026, 10, day)
        challenge = get_today_challenge(today)
        if challenge["type"] in ("gem_total", "gem_streak"):
            check_daily_challenge(manager, today=today)   # چالش امروز ثبت شود
            chosen = (manager, today, challenge)
            break
    if chosen is None:
        pytest.skip("در تاریخ‌های نمونه چالش زنده‌ای نبود")
    manager, today, challenge = chosen
    flags = []
    real_save = manager.save
    monkeypatch.setattr(manager, "save",
                        lambda data, durable=True: (flags.append(durable),
                                                    real_save(data, durable=durable))[1])
    update_daily_challenge_progress(manager, challenge["type"], 1, today=today)
    assert flags and all(flag is False for flag in flags)


# ---------------------------------------------------------------- release
def _spec():
    return (ROOT / "buildozer.spec").read_text(encoding="utf-8")


def _value(key):
    match = re.search(r"^" + re.escape(key) + r"\s*=\s*(.+?)\s*$", _spec(), re.M)
    assert match, key + " در buildozer.spec نیست"
    return match.group(1)


def test_spec_targets_api_36_or_newer():
    assert int(_value("android.api")) >= 36      # الزام گوگل پلی از ۳۱ اوت ۲۰۲۶


def test_spec_ndk_supports_16kb_pages():
    major = int(re.match(r"\d+", _value("android.ndk")).group())
    assert major >= 28                           # r28+ = تراز ۱۶KB پیش‌فرض


def test_spec_uses_p4a_develop():
    assert _value("p4a.branch") == "develop"


def test_spec_matches_p4a_develop_python314_constraints():
    """p4a develop = پایتون رسمی ۳.۱۴ برای Android: API ≥ 24 و فقط ۶۴بیتی."""
    assert int(_value("android.minapi")) >= 24
    assert int(_value("android.ndk_api")) >= 24
    archs = [a.strip() for a in _value("android.archs").split(",")]
    assert archs == ["arm64-v8a"]


def test_spec_requirements_are_android_safe():
    reqs = [r.strip().lower() for r in _value("requirements").split(",")]
    assert "python-bidi==0.4.2" in reqs          # ≥0.5 افزونه Rust است
    assert "six" in reqs                         # وابستگی python-bidi 0.4.2
    assert "cython" not in reqs                  # ابزار میزبان، نه وابستگی اپ
    assert any(r.startswith("arabic-reshaper==") for r in reqs)
    assert any(r.startswith("kivy==2.3.1") for r in reqs)


def test_spec_has_no_unneeded_internet_permission():
    perms = _value("android.permissions")
    assert "VIBRATE" in perms and "INTERNET" not in perms


def test_requirements_txt_matches_spec_pins():
    text = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "python-bidi==0.4.2" in text and "kivy==2.3.1" in text


def test_ci_workflow_exists_and_signs_with_env_vars():
    path = ROOT / ".github" / "workflows" / "android-build.yml"
    text = path.read_text(encoding="utf-8")
    for needle in ("P4A_RELEASE_KEYSTORE", "P4A_RELEASE_KEYALIAS", "buildozer -v android",
                   "upload-artifact", "jarsigner -verify", "ANDROID_KEYSTORE"):
        assert needle in text, needle


def test_ci_workflow_follows_official_p4a_develop_recipe():
    """مستندات رسمی buildozer: develop → پایتون ۳.۱۴ + buildozer از git + cython==0.29.34."""
    text = (ROOT / ".github" / "workflows" / "android-build.yml").read_text(encoding="utf-8")
    build = text[text.index("  build:"):]
    for needle in ('python-version: "3.14"', "git+https://github.com/kivy/buildozer",
                   "cython==0.29.34", "legacy-cgi", "autopoint"):
        assert needle in build, needle


def test_ci_build_is_not_blocked_by_tests_and_triggers_on_main_or_master():
    text = (ROOT / ".github" / "workflows" / "android-build.yml").read_text(encoding="utf-8")
    build = text[text.index("  build:"):]
    assert "needs:" not in build                 # تست خراب نباید APK را متوقف کند
    assert "continue-on-error: true" in text     # job تست اطلاعاتی است
    assert "branches: [main, master]" in text
    assert "workflow_dispatch" in text


def test_gitignore_blocks_secrets_and_build_output():
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for needle in ("*.keystore", ".buildozer/", "bin/", "__pycache__/"):
        assert needle in text, needle


# ------------------------------------------------- هم‌نامی با ویجت‌های Kivy
# Builder قوانین kv را «بر اساس نام کلاس» (بدون حساسیت به حروف) روی کلاس و
# والدهایش اعمال می‌کند (kivy/lang/parser.py → ParserSelectorName.match). اگر
# کلاسی از خود پروژه مثلاً ProgressBar نام داشته باشد، قانون <ProgressBar> در
# style.kv روی آن اعمال می‌شود و خطای زمان اجرای
#   AttributeError: 'ProgressBar' object has no attribute 'max'
# می‌دهد (در بازی دیگری دیده شد). این تست از تکرار آن جلوگیری می‌کند.
KIVY_WIDGET_NAMES = {
    "Accordion", "AccordionItem", "ActionBar", "ActionButton", "ActionCheck",
    "ActionDropDown", "ActionGroup", "ActionItem", "ActionLabel",
    "ActionOverflow", "ActionPrevious", "ActionSeparator", "ActionToggleButton",
    "ActionView", "AnchorLayout", "AsyncImage", "BoxLayout", "Bubble",
    "BubbleButton", "Button", "Camera", "Carousel", "CheckBox", "CodeInput",
    "ColorPicker", "DropDown", "EffectWidget", "FileChooser", "FloatLayout",
    "GridLayout", "Image", "Label", "Layout", "ModalView", "PageLayout",
    "Popup", "ProgressBar", "RecycleView", "RelativeLayout", "RstDocument",
    "Scatter", "ScatterLayout", "Screen", "ScreenManager", "ScrollView",
    "Settings", "Slider", "Spinner", "SpinnerOption", "Splitter", "StackLayout",
    "StencilView", "Switch", "TabbedPanel", "TabbedPanelHeader",
    "TabbedPanelItem", "TextInput", "ToggleButton", "TreeView", "TreeViewLabel",
    "TreeViewNode", "Video", "VideoPlayer", "VKeyboard", "Widget",
}


def _factory_names():
    """اگر Kivy واقعی نصب است، همه کلاس‌های ثبت‌شده در Factory هم بررسی می‌شوند."""
    try:
        from kivy.factory import Factory
        return {str(name) for name in Factory.classes}
    except Exception:  # noqa: BLE001 — بدون Kivy/با شبیه‌ساز: فهرست ثابت کافی است
        return set()


def _project_classes(root):
    files = [Path(root) / "main.py"] + sorted((Path(root) / "src").rglob("*.py"))
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                yield node.name, path


def _shadowing_classes(root, extra=frozenset()):
    banned = {n.lower() for n in KIVY_WIDGET_NAMES | set(extra)}
    return sorted((name, str(Path(path).relative_to(root)))
                  for name, path in _project_classes(root)
                  if name.lower() in banned or name.lower().startswith("md"))


def test_no_project_class_shares_a_kivy_widget_name():
    assert _shadowing_classes(ROOT, _factory_names()) == []


def test_shadow_detector_catches_a_progressbar_class(tmp_path):
    """خود آشکارساز کار می‌کند (همان الگوی خطای گزارش‌شده)."""
    (tmp_path / "src").mkdir()
    (tmp_path / "main.py").write_text("class App:\n    pass\n", encoding="utf-8")
    (tmp_path / "src" / "w.py").write_text(
        "from kivy.uix.boxlayout import BoxLayout\n"
        "class progressBar(BoxLayout):\n    pass\n"
        "class MDThing:\n    pass\n"
        "class XpBar(BoxLayout):\n    pass\n", encoding="utf-8")
    found = [name for name, _ in _shadowing_classes(tmp_path)]
    assert found == ["MDThing", "progressBar"]


def test_project_kv_rules_only_target_project_classes():
    """قانون kv برای کلاس Kivy/KivyMD (مثلاً <Label>) همه نمونه‌ها را تغییر می‌دهد."""
    own = {name for name, _ in _project_classes(ROOT)}
    rules = []
    for path in [ROOT / "main.py"] + sorted((ROOT / "src").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "Builder.load_string" not in text:
            continue
        for match in re.finditer(r"^<([A-Za-z_][A-Za-z0-9_]*)(?:@\w+)?>:", text, re.M):
            rules.append(match.group(1))
    assert rules, "حداقل قانون <CoinDisplay> باید یافت شود"
    assert [r for r in rules if r not in own] == []


def test_project_does_not_use_progress_widgets():
    """بازی ProgressBar/MDProgressBar ندارد؛ اگر روزی اضافه شد باید max/value آگاهانه تنظیم شود."""
    for path in [ROOT / "main.py"] + sorted((ROOT / "src").rglob("*.py")):
        assert "ProgressBar" not in path.read_text(encoding="utf-8"), str(path)

