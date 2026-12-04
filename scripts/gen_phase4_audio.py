# -*- coding: utf-8 -*-
"""تولید صداهای نهایی فاز ۴ — سند (وظیفه ۶): OGG ۹۶kbps، هر افکت ≤ ۵۰KB.

هر افکت با numpy سنتز می‌شود (بدون وابستگی به فایل بیرونی) و با ffmpeg به
OGG (libvorbis، مونو، ۲۲۰۵۰Hz، ۹۶kbps) تبدیل می‌شود:
    shoot / break_gem / error / warning / click / win / lose / reward
موسیقی پس‌زمینه: قطعه ۳۰ ثانیه‌ای محیطی با لوپ بی‌درز (crossfade).

اجرا:  python scripts/gen_phase4_audio.py
"""

import os
import subprocess
import sys
import wave

import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX_DIR = os.path.join(BASE, "assets", "sounds", "sfx")
MUSIC_DIR = os.path.join(BASE, "assets", "sounds", "music")
TMP_DIR = os.path.join(BASE, "assets", "sounds", "_tmp")
SR = 22050  # نرخ نمونه‌برداری — سند: کاهش ۴۴۱۰۰ → ۲۲۰۵۰


def write_wav(name, data, sr=SR):
    """نوشتن WAV مونو ۱۶-بیتی."""
    path = os.path.join(TMP_DIR, name + ".wav")
    data = np.clip(data, -1.0, 1.0)
    with wave.open(path, "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        frames = (data * 32767.0).astype("<i2")
        f.writeframes(frames.tobytes())
    return path


def wav_to_ogg(wav_path, ogg_path, q=4):
    """تبدیل WAV → OGG (libvorbis مونو — سند فاز ۴).

    نکته: در مونو/۲۲۰۵۰Hz حالت بیت‌ریت ثابت (‎-b:a 96k‎) توسط libvorbis رد
    می‌شود؛ حالت کیفیت (‎-q:a 4‎) معادل ~۹۶kbps مونو خروجی می‌دهد.
    """
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path,
         "-c:a", "libvorbis", "-q:a", str(q), "-ar", str(SR), "-ac", "1",
         ogg_path],
        check=True)


def sine(freq, dur, sr=SR, phase=0.0):
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    return np.sin(2 * np.pi * freq * t + phase)


# ---------------------------------------------------------------- افکت‌ها
def gen_shoot():
    """شلیک — سویش نویز + سقوط سریع فرکانس (۱۳۰ms)."""
    dur = 0.13
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = np.random.default_rng(7).uniform(-1, 1, n)
    # فیلتر ساده: تفاضل برای حذف بیس
    noise = np.diff(noise, prepend=0.0)
    sweep = np.sin(2 * np.pi * (900 - 500 * t / dur) * t)
    amp = np.exp(-t * 28)
    return (0.55 * noise * amp + 0.45 * sweep * amp) * 0.9


def gen_break_gem():
    """شکستن جواهر — چایم شیشه‌ای سه‌پارشی + ترنزینت (۲۸۰ms)."""
    dur = 0.28
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    out = np.zeros(n)
    for f, a, dec in ((2093, 0.50, 26), (2637, 0.32, 30), (3136, 0.22, 34)):
        out += a * np.sin(2 * np.pi * f * t + 0.13 * f) * np.exp(-t * dec)
    # کلیک شروع (ترنزینت شیشه)
    click_n = int(SR * 0.012)
    out[:click_n] += np.random.default_rng(3).uniform(-0.5, 0.5, click_n) \
        * np.exp(-np.linspace(0, 6, click_n))
    return out * 0.85


def gen_error():
    """خطا — باز پایین دوبار (الگوی ناراحت، ۳۲۰ms)."""
    seg = []
    for f in (165, 128):
        n = int(SR * 0.13)
        t = np.linspace(0, 0.13, n, endpoint=False)
        tone = np.sign(np.sin(2 * np.pi * f * t)) * 0.35   # مربع نرم
        tone = tone + 0.4 * np.sin(2 * np.pi * f * t)       # بدنه
        tone *= np.exp(-t * 18)
        seg.append(tone)
        seg.append(np.zeros(int(SR * 0.03)))
    return np.concatenate(seg) * 0.95


def gen_warning():
    """هشدار معکوس‌شدن — دو-تُن متناوب ۸۸۰/۶۶۰ (۴۵۰ms)."""
    out = []
    for f in (880, 660, 880, 660):
        seg_n = int(SR * 0.1)
        t = np.linspace(0, 0.1, seg_n, endpoint=False)
        tone = np.sin(2 * np.pi * f * t) * np.exp(-t * 10)
        out.append(tone)
    return np.concatenate(out) * 0.8


def gen_click():
    """کلیک UI — تیک کوتاه + بدنه ملایم (۷۰ms)."""
    dur = 0.07
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    tick = np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 140)
    body = np.sin(2 * np.pi * 700 * t) * np.exp(-t * 60) * 0.4
    return (tick + body) * 0.85


