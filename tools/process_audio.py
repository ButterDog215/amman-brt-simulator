#!/usr/bin/env python3
"""
tools/process_audio.py
Hybrid King Long XMQ6127AGW + Otokar Kent C audio extraction, filtering,
seamless equal-power loop stitching, loudness mastering, chime synthesis,
and 6-cylinder 4-stroke diesel FFT base-RPM estimation pipeline.

Outputs 11 Roblox-ready 44.1 kHz Mono .ogg (libvorbis -q:a 5) files and
audio_manifest.json into tools/audio_out/.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

try:
    import numpy as np  # type: ignore

    HAS_NUMPY = True
except ImportError:
    np = None  # type: ignore
    HAS_NUMPY = False

try:
    import scipy  # type: ignore

    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False


SAMPLE_RATE = 44100
LOOP_CROSSFADE_SEC = 0.35
LOOP_TARGET_LUFS = -16.0
ONESHOT_TARGET_LUFS = -14.0

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
RAW_DIR = TOOLS_DIR / "audio_raw"
OUT_DIR = TOOLS_DIR / "audio_out"

SOURCES: dict[str, dict[str, str]] = {
    "otokar": {
        "url": "https://www.youtube.com/watch?v=XPiYeC2oKzA",
        "label": "Source A (Otokar Kent C12)",
    },
    "kinglong": {
        "url": "https://www.youtube.com/watch?v=hFbrE7SVQug",
        "label": "Source B (King Long XMQ6127AGW)",
    },
}

RAW_EXTENSIONS = (".mp4", ".m4a", ".webm", ".opus", ".ogg", ".mp3", ".wav", ".mkv")

LOOP_SPECS: list[dict[str, Any]] = [
    {
        "filename": "kl_engine_idle.ogg",
        "source": "otokar",
        "ss": 8.0,
        "t": 6.5,
        "filter": "highpass=f=35,lowpass=f=600",
        "fft_band_hz": (25.0, 55.0),
        "description": "Warm insulated parked diesel idle",
    },
    {
        "filename": "kl_engine_cruise.ogg",
        "source": "kinglong",
        "ss": 44.0,
        "t": 4.5,
        "filter": "highpass=f=35,lowpass=f=550",
        "fft_band_hz": (45.0, 105.0),
        "description": "Steady cruise diesel drone (gear scream stripped)",
    },
    {
        "filename": "kl_engine_load.ogg",
        "source": "kinglong",
        "ss": 155.0,
        "t": 5.0,
        "filter": "highpass=f=35,lowpass=f=700",
        "fft_band_hz": (55.0, 125.0),
        "description": "Full-throttle / uphill 6-cyl diesel roar",
    },
    {
        "filename": "kl_trans_whine.ogg",
        "source": "kinglong",
        "ss": 110.0,
        "t": 3.5,
        "filter": "highpass=f=400,lowpass=f=2400",
        "fft_band_hz": None,
        "description": "Clean ZF decel whine (bandpass 400-2400 Hz)",
    },
]

ONESHOT_SPECS: list[dict[str, Any]] = [
    {
        "filename": "kl_air_hiss.ogg",
        "source": "otokar",
        "ss": 33.8,
        "t": 1.3,
        "filter": "highpass=f=120",
        "fade_in_ms": 12.0,
        "fade_out_ms": 25.0,
        "trim_db": -44.0,
        "description": "Pneumatic air brake / parking brake / ECAS kneel release hiss",
    },
    {
        "filename": "kl_door_open.ogg",
        "source": "otokar",
        "ss": 71.0,
        "t": 4.0,
        "filter": "lowpass=f=3200",
        "fade_in_ms": 15.0,
        "fade_out_ms": 150.0,
        "trim_db": -46.0,
        "description": "Warning beeps + pneumatic hiss + door glide open",
    },
    {
        "filename": "kl_door_close.ogg",
        "source": "otokar",
        "ss": 75.8,
        "t": 3.6,
        "filter": "lowpass=f=3200",
        "fade_in_ms": 15.0,
        "fade_out_ms": 25.0,
        "trim_db": -46.0,
        "description": "Warning beeps + pneumatic hiss + tight latch close",
    },
    {
        "filename": "kl_pothole_thud.ogg",
        "source": "kinglong",
        "ss": 19.0,
        "t": 0.85,
        "filter": "highpass=f=28,lowpass=f=320",
        "fade_in_ms": 10.0,
        "fade_out_ms": 25.0,
        "trim_db": -42.0,
        "description": "Hollow suspension bump / pothole body thud (zero metal rattle)",
    },
]


def find_executable(name: str) -> str | None:
    """Locate an executable on PATH or common Windows WinGet link directories."""
    found = shutil.which(name)
    if found:
        return found
    local_app = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        Path(local_app) / "Microsoft" / "WinGet" / "Links" / f"{name}.exe",
        Path(local_app) / "Microsoft" / "WinGet" / "Links" / name,
    ]
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    # Also scan WinGet Packages directory for nested bin/ executables
    winget_pkgs = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
    if winget_pkgs.is_dir():
        for match in winget_pkgs.rglob(f"{name}.exe"):
            if match.is_file():
                return str(match)
    return None


def run_cmd(cmd: list[str], capture: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        err_tail = (result.stderr or "")[-1200:]
        raise RuntimeError(f"Command failed ({result.returncode}): {' '.join(cmd)}\n{err_tail}")
    return result


def find_cached_raw(source_key: str) -> Path | None:
    for ext in RAW_EXTENSIONS:
        cand = RAW_DIR / f"{source_key}{ext}"
        if cand.is_file() and cand.stat().st_size > 1024:
            return cand
    return None


def ensure_sources(yt_dlp_bin: str | None) -> dict[str, Path]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    resolved: dict[str, Path] = {}
    missing: list[str] = []

    for key, info in SOURCES.items():
        cached = find_cached_raw(key)
        if cached:
            print(f"[cache] {info['label']} -> {cached.name}")
            resolved[key] = cached
            continue

        if yt_dlp_bin:
            print(f"[download] {info['label']} ({info['url']}) ...")
            out_tmpl = str(RAW_DIR / f"{key}.%(ext)s")
            deno_bin = find_executable("deno")
            attempts: list[tuple[str, list[str]]] = [
                ("edge cookies", ["--cookies-from-browser", "edge"]),
                ("chrome cookies", ["--cookies-from-browser", "chrome"]),
                ("firefox cookies", ["--cookies-from-browser", "firefox"]),
                ("no cookies", []),
            ]
            last_err = ""
            for label, extra_args in attempts:
                cmd = [yt_dlp_bin]
                if deno_bin:
                    cmd.extend(["--js-runtimes", f"deno:{deno_bin}"])
                cmd.extend(extra_args)
                cmd.extend([
                    "-f",
                    "bestaudio/best",
                    "--no-playlist",
                    "-o",
                    out_tmpl,
                    info["url"],
                ])
                try:
                    run_cmd(cmd, capture=True)
                    cached = find_cached_raw(key)
                    if cached:
                        print(f"[ok] Saved {cached.name} via {label} ({cached.stat().st_size / 1_048_576:.2f} MB)")
                        resolved[key] = cached
                        break
                except RuntimeError as exc:
                    err_lines = [ln.strip() for ln in exc.args[0].splitlines() if ln.strip()]
                    last_err = err_lines[-1] if err_lines else str(exc)
                    print(f"[retry] {key} ({label}): {last_err}")
            if key not in resolved:
                missing.append(key)
        else:
            missing.append(key)

    if missing:
        print("\n[BLOCKED] Missing raw source audio (yt-dlp unavailable or gated by YouTube anti-bot check).")
        print("Download the missing source(s) manually in your browser and save them in tools/audio_raw/:")
        for key in missing:
            info = SOURCES[key]
            print(f"  - {info['url']}  ->  tools/audio_raw/{key}.mp4  (or .m4a/.webm/.mp3)")
        print("Then re-run: python tools/process_audio.py")
        sys.exit(1)

    return resolved


def read_wav_mono(path: Path) -> list[float]:
    with wave.open(str(path), "rb") as wf:
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2:
            raise ValueError(f"Expected 16-bit mono WAV at {path}")
        raw = wf.readframes(wf.getnframes())
    count = len(raw) // 2
    ints = struct.unpack(f"<{count}h", raw)
    return [v / 32768.0 for v in ints]


def write_wav_mono(path: Path, samples: list[float], sample_rate: int = SAMPLE_RATE) -> None:
    clamped = [max(-1.0, min(1.0, s)) for s in samples]
    ints = [int(round(s * 32767.0)) for s in clamped]
    raw = struct.pack(f"<{len(ints)}h", *ints)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(raw)


def equal_power_loop_stitch(samples: list[float], xfade_sec: float = LOOP_CROSSFADE_SEC) -> list[float]:
    xfade_n = int(round(xfade_sec * SAMPLE_RATE))
    if len(samples) <= xfade_n * 2:
        raise ValueError("Clip too short for equal-power loop crossfade.")
    loop_len = len(samples) - xfade_n
    out = list(samples[:loop_len])
    tail = samples[loop_len:]
    half_pi = math.pi * 0.5
    for i in range(xfade_n):
        theta = (i / max(xfade_n - 1, 1)) * half_pi
        out[i] = out[i] * math.sin(theta) + tail[i] * math.cos(theta)
    return out


def trim_silence_and_fade(
    samples: list[float],
    trim_db: float,
    fade_in_ms: float,
    fade_out_ms: float,
) -> list[float]:
    thresh = 10.0 ** (trim_db / 20.0)
    pad = int(round(0.015 * SAMPLE_RATE))
    first = 0
    last = len(samples) - 1
    for i, s in enumerate(samples):
        if abs(s) >= thresh:
            first = max(0, i - pad)
            break
    for i in range(len(samples) - 1, -1, -1):
        if abs(samples[i]) >= thresh:
            last = min(len(samples) - 1, i + pad)
            break
    if last <= first + int(0.05 * SAMPLE_RATE):
        trimmed = list(samples)
    else:
        trimmed = list(samples[first : last + 1])

    fi_n = min(int(round((fade_in_ms / 1000.0) * SAMPLE_RATE)), len(trimmed) // 3)
    fo_n = min(int(round((fade_out_ms / 1000.0) * SAMPLE_RATE)), len(trimmed) // 2)
    for i in range(fi_n):
        gain = 0.5 * (1.0 - math.cos(math.pi * i / max(fi_n, 1)))
        trimmed[i] *= gain
    for i in range(fo_n):
        idx = len(trimmed) - 1 - i
        gain = 0.5 * (1.0 - math.cos(math.pi * i / max(fo_n, 1)))
        trimmed[idx] *= gain
    return trimmed


def measure_integrated_lufs(ffmpeg_bin: str, wav_path: Path, target_lufs: float) -> float | None:
    cmd = [
        ffmpeg_bin,
        "-hide_banner",
        "-i",
        str(wav_path),
        "-af",
        f"loudnorm=I={target_lufs}:TP=-1.5:LRA=7:print_format=json",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    stderr = proc.stderr or ""
    match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        val = float(data["input_i"])
        if math.isfinite(val) and val > -70.0:
            return val
    except (ValueError, KeyError, json.JSONDecodeError):
        return None
    return None


def encode_normalized_ogg(
    ffmpeg_bin: str,
    wav_path: Path,
    ogg_path: Path,
    target_lufs: float,
    static_gain_only: bool,
) -> float:
    """Loudness-normalize WAV to target LUFS and encode as 44.1 kHz Mono OGG (-q:a 5)."""
    measured = measure_integrated_lufs(ffmpeg_bin, wav_path, target_lufs)
    if measured is not None:
        gain_db = max(-24.0, min(28.0, target_lufs - measured))
    else:
        # Short clips (< ~400 ms) can return -inf from EBU R128 integrated gating;
        # fall back to RMS-based gain targeting target_lufs.
        samples = read_wav_mono(wav_path)
        rms = math.sqrt(sum(s * s for s in samples) / max(len(samples), 1))
        rms_db = 20.0 * math.log10(max(rms, 1e-6))
        gain_db = max(-24.0, min(28.0, target_lufs - rms_db))

    if static_gain_only:
        # Static gain + gentle true-peak safety limiter preserves seamless loop boundaries
        af = f"volume={gain_db:.2f}dB,alimiter=limit=0.89:attack=2:release=40:level=false"
    else:
        af = f"volume={gain_db:.2f}dB,alimiter=limit=0.89:attack=1:release=30:level=false"

    cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(wav_path),
        "-af",
        af,
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        "1",
        "-c:a",
        "libvorbis",
        "-q:a",
        "5",
        str(ogg_path),
    ]
    run_cmd(cmd)
    return gain_db


def probe_duration_sec(ffprobe_bin: str | None, ffmpeg_bin: str, path: Path) -> float:
    if ffprobe_bin:
        proc = subprocess.run(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        try:
            return round(float(proc.stdout.strip()), 3)
        except ValueError:
            pass
    # Fallback via ffmpeg decode to temp wav
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "probe.wav"
        run_cmd([ffmpeg_bin, "-y", "-loglevel", "error", "-i", str(path), "-ar", str(SAMPLE_RATE), "-ac", "1", str(tmp)])
        with wave.open(str(tmp), "rb") as wf:
            return round(wf.getnframes() / wf.getframerate(), 3)


def synth_validator_beep() -> list[float]:
    """Crisp short NFC card-tap chirp (2400 Hz, 90 ms clean envelope)."""
    dur = 0.090
    n = int(round(dur * SAMPLE_RATE))
    attack_n = int(round(0.004 * SAMPLE_RATE))
    release_n = int(round(0.018 * SAMPLE_RATE))
    out: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        if i < attack_n:
            env = 0.5 * (1.0 - math.cos(math.pi * i / max(attack_n, 1)))
        elif i >= n - release_n:
            rem = n - 1 - i
            env = 0.5 * (1.0 - math.cos(math.pi * rem / max(release_n, 1)))
        else:
            env = 1.0
        sig = math.sin(2.0 * math.pi * 2400.0 * t) + 0.06 * math.sin(2.0 * math.pi * 4800.0 * t)
        out.append(0.55 * env * sig)
    return out


def synth_stop_chime() -> list[float]:
    """Clean soft two-tone transit ding-dong (880 Hz then 660 Hz, warm bell decay, ~0.9 s)."""
    dur = 0.90
    n = int(round(dur * SAMPLE_RATE))
    notes = [
        (0.00, 880.0, 5.5),
        (0.32, 660.0, 4.6),
    ]
    out = [0.0] * n
    for start_s, freq, decay in notes:
        start_i = int(round(start_s * SAMPLE_RATE))
        attack_n = int(round(0.006 * SAMPLE_RATE))
        for i in range(start_i, n):
            dt = (i - start_i) / SAMPLE_RATE
            atk = 1.0 if (i - start_i) >= attack_n else (i - start_i) / max(attack_n, 1)
            env1 = atk * math.exp(-decay * dt)
            env2 = atk * math.exp(-(decay * 2.1) * dt)
            env3 = atk * math.exp(-(decay * 3.4) * dt)
            val = (
                0.62 * env1 * math.sin(2.0 * math.pi * freq * dt)
                + 0.16 * env2 * math.sin(2.0 * math.pi * (freq * 2.0) * dt)
                + 0.05 * env3 * math.sin(2.0 * math.pi * (freq * 3.0) * dt)
            )
            out[i] += val
    # Gentle 25 ms tail fade
    fo_n = int(round(0.025 * SAMPLE_RATE))
    for i in range(fo_n):
        idx = n - 1 - i
        out[idx] *= 0.5 * (1.0 - math.cos(math.pi * i / max(fo_n, 1)))
    return out


def synth_switch_click() -> list[float]:
    """Short tactile rocker-switch click (~35 ms filtered mechanical impulse)."""
    dur = 0.035
    n = int(round(dur * SAMPLE_RATE))
    out: list[float] = []
    # Deterministic LCG for crisp repeatable micro-transient noise
    state = 0x12345678
    for i in range(n):
        t = i / SAMPLE_RATE
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        noise = ((state / 0xFFFFFFFF) * 2.0) - 1.0
        # Initial tactile snap + plastic rocker body resonance + tiny latch settle at 11 ms
        snap = math.exp(-t * 320.0) * (
            0.55 * math.sin(2.0 * math.pi * 2450.0 * t)
            + 0.45 * math.sin(2.0 * math.pi * 920.0 * t)
            + 0.30 * noise
        )
        latch = 0.0
        if t >= 0.011:
            dt2 = t - 0.011
            latch = 0.45 * math.exp(-dt2 * 260.0) * math.sin(2.0 * math.pi * 1380.0 * dt2)
        env_tail = 1.0 if i < n - 80 else (n - 1 - i) / 80.0
        out.append(0.75 * (snap + latch) * env_tail)
    return out


def estimate_engine_rpm(
    ffmpeg_bin: str,
    ogg_path: Path,
    band_hz: tuple[float, float],
) -> dict[str, Any]:
    """
    Estimate 6-cylinder 4-stroke diesel base RPM from dominant firing frequency.
    Formula: 3 firing strokes per revolution -> RPM = fundamental_Hz * 20.
    """
    with tempfile.TemporaryDirectory() as td:
        wav_path = Path(td) / "fft_in.wav"
        run_cmd(
            [
                ffmpeg_bin,
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(ogg_path),
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                "1",
                str(wav_path),
            ]
        )
        samples = read_wav_mono(wav_path)

    f_lo, f_hi = band_hz

    if HAS_NUMPY:
        sig = np.asarray(samples, dtype=np.float64)
        sig = sig - np.mean(sig)
        # Welch-style averaged Hann-windowed FFT (65536-pt -> 0.67 Hz resolution)
        win_len = min(65536, len(sig))
        hop = max(win_len // 2, 1)
        window = np.hanning(win_len)
        n_fft = 65536
        acc = np.zeros(n_fft // 2 + 1, dtype=np.float64)
        frames = 0
        for start in range(0, max(1, len(sig) - win_len + 1), hop):
            chunk = sig[start : start + win_len]
            if len(chunk) < win_len:
                chunk = np.pad(chunk, (0, win_len - len(chunk)))
            spec = np.abs(np.fft.rfft(chunk * window, n=n_fft)) ** 2
            acc += spec
            frames += 1
        acc /= max(frames, 1)
        freqs = np.fft.rfftfreq(n_fft, d=1.0 / SAMPLE_RATE)
        mask = (freqs >= f_lo) & (freqs <= f_hi)
        band_freqs = freqs[mask]
        band_power = acc[mask]
        peak_idx = int(np.argmax(band_power))
        peak_hz = float(band_freqs[peak_idx])
    else:
        # Pure-Python DFT scan at 0.5 Hz steps over the constrained firing band
        mean_v = sum(samples) / max(len(samples), 1)
        centered = [s - mean_v for s in samples[: min(len(samples), SAMPLE_RATE * 3)]]
        n = len(centered)
        best_hz = f_lo
        best_mag = -1.0
        freq = f_lo
        while freq <= f_hi + 1e-6:
            omega = 2.0 * math.pi * freq / SAMPLE_RATE
            re_sum = 0.0
            im_sum = 0.0
            for idx, val in enumerate(centered):
                w = 0.5 * (1.0 - math.cos(2.0 * math.pi * idx / max(n - 1, 1)))
                v = val * w
                ang = omega * idx
                re_sum += v * math.cos(ang)
                im_sum -= v * math.sin(ang)
            mag = re_sum * re_sum + im_sum * im_sum
            if mag > best_mag:
                best_mag = mag
                best_hz = freq
            freq += 0.5
        peak_hz = best_hz

    est_rpm = peak_hz * 20.0
    return {
        "search_band_hz": [f_lo, f_hi],
        "fundamental_hz": round(peak_hz, 2),
        "estimated_base_rpm": round(est_rpm, 1),
        "playback_speed_anchors": {
            "at_idle_650rpm": round(650.0 / max(est_rpm, 1.0), 3),
            "at_cruise_1350rpm": round(1350.0 / max(est_rpm, 1.0), 3),
            "at_shift_2100rpm": round(2100.0 / max(est_rpm, 1.0), 3),
        },
    }


def find_raw_by_keywords(keywords: tuple[str, ...]) -> Path | None:
    """Auto-locate a raw audio/video file in tools/audio_raw/ by case-insensitive keyword."""
    if not RAW_DIR.is_dir():
        return None
    for path in sorted(RAW_DIR.iterdir()):
        if not path.is_file() or path.suffix.lower() not in RAW_EXTENSIONS:
            continue
        low = path.name.lower()
        if any(kw in low for kw in keywords):
            return path
    return None


def decode_to_mono_samples(ffmpeg_bin: str, src_path: Path, af: str | None = None, ss: float | None = None, dur: float | None = None) -> list[float]:
    with tempfile.TemporaryDirectory() as td:
        wav_path = Path(td) / "dec.wav"
        cmd = [ffmpeg_bin, "-y", "-loglevel", "error"]
        if ss is not None:
            cmd.extend(["-ss", f"{ss:.3f}"])
        if dur is not None:
            cmd.extend(["-t", f"{dur:.3f}"])
        cmd.extend(["-i", str(src_path)])
        if af:
            cmd.extend(["-af", af])
        cmd.extend(["-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(wav_path)])
        run_cmd(cmd)
        return read_wav_mono(wav_path)


def synth_pothole_thud_v2() -> list[float]:
    """Deep, hollow air-ride suspension thud (~0.42 s, zero engine noise, zero metallic clank)."""
    dur = 0.42
    n = int(round(dur * SAMPLE_RATE))
    state = 0x5EED1234
    out: list[float] = []
    phase_boom = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        # Damped air-bag/chassis boom sweeping 52 Hz -> 38 Hz
        freq_boom = 38.0 + 14.0 * math.exp(-t * 9.0)
        phase_boom += 2.0 * math.pi * freq_boom / SAMPLE_RATE
        atk = 1.0 if t >= 0.008 else 0.5 * (1.0 - math.cos(math.pi * t / 0.008))
        boom = atk * math.exp(-t * 7.8) * math.sin(phase_boom)
        # Hollow cabin cavity resonance (95-135 Hz)
        cavity = atk * math.exp(-t * 13.5) * (
            0.48 * math.sin(2.0 * math.pi * 108.0 * t)
            + 0.34 * math.sin(2.0 * math.pi * 126.0 * t)
        )
        # Soft muffled tire hit impulse (filtered downstream at <240 Hz)
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        noise = ((state / 0xFFFFFFFF) * 2.0) - 1.0
        hit = atk * math.exp(-t * 36.0) * 0.42 * noise
        out.append(0.62 * boom + 0.36 * cavity + hit)
    # 25 ms cosine tail fade
    fo_n = int(round(0.025 * SAMPLE_RATE))
    for i in range(fo_n):
        idx = n - 1 - i
        out[idx] *= 0.5 * (1.0 - math.cos(math.pi * i / max(fo_n, 1)))
    return out


def synth_bus_horn_loop() -> list[float]:
    """Seamless-looping dual-tone city bus pneumatic air horn (F#4 370 Hz + A#4 466.16 Hz, 0.90 s)."""
    dur = 0.90
    total_dur = dur + 0.18
    n = int(round(total_dur * SAMPLE_RATE))
    # Exact integer cycles in `dur` so the loop seam is phase-coherent
    f1 = round(370.0 * dur) / dur
    f2 = round(466.16 * dur) / dur
    harmonics = [(1, 1.00), (2, 0.62), (3, 0.44), (4, 0.28), (5, 0.16), (6, 0.09)]
    state = 0x70941234
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        air = (((state / 0xFFFFFFFF) * 2.0) - 1.0) * 0.025
        sig = 0.0
        for h, amp in harmonics:
            sig += amp * (math.sin(2.0 * math.pi * f1 * h * t) + 0.92 * math.sin(2.0 * math.pi * f2 * h * t))
        samples.append(0.22 * sig + air)
    return equal_power_loop_stitch(samples, xfade_sec=0.18)


def apply_fades(samples: list[float], fade_in_ms: float, fade_out_ms: float) -> list[float]:
    out = list(samples)
    fi_n = min(int(round((fade_in_ms / 1000.0) * SAMPLE_RATE)), len(out) // 3)
    fo_n = min(int(round((fade_out_ms / 1000.0) * SAMPLE_RATE)), len(out) // 2)
    for i in range(fi_n):
        out[i] *= 0.5 * (1.0 - math.cos(math.pi * i / max(fi_n, 1)))
    for i in range(fo_n):
        idx = len(out) - 1 - i
        out[idx] *= 0.5 * (1.0 - math.cos(math.pi * i / max(fo_n, 1)))
    return out


def process_expansion_bank(
    ffmpeg_bin: str,
    ffprobe_bin: str | None,
    tmp_dir: Path,
) -> list[dict[str, Any]]:
    """Generate the 8 M1.8e expansion .ogg cues into tools/audio_out/."""
    entries: list[dict[str, Any]] = []

    def finalize_ogg(
        samples: list[float],
        filename: str,
        category: str,
        source_label: str,
        desc: str,
        post_af: str | None = None,
        static_gain: bool = False,
    ) -> None:
        raw_wav = tmp_dir / f"{filename}.in.wav"
        filt_wav = tmp_dir / f"{filename}.filt.wav"
        out_ogg = OUT_DIR / filename
        write_wav_mono(raw_wav, samples, SAMPLE_RATE)
        if post_af:
            run_cmd([
                ffmpeg_bin, "-y", "-loglevel", "error", "-i", str(raw_wav),
                "-af", post_af, "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(filt_wav),
            ])
            src_for_norm = filt_wav
        else:
            src_for_norm = raw_wav
        gain_db = encode_normalized_ogg(ffmpeg_bin, src_for_norm, out_ogg, ONESHOT_TARGET_LUFS, static_gain_only=static_gain)
        dur = probe_duration_sec(ffprobe_bin, ffmpeg_bin, out_ogg)
        entries.append({
            "filename": filename,
            "category": category,
            "source": source_label,
            "duration_sec": dur,
            "size_bytes": out_ogg.stat().st_size,
            "sample_rate": SAMPLE_RATE,
            "channels": 1,
            "target_lufs": ONESHOT_TARGET_LUFS,
            "applied_gain_db": round(gain_db, 2),
            "description": desc,
        })
        print(f"[m1.8e] {filename:26s} {dur:5.2f}s  {out_ogg.stat().st_size:7d} B  gain={gain_db:+.1f} dB")

    # 1. Pure synthesized hollow suspension thud (zero engine noise)
    finalize_ogg(
        synth_pothole_thud_v2(),
        "kl_pothole_thud_v2.ogg",
        "oneshot",
        "python_synth",
        "Deep hollow air-ride suspension thud (52->38 Hz boom + 95-135 Hz cavity + <240 Hz tire hit)",
        post_af="highpass=f=24,lowpass=f=240",
    )

    # 2. Solaris front doors (split at midpoint energy valley into open & close)
    solaris = find_raw_by_keywords(("solaris",))
    if solaris:
        sol_samples = decode_to_mono_samples(ffmpeg_bin, solaris, af="highpass=f=40,lowpass=f=4200")
        win = int(0.20 * SAMPLE_RATE)
        search_lo = int(2.6 * SAMPLE_RATE)
        search_hi = min(len(sol_samples) - win, int(4.4 * SAMPLE_RATE))
        best_pos = int(len(sol_samples) * 0.45)
        best_rms = float("inf")
        for pos in range(search_lo, max(search_lo + 1, search_hi), int(0.05 * SAMPLE_RATE)):
            seg = sol_samples[pos : pos + win]
            rms = math.sqrt(sum(v * v for v in seg) / max(len(seg), 1))
            if rms < best_rms:
                best_rms = rms
                best_pos = pos + win // 2
        open_seg = trim_silence_and_fade(sol_samples[:best_pos], trim_db=-38.0, fade_in_ms=15.0, fade_out_ms=15.0)
        close_seg = trim_silence_and_fade(sol_samples[best_pos:], trim_db=-38.0, fade_in_ms=15.0, fade_out_ms=15.0)
        finalize_ogg(open_seg, "kl_front_door_open.ogg", "oneshot", solaris.name, "Solaris pneumatic front door open (no warning beep)")
        finalize_ogg(close_seg, "kl_front_door_close.ogg", "oneshot", solaris.name, "Solaris pneumatic front door close (no warning beep)")

    # 3. Mercedes blinker tick & tock (cleanest consecutive relay transients)
    merc = find_raw_by_keywords(("mercedes", "blinker", "hazard"))
    if merc:
        merc_samples = decode_to_mono_samples(ffmpeg_bin, merc, af="highpass=f=120,lowpass=f=6000")
        mx = max((abs(v) for v in merc_samples), default=0.0)
        thr = mx * 0.28
        peaks: list[tuple[int, float]] = []
        idx = 0
        while idx < len(merc_samples):
            if abs(merc_samples[idx]) > thr:
                w_end = min(len(merc_samples), idx + int(0.14 * SAMPLE_RATE))
                pk_i = idx + max(range(w_end - idx), key=lambda k: abs(merc_samples[idx + k]))
                peaks.append((pk_i, abs(merc_samples[pk_i])))
                idx = pk_i + int(0.22 * SAMPLE_RATE)
            else:
                idx += 50
        # Pick cleanest consecutive tick-tock pair spaced 0.30-0.55 s apart
        tick_i, tock_i = (peaks[0][0], peaks[1][0]) if len(peaks) >= 2 else (int(6.905 * SAMPLE_RATE), int(7.319 * SAMPLE_RATE))
        for a, b in zip(peaks, peaks[1:]):
            gap = (b[0] - a[0]) / SAMPLE_RATE
            if 0.30 <= gap <= 0.55:
                tick_i, tock_i = a[0], b[0]
        pre_n = int(0.025 * SAMPLE_RATE)
        post_n = int(0.115 * SAMPLE_RATE)
        tick_seg = apply_fades(merc_samples[max(0, tick_i - pre_n) : min(len(merc_samples), tick_i + post_n)], 5.0, 20.0)
        tock_seg = apply_fades(merc_samples[max(0, tock_i - pre_n) : min(len(merc_samples), tock_i + post_n)], 5.0, 20.0)
        finalize_ogg(tick_seg, "kl_blinker_tick.ogg", "oneshot", merc.name, "Mercedes Citaro blinker relay tick (~0.14 s)")
        finalize_ogg(tock_seg, "kl_blinker_tock.ogg", "oneshot", merc.name, "Mercedes Citaro blinker relay tock (~0.14 s)")

    # 4. Cummins ISM ignition start & shutoff spin-down
    cummins = find_raw_by_keywords(("cummins",))
    if cummins:
        start_seg = apply_fades(
            decode_to_mono_samples(ffmpeg_bin, cummins, af="highpass=f=35,lowpass=f=1400", ss=105.65, dur=3.85),
            fade_in_ms=15.0,
            fade_out_ms=250.0,
        )
        stop_seg = apply_fades(
            decode_to_mono_samples(ffmpeg_bin, cummins, af="highpass=f=35,lowpass=f=1400", ss=189.90, dur=2.80),
            fade_in_ms=120.0,
            fade_out_ms=180.0,
        )
        finalize_ogg(start_seg, "kl_engine_start.ogg", "oneshot", cummins.name, "Cummins starter crank + diesel catch (no warning beeps)")
        finalize_ogg(stop_seg, "kl_engine_stop.ogg", "oneshot", cummins.name, "Cummins diesel shutoff spin-down")

    # 5. Bus horn seamless loop (real recording if valid, else synthesized dual-tone bus air horn)
    horn = find_raw_by_keywords(("thomas", "horn"))
    horn_samples: list[float] | None = None
    horn_src = "python_synth_fallback"
    if horn:
        cand = decode_to_mono_samples(ffmpeg_bin, horn, af="highpass=f=140,lowpass=f=3800")
        mx_h = max((abs(v) for v in cand), default=0.0)
        if len(cand) >= int(0.35 * SAMPLE_RATE) and mx_h >= 0.005:
            trimmed_h = trim_silence_and_fade(cand, trim_db=-32.0, fade_in_ms=5.0, fade_out_ms=5.0)
            if len(trimmed_h) >= int(0.50 * SAMPLE_RATE):
                xf = min(0.18, (len(trimmed_h) / SAMPLE_RATE) * 0.25)
                horn_samples = equal_power_loop_stitch(trimmed_h[: int(min(len(trimmed_h), 1.15 * SAMPLE_RATE))], xfade_sec=xf)
                horn_src = horn.name
        if horn_samples is None:
            print(f"[warn] Horn raw file '{horn.name}' is silent/truncated ({len(cand)/SAMPLE_RATE:.3f}s, max={mx_h:.4f}); using synthesized dual-tone bus air horn loop.")
    if horn_samples is None:
        horn_samples = synth_bus_horn_loop()
    finalize_ogg(
        horn_samples,
        "kl_horn.ogg",
        "loop",
        horn_src,
        "Seamless-looping dual-tone city bus pneumatic air horn sustain",
        post_af="highpass=f=160,lowpass=f=3400",
        static_gain=True,
    )

    return entries


def main() -> None:
    print("=== Amman BRT Hybrid Audio Bank Pipeline (King Long + Otokar) ===")
    ffmpeg_bin = find_executable("ffmpeg")
    ffprobe_bin = find_executable("ffprobe")
    yt_dlp_bin = find_executable("yt-dlp")

    print(
        f"[deps] ffmpeg={ffmpeg_bin or 'MISSING'} | yt-dlp={yt_dlp_bin or 'MISSING'} | "
        f"numpy={HAS_NUMPY} | scipy={HAS_SCIPY}"
    )
    if not ffmpeg_bin:
        print("[ERROR] ffmpeg not found on PATH. Install ffmpeg (e.g. winget install Gyan.FFmpeg) and retry.")
        sys.exit(1)

    sources = ensure_sources(yt_dlp_bin)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    manifest_entries: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)

        # 1. Seamless Loops (-16 LUFS, 0.35 s equal-power crossfade)
        for spec in LOOP_SPECS:
            src_path = sources[spec["source"]]
            raw_wav = tmp_dir / f"{spec['filename']}.raw.wav"
            loop_wav = tmp_dir / f"{spec['filename']}.loop.wav"
            out_ogg = OUT_DIR / spec["filename"]

            extract_dur = spec["t"] + LOOP_CROSSFADE_SEC
            run_cmd(
                [
                    ffmpeg_bin,
                    "-y",
                    "-loglevel",
                    "error",
                    "-ss",
                    f"{spec['ss']:.3f}",
                    "-t",
                    f"{extract_dur:.3f}",
                    "-i",
                    str(src_path),
                    "-af",
                    spec["filter"],
                    "-ar",
                    str(SAMPLE_RATE),
                    "-ac",
                    "1",
                    "-c:a",
                    "pcm_s16le",
                    str(raw_wav),
                ]
            )
            samples = read_wav_mono(raw_wav)
            stitched = equal_power_loop_stitch(samples, LOOP_CROSSFADE_SEC)
            write_wav_mono(loop_wav, stitched, SAMPLE_RATE)
            gain_db = encode_normalized_ogg(ffmpeg_bin, loop_wav, out_ogg, LOOP_TARGET_LUFS, static_gain_only=True)
            dur = probe_duration_sec(ffprobe_bin, ffmpeg_bin, out_ogg)

            entry: dict[str, Any] = {
                "filename": spec["filename"],
                "category": "loop",
                "source": spec["source"],
                "ss": spec["ss"],
                "duration_sec": dur,
                "size_bytes": out_ogg.stat().st_size,
                "sample_rate": SAMPLE_RATE,
                "channels": 1,
                "target_lufs": LOOP_TARGET_LUFS,
                "applied_gain_db": round(gain_db, 2),
                "crossfade_sec": LOOP_CROSSFADE_SEC,
                "description": spec["description"],
            }
            if spec["fft_band_hz"] is not None:
                entry["fft_rpm"] = estimate_engine_rpm(ffmpeg_bin, out_ogg, spec["fft_band_hz"])
            manifest_entries.append(entry)
            print(f"[loop] {spec['filename']:26s} {dur:5.2f}s  {out_ogg.stat().st_size:7d} B  gain={gain_db:+.1f} dB")

        # 2. One-Shots (-14 LUFS, silence-trimmed, 10-25 ms / custom tail fade)
        for spec in ONESHOT_SPECS:
            src_path = sources[spec["source"]]
            raw_wav = tmp_dir / f"{spec['filename']}.raw.wav"
            trim_wav = tmp_dir / f"{spec['filename']}.trim.wav"
            out_ogg = OUT_DIR / spec["filename"]

            run_cmd(
                [
                    ffmpeg_bin,
                    "-y",
                    "-loglevel",
                    "error",
                    "-ss",
                    f"{spec['ss']:.3f}",
                    "-t",
                    f"{spec['t']:.3f}",
                    "-i",
                    str(src_path),
                    "-af",
                    spec["filter"],
                    "-ar",
                    str(SAMPLE_RATE),
                    "-ac",
                    "1",
                    "-c:a",
                    "pcm_s16le",
                    str(raw_wav),
                ]
            )
            samples = read_wav_mono(raw_wav)
            trimmed = trim_silence_and_fade(
                samples,
                trim_db=spec["trim_db"],
                fade_in_ms=spec["fade_in_ms"],
                fade_out_ms=spec["fade_out_ms"],
            )
            write_wav_mono(trim_wav, trimmed, SAMPLE_RATE)
            gain_db = encode_normalized_ogg(ffmpeg_bin, trim_wav, out_ogg, ONESHOT_TARGET_LUFS, static_gain_only=False)
            dur = probe_duration_sec(ffprobe_bin, ffmpeg_bin, out_ogg)

            manifest_entries.append(
                {
                    "filename": spec["filename"],
                    "category": "oneshot",
                    "source": spec["source"],
                    "ss": spec["ss"],
                    "duration_sec": dur,
                    "size_bytes": out_ogg.stat().st_size,
                    "sample_rate": SAMPLE_RATE,
                    "channels": 1,
                    "target_lufs": ONESHOT_TARGET_LUFS,
                    "applied_gain_db": round(gain_db, 2),
                    "description": spec["description"],
                }
            )
            print(f"[shot] {spec['filename']:26s} {dur:5.2f}s  {out_ogg.stat().st_size:7d} B  gain={gain_db:+.1f} dB")

        # 3. Clean Synthesized Cabin Chimes (-14 LUFS Mono .ogg)
        chime_jobs = [
            ("amman_validator_beep.ogg", synth_validator_beep, "NFC card-tap chirp (2400 Hz, 90 ms)"),
            ("amman_stop_chime.ogg", synth_stop_chime, "Two-tone transit ding-dong (880 Hz -> 660 Hz, ~0.9 s)"),
            ("cockpit_switch_click.ogg", synth_switch_click, "Tactile rocker-switch click (~35 ms)"),
        ]
        for filename, gen_fn, desc in chime_jobs:
            chime_wav = tmp_dir / f"{filename}.wav"
            out_ogg = OUT_DIR / filename
            write_wav_mono(chime_wav, gen_fn(), SAMPLE_RATE)
            gain_db = encode_normalized_ogg(ffmpeg_bin, chime_wav, out_ogg, ONESHOT_TARGET_LUFS, static_gain_only=False)
            dur = probe_duration_sec(ffprobe_bin, ffmpeg_bin, out_ogg)
            manifest_entries.append(
                {
                    "filename": filename,
                    "category": "synthesized_chime",
                    "source": "python_synth",
                    "duration_sec": dur,
                    "size_bytes": out_ogg.stat().st_size,
                    "sample_rate": SAMPLE_RATE,
                    "channels": 1,
                    "target_lufs": ONESHOT_TARGET_LUFS,
                    "applied_gain_db": round(gain_db, 2),
                    "description": desc,
                }
            )
            print(f"[chime] {filename:25s} {dur:5.2f}s  {out_ogg.stat().st_size:7d} B  gain={gain_db:+.1f} dB")

        # 4. M1.8e Expansion Bank (8 new .ogg cues: pothole v2, Solaris front doors, Mercedes blinker, Cummins start/stop, horn)
        manifest_entries.extend(process_expansion_bank(ffmpeg_bin, ffprobe_bin, tmp_dir))

    manifest = {
        "profile": "KingLong_XMQ6127AGW_QuietModernHybrid",
        "format": {
            "codec": "libvorbis",
            "quality": 5,
            "sample_rate_hz": SAMPLE_RATE,
            "channels": 1,
            "loop_target_lufs": LOOP_TARGET_LUFS,
            "oneshot_target_lufs": ONESHOT_TARGET_LUFS,
            "loop_crossfade_sec": LOOP_CROSSFADE_SEC,
        },
        "files": manifest_entries,
    }
    manifest_path = OUT_DIR / "audio_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print("\n=== FFT Base-RPM Summary (6-cyl 4-stroke diesel: RPM = fundamental_Hz * 20) ===")
    print(f"{'Filename':<24s} {'Peak Hz':>8s} {'Base RPM':>10s} {'Spd@650':>9s} {'Spd@1350':>10s} {'Spd@2100':>10s}")
    for e in manifest_entries:
        fft = e.get("fft_rpm")
        if fft:
            anc = fft["playback_speed_anchors"]
            print(
                f"{e['filename']:<24s} {fft['fundamental_hz']:8.2f} {fft['estimated_base_rpm']:10.1f} "
                f"{anc['at_idle_650rpm']:9.3f} {anc['at_cruise_1350rpm']:10.3f} {anc['at_shift_2100rpm']:10.3f}"
            )
    print(f"\n[done] Generated {len(manifest_entries)} .ogg files + {manifest_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