def gen_win():
    """برد — آرپژ بالارونده ماژور (۹۰۰ms)."""
    notes = (523.25, 659.25, 783.99, 1046.5)   # C5 E5 G5 C6
    total = int(SR * 0.9)
    out = np.zeros(total)
    for i, f in enumerate(notes):
        start = int(SR * 0.13 * i)
        dur = 0.55
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        tone = (np.sin(2 * np.pi * f * t)
                + 0.35 * np.sin(2 * np.pi * f * 2 * t)) \
            * np.exp(-t * 5.5) * 0.5
        end = min(total, start + n)
        out[start:end] += tone[:end - start]
    return out * 0.95


def gen_lose():
    """باخت — فرود ملایم مینور (۸۰۰ms) — حس «بازی-تمام»، نه تنبیه."""
    notes = (392.0, 329.6, 261.6)              # G4 E4 C4
    total = int(SR * 0.8)
    out = np.zeros(total)
    for i, f in enumerate(notes):
        start = int(SR * 0.17 * i)
        dur = 0.5
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        vib = 1.0 + 0.006 * np.sin(2 * np.pi * 5 * t)
        tone = np.sin(2 * np.pi * f * vib * t) * np.exp(-t * 4.5) * 0.5
        end = min(total, start + n)
        out[start:end] += tone[:end - start]
    return out * 0.9


def gen_reward():
    """جایزه — کوین کلاسیک دو-پله (۴۰۰ms)."""
    total = int(SR * 0.4)
    out = np.zeros(total)
    for i, f in enumerate((987.8, 1318.5)):    # B5 → E6
        start = int(SR * 0.09 * i)
        dur = 0.3 if i else 0.1
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        tone = np.sin(2 * np.pi * f * t) * np.exp(-t * (9 if i else 14)) * 0.55
        end = min(total, start + n)
        out[start:end] += tone[:end - start]
    return out * 0.95


# ---------------------------------------------------------------- موسیقی
def gen_background():
    """موسیقی محیطی ۳۰ ثانیه‌ای با لوپ بی‌درز (آرپژ ملایم Am-F-C-G)."""
    dur = 30.0
    total = int(SR * dur)
    t = np.linspace(0, dur, total, endpoint=False)
    out = np.zeros(total)
    chords = ((220.0, 261.63, 329.63), (174.61, 220.0, 261.63),
              (130.81, 164.81, 196.0), (196.0, 246.94, 293.66))
    seg = dur / 4.0
    for ci, chord in enumerate(chords):
        start, end = int(SR * ci * seg), int(SR * (ci + 1) * seg)
        ct = t[start:end] - ci * seg
        pad = np.zeros(end - start)
        for k, f in enumerate(chord):
            pad += np.sin(2 * np.pi * f * ct + ci + k) * (0.16 - 0.03 * k)
        # زیر-آرپژ ملایم
        arp_notes = (chord[2] * 2, chord[1] * 2, chord[2] * 2, chord[0] * 2)
        step = seg / 8.0
        for si in range(8):
            f = arp_notes[si % 4]
            s0 = int(SR * si * step)
            s1 = min(end - start, int(SR * (si * step + step * 0.9)))
            if s1 <= s0:
                continue
            at = ct[s0:s1] - si * step
            pad[s0:s1] += np.sin(2 * np.pi * f * at) * np.exp(-at * 2.2) * 0.10
        # پوشش لبه هر بخش برای پیوستگی
        pad *= 0.5 + 0.5 * np.sin(np.pi * np.linspace(0, 1, end - start)) ** 0.5
        out[start:end] += pad
    # هارمونیک بسیار ملایم برای پر شدن فضا
    out += 0.02 * np.sin(2 * np.pi * 110.0 * t + np.sin(2 * np.pi * 0.1 * t))
    # لوپ بی‌درز: crossfade ثانیه آخر با ثانیه اول
    fade = int(SR * 1.0)
    head, tail = out[:fade].copy(), out[-fade:].copy()
    w = np.linspace(0, 1, fade)
    out = out[:-fade]
    out[:fade] = out[:fade] * w + tail * (1 - w)
    out[:fade] += head * (1 - w)
    peak = np.max(np.abs(out))
    return out / peak * 0.72


SFX = {
    "shoot": gen_shoot,
    "break_gem": gen_break_gem,
    "error": gen_error,
    "warning": gen_warning,
    "click": gen_click,
    "win": gen_win,
    "lose": gen_lose,
    "reward": gen_reward,
}


def main():
    os.makedirs(TMP_DIR, exist_ok=True)
    os.makedirs(SFX_DIR, exist_ok=True)
    os.makedirs(MUSIC_DIR, exist_ok=True)
    for name, gen in SFX.items():
        wav = write_wav(name, gen())
        ogg = os.path.join(SFX_DIR, name + ".ogg")
        wav_to_ogg(wav, ogg)
        size = os.path.getsize(ogg)
        assert size <= 50 * 1024, f"{name}.ogg بزرگ‌تر از ۵۰KB: {size}"
        print(f"  sfx/{name}.ogg  {size/1024:.1f} KB")
    wav = write_wav("background", gen_background())
    ogg = os.path.join(MUSIC_DIR, "background.ogg")
    wav_to_ogg(wav, ogg)
    print(f"  music/background.ogg  {os.path.getsize(ogg)/1024:.1f} KB")
    # پاک‌سازی WAVهای موقت
    for f in os.listdir(TMP_DIR):
        os.remove(os.path.join(TMP_DIR, f))
    os.rmdir(TMP_DIR)
    print("OK — همه صداها تولید شد")


if __name__ == "__main__":
    sys.exit(main())
