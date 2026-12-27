"""Generate 6 unique, Cold & Dark (ZERO emission) left-cockpit textures for King Long XMQ6127AGW (M2.3i).

Outputs in C:\\BRT Project\\assets\\textures\\cockpit\\:
  1. left_wing_rockers_atlas.png     (1024x512 RGB) — 12 unique bus switch pictograms (2 rows x 6 cols)
                                                      Top row (v in [0.5, 1.0]): L01..L05 + blank (L05 unlit crimson!)
                                                      Bot row (v in [0.0, 0.5]): L06..L12 (wait: 7 switches -> 7 cols!)
                                                      Uses 7 columns x 2 rows so L01..L05 fit cols 0..4 (top) & L06..L12 cols 0..6 (bot)!
  2. left_wing_pa_radio.png          (1024x320 RGB) — 1-DIN KING LONG PA / AUDIO unit (unlit dark olive-charcoal LCD)
  3. left_console_switches_atlas.png (512x256 RGB)  — 5 unique console aux switches (C01 unlit satin royal-blue HOLD!)
  4. left_console_emg_btn.png        (256x256 RGB)  — Unlit satin crimson-red square emergency override button (EMG)
  5. left_console_pbrake_gate.png    (512x512 RGB)  — Matte-black pneumatic parking brake quadrant ((P)/PARKING <-> DRIVE)
  6. left_console_battery_decal.png  (512x320 RGB)  — Bilingual Amman BRT Master Battery Switch placard with native RTL Arabic!

100% ZERO duplication of any right-panel icon/label. Uses numpy + stdlib + PowerShell/.NET GDI+ for crisp RTL Arabic shaping.
"""

from __future__ import annotations

import math
import os
import struct
import subprocess
import zlib
import numpy as np

OUT_DIR = r"C:\BRT Project\assets\textures\cockpit"


def write_png(path: str, arr: np.ndarray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w, _ = arr.shape
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw, level=6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def sd_seg(px: np.ndarray, py: np.ndarray, ax: float, ay: float, bx: float, by: float) -> np.ndarray:
    pax, pay = px - ax, py - ay
    bax, bay = bx - ax, by - ay
    h = np.clip((pax * bax + pay * bay) / (bax * bax + bay * bay + 1e-12), 0.0, 1.0)
    return np.sqrt((pax - bax * h) ** 2 + (pay - bay * h) ** 2)


def sd_box(px: np.ndarray, py: np.ndarray, cx: float, cy: float, hx: float, hy: float, r: float = 0.0) -> np.ndarray:
    qx = np.abs(px - cx) - (hx - r)
    qy = np.abs(py - cy) - (hy - r)
    return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - r


def sd_arc(px: np.ndarray, py: np.ndarray, cx: float, cy: float, rad: float, a0: float, a1: float, n: int = 16) -> np.ndarray:
    d = np.full_like(px, 1e6)
    pts = [(cx + rad * math.cos(a0 + (a1 - a0) * i / n), cy + rad * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    for i in range(n):
        d = np.minimum(d, sd_seg(px, py, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]))
    return d


GLYPHS: dict[str, list[tuple[float, float, float, float]]] = {
    "1": [(0.35, 0.75, 0.55, 0.9), (0.55, 0.9, 0.55, 0.1), (0.3, 0.1, 0.8, 0.1)],
    "2": [(0.2, 0.78, 0.35, 0.9), (0.35, 0.9, 0.72, 0.9), (0.72, 0.9, 0.82, 0.72), (0.82, 0.72, 0.2, 0.1), (0.2, 0.1, 0.84, 0.1)],
    "3": [(0.2, 0.85, 0.75, 0.88), (0.75, 0.88, 0.82, 0.70), (0.82, 0.70, 0.50, 0.52), (0.50, 0.52, 0.84, 0.32), (0.84, 0.32, 0.74, 0.12), (0.74, 0.12, 0.2, 0.12)],
    "A": [(0.16, 0.1, 0.50, 0.9), (0.50, 0.9, 0.84, 0.1), (0.28, 0.36, 0.72, 0.36)],
    "B": [(0.22, 0.1, 0.22, 0.9), (0.22, 0.9, 0.68, 0.9), (0.68, 0.9, 0.80, 0.76), (0.80, 0.76, 0.68, 0.52), (0.22, 0.52, 0.68, 0.52), (0.68, 0.52, 0.84, 0.30), (0.84, 0.30, 0.68, 0.1), (0.68, 0.1, 0.22, 0.1)],
    "C": [(0.82, 0.78, 0.62, 0.90), (0.62, 0.90, 0.30, 0.86), (0.30, 0.86, 0.18, 0.50), (0.18, 0.50, 0.30, 0.14), (0.30, 0.14, 0.62, 0.10), (0.62, 0.10, 0.82, 0.22)],
    "D": [(0.22, 0.1, 0.22, 0.9), (0.22, 0.9, 0.62, 0.9), (0.62, 0.9, 0.84, 0.68), (0.84, 0.68, 0.84, 0.32), (0.84, 0.32, 0.62, 0.1), (0.62, 0.1, 0.22, 0.1)],
    "E": [(0.80, 0.9, 0.22, 0.9), (0.22, 0.9, 0.22, 0.1), (0.22, 0.1, 0.80, 0.1), (0.22, 0.50, 0.68, 0.50)],
    "F": [(0.80, 0.9, 0.22, 0.9), (0.22, 0.9, 0.22, 0.1), (0.22, 0.52, 0.68, 0.52)],
    "G": [(0.80, 0.78, 0.55, 0.90), (0.55, 0.90, 0.24, 0.80), (0.24, 0.80, 0.20, 0.24), (0.20, 0.24, 0.52, 0.10), (0.52, 0.10, 0.82, 0.20), (0.82, 0.20, 0.82, 0.48), (0.82, 0.48, 0.54, 0.48)],
    "H": [(0.22, 0.1, 0.22, 0.9), (0.78, 0.1, 0.78, 0.9), (0.22, 0.50, 0.78, 0.50)],
    "I": [(0.34, 0.9, 0.66, 0.9), (0.50, 0.9, 0.50, 0.1), (0.34, 0.1, 0.66, 0.1)],
    "K": [(0.22, 0.1, 0.22, 0.9), (0.78, 0.9, 0.24, 0.48), (0.36, 0.56, 0.80, 0.1)],
    "L": [(0.24, 0.9, 0.24, 0.1), (0.24, 0.1, 0.80, 0.1)],
    "M": [(0.14, 0.1, 0.14, 0.9), (0.14, 0.9, 0.50, 0.42), (0.50, 0.42, 0.86, 0.9), (0.86, 0.9, 0.86, 0.1)],
    "N": [(0.22, 0.1, 0.22, 0.9), (0.22, 0.9, 0.78, 0.1), (0.78, 0.1, 0.78, 0.9)],
    "O": [(0.30, 0.9, 0.70, 0.9), (0.70, 0.9, 0.84, 0.68), (0.84, 0.68, 0.84, 0.32), (0.84, 0.32, 0.70, 0.1), (0.70, 0.1, 0.30, 0.1), (0.30, 0.1, 0.16, 0.32), (0.16, 0.32, 0.16, 0.68), (0.16, 0.68, 0.30, 0.9)],
    "P": [(0.22, 0.1, 0.22, 0.9), (0.22, 0.9, 0.68, 0.9), (0.68, 0.9, 0.82, 0.74), (0.82, 0.74, 0.82, 0.56), (0.82, 0.56, 0.66, 0.46), (0.66, 0.46, 0.22, 0.46)],
    "R": [(0.22, 0.1, 0.22, 0.9), (0.22, 0.9, 0.68, 0.9), (0.68, 0.9, 0.82, 0.74), (0.82, 0.74, 0.82, 0.58), (0.82, 0.58, 0.66, 0.48), (0.66, 0.48, 0.22, 0.48), (0.50, 0.48, 0.84, 0.1)],
    "S": [(0.80, 0.80, 0.62, 0.90), (0.62, 0.90, 0.32, 0.90), (0.32, 0.90, 0.18, 0.74), (0.18, 0.74, 0.26, 0.56), (0.26, 0.56, 0.74, 0.44), (0.74, 0.44, 0.82, 0.26), (0.82, 0.26, 0.66, 0.10), (0.66, 0.10, 0.32, 0.10), (0.32, 0.10, 0.18, 0.22)],
    "T": [(0.16, 0.9, 0.84, 0.9), (0.50, 0.9, 0.50, 0.1)],
    "U": [(0.20, 0.9, 0.20, 0.26), (0.20, 0.26, 0.36, 0.10), (0.36, 0.10, 0.64, 0.10), (0.64, 0.10, 0.80, 0.26), (0.80, 0.26, 0.80, 0.9)],
    "V": [(0.18, 0.9, 0.50, 0.1), (0.50, 0.1, 0.82, 0.9)],
    "W": [(0.12, 0.9, 0.28, 0.1), (0.28, 0.1, 0.50, 0.58), (0.50, 0.58, 0.72, 0.1), (0.72, 0.1, 0.88, 0.9)],
    "X": [(0.20, 0.9, 0.80, 0.1), (0.20, 0.1, 0.80, 0.9)],
    "/": [(0.22, 0.1, 0.78, 0.9)],
    "-": [(0.22, 0.50, 0.78, 0.50)],
    "+": [(0.22, 0.50, 0.78, 0.50), (0.50, 0.22, 0.50, 0.78)],
    "(": [(0.66, 0.92, 0.36, 0.70), (0.36, 0.70, 0.36, 0.30), (0.36, 0.30, 0.66, 0.08)],
    ")": [(0.34, 0.92, 0.64, 0.70), (0.64, 0.70, 0.64, 0.30), (0.64, 0.30, 0.34, 0.08)],
}


def draw_text_mask(
    px: np.ndarray, py: np.ndarray, text: str,
    cx: float, cy: float, char_w: float, char_h: float, spacing: float, stroke: float, aa: float = 1.4,
) -> np.ndarray:
    total_w = len(text) * char_w + max(0, len(text) - 1) * spacing
    x0 = cx - total_w * 0.5
    y0 = cy - char_h * 0.5
    d = np.full_like(px, 1e6)
    for idx, ch in enumerate(text):
        segs = GLYPHS.get(ch)
        if not segs:
            continue
        gx = x0 + idx * (char_w + spacing)
        for ax, ay, bx, by in segs:
            d = np.minimum(d, sd_seg(px, py, gx + ax * char_w, y0 + ay * char_h, gx + bx * char_w, y0 + by * char_h))
    return 1.0 - smoothstep(stroke, stroke + aa, d)


# ---------------------------------------------------------------------------
# 1. left_wing_rockers_atlas.png (1024x512, 7 cols x 2 rows = 12 UNIQUE Icons!)
#    Top row (v in [0.5, 1.0]): cols 0..4 = L01..L05 (L05 unlit crimson STOP/bolt!)
#    Bot row (v in [0.0, 0.5]): cols 0..6 = L06..L12
# ---------------------------------------------------------------------------
def draw_left_wing_icon(u: np.ndarray, v: np.ndarray, code: str) -> np.ndarray:
    lx = (u - 0.50) * 1.0
    ly = (v - 0.68) * 1.75  # cell aspect ~146x256 (1:1.75)
    d = np.full_like(u, 1e6)

    if code == "L01":  # ASR / Traction Control Off (skidding wheel tracks + ASR)
        m_txt = draw_text_mask(u, v, "ASR", 0.50, 0.78, 0.18, 0.14, 0.04, 0.018, aa=0.012)
        d = np.minimum(d, sd_arc(lx, ly, -0.14, -0.18, 0.12, -0.9, 1.1, 10))
        d = np.minimum(d, sd_arc(lx, ly, 0.14, -0.18, 0.12, -0.9, 1.1, 10))
        return np.clip(np.maximum(m_txt, 1.0 - smoothstep(0.018, 0.032, d)), 0.0, 1.0)
    elif code == "L02":  # ECAS Raise Chassis (bus outline + UP arrow)
        d = np.minimum(d, np.abs(sd_box(lx, ly, 0.0, 0.04, 0.24, 0.10, 0.02)))
        d = np.minimum(d, sd_seg(lx, ly, 0.0, -0.22, 0.0, -0.08))
        d = np.minimum(d, sd_seg(lx, ly, -0.08, -0.14, 0.0, -0.07))
        d = np.minimum(d, sd_seg(lx, ly, 0.08, -0.14, 0.0, -0.07))
    elif code == "L03":  # ECAS Normal Ride Level (bus outline + horizontal level bars)
        d = np.minimum(d, np.abs(sd_box(lx, ly, 0.0, 0.06, 0.24, 0.10, 0.02)))
        d = np.minimum(d, sd_seg(lx, ly, -0.24, -0.12, 0.24, -0.12))
        d = np.minimum(d, sd_seg(lx, ly, -0.18, -0.19, 0.18, -0.19))
    elif code == "L04":  # Rear Fog Lamp (cone pointing RIGHT + wavy fog bar on right!)
        d = np.minimum(d, sd_arc(lx, ly, -0.06, 0.0, 0.15, math.pi * 0.52, math.pi * 1.48, 14))
        d = np.minimum(d, sd_seg(lx, ly, -0.06, -0.15, -0.06, 0.15))
        for ry in (-0.10, 0.0, 0.10):
            d = np.minimum(d, sd_seg(lx, ly, 0.04, ry, 0.26, ry))
        d = np.minimum(d, sd_seg(lx, ly, 0.14, -0.16, 0.18, 0.16))
    elif code == "L05":  # Emergency Power / Engine Cut (STOP + lightning bolt!)
        m_txt = draw_text_mask(u, v, "STOP", 0.50, 0.80, 0.15, 0.11, 0.03, 0.015, aa=0.010)
        d = np.minimum(d, sd_seg(lx, ly, 0.04, -0.02, -0.09, -0.14))
        d = np.minimum(d, sd_seg(lx, ly, -0.09, -0.14, 0.05, -0.14))
        d = np.minimum(d, sd_seg(lx, ly, 0.05, -0.14, -0.06, -0.28))
        return np.clip(np.maximum(m_txt, 1.0 - smoothstep(0.018, 0.032, d)), 0.0, 1.0)
    elif code == "L06":  # Driver Reading / Dome Lamp (downward cone beam + wheel ring)
        d = np.minimum(d, sd_arc(lx, ly, 0.0, 0.10, 0.11, 0.0, math.pi, 12))
        d = np.minimum(d, sd_seg(lx, ly, -0.11, 0.10, 0.11, 0.10))
        for rx in (-0.11, 0.0, 0.11):
            d = np.minimum(d, sd_seg(lx, ly, rx * 0.6, 0.04, rx * 1.3, -0.08))
        d = np.minimum(d, np.abs(np.sqrt(lx ** 2 + (ly + 0.18) ** 2) - 0.08))
    elif code == "L07":  # Entry Step / Courtesy Lights (3 stair steps + light rays)
        d = np.minimum(d, sd_seg(lx, ly, -0.24, -0.18, -0.08, -0.18))
        d = np.minimum(d, sd_seg(lx, ly, -0.08, -0.18, -0.08, -0.06))
        d = np.minimum(d, sd_seg(lx, ly, -0.08, -0.06, 0.08, -0.06))
        d = np.minimum(d, sd_seg(lx, ly, 0.08, -0.06, 0.08, 0.06))
        d = np.minimum(d, sd_seg(lx, ly, 0.08, 0.06, 0.24, 0.06))
        d = np.minimum(d, sd_seg(lx, ly, -0.16, 0.16, -0.08, 0.06))
        d = np.minimum(d, sd_seg(lx, ly, -0.04, 0.20, 0.00, 0.08))
    elif code == "L08":  # Roof Clearance / Marker Lamps (bus front outline + 2 roof corner dots)
        d = np.minimum(d, np.abs(sd_box(lx, ly, 0.0, -0.02, 0.22, 0.14, 0.03)))
        d = np.minimum(d, np.sqrt((lx + 0.18) ** 2 + (ly - 0.18) ** 2) - 0.032)
        d = np.minimum(d, np.sqrt((lx - 0.18) ** 2 + (ly - 0.18) ** 2) - 0.032)
    elif code == "L09":  # Cabin Heater Stage 1 (radiator zig-zag coil + 1)
        m_1 = draw_text_mask(u, v, "1", 0.72, 0.78, 0.18, 0.15, 0.02, 0.018, aa=0.012)
        for rx in (-0.18, -0.06, 0.06):
            d = np.minimum(d, sd_seg(lx, ly, rx, -0.18, rx + 0.04, 0.04))
            d = np.minimum(d, sd_seg(lx, ly, rx + 0.04, 0.04, rx - 0.02, 0.14))
        return np.clip(np.maximum(m_1, 1.0 - smoothstep(0.018, 0.032, d)), 0.0, 1.0)
    elif code == "L10":  # Cabin Heater Stage 2 (radiator zig-zag coil + 2)
        m_2 = draw_text_mask(u, v, "2", 0.72, 0.78, 0.18, 0.15, 0.02, 0.018, aa=0.012)
        for rx in (-0.18, -0.06, 0.06):
            d = np.minimum(d, sd_seg(lx, ly, rx, -0.18, rx + 0.04, 0.04))
            d = np.minimum(d, sd_seg(lx, ly, rx + 0.04, 0.04, rx - 0.02, 0.14))
        return np.clip(np.maximum(m_2, 1.0 - smoothstep(0.018, 0.032, d)), 0.0, 1.0)
    elif code == "L11":  # Side Window Demister Fan (trapezoid side window + heat arrows)
        d = np.minimum(d, sd_seg(lx, ly, -0.22, -0.12, 0.22, -0.12))
        d = np.minimum(d, sd_seg(lx, ly, 0.22, -0.12, 0.22, 0.14))
        d = np.minimum(d, sd_seg(lx, ly, 0.22, 0.14, -0.08, 0.14))
        d = np.minimum(d, sd_seg(lx, ly, -0.08, 0.14, -0.22, -0.12))
        for rx in (-0.04, 0.08):
            d = np.minimum(d, sd_seg(lx, ly, rx, -0.06, rx + 0.02, 0.08))
    elif code == "L12":  # Front Electric Sunblind (roller bar + louvered shade + up/down arrows)
        d = np.minimum(d, sd_box(lx, ly, 0.0, 0.14, 0.24, 0.035, 0.01))
        d = np.minimum(d, np.abs(sd_box(lx, ly, 0.0, 0.02, 0.20, 0.09, 0.01)))
        d = np.minimum(d, sd_seg(lx, ly, -0.18, 0.02, 0.18, 0.02))
        d = np.minimum(d, sd_seg(lx, ly, 0.0, -0.22, 0.0, -0.10))
        d = np.minimum(d, sd_seg(lx, ly, -0.07, -0.16, 0.0, -0.22))
        d = np.minimum(d, sd_seg(lx, ly, 0.07, -0.16, 0.0, -0.22))

    return 1.0 - smoothstep(0.018, 0.034, d)


def generate_left_wing_rockers(rng: np.random.Generator) -> None:
    w, h = 1024, 512
    base_blk = np.array([21.0, 23.0, 27.0], dtype=np.float32)  # #15171B
    base_red = np.array([142.0, 27.0, 27.0], dtype=np.float32) # #8E1B1B unlit matte crimson (L05!)
    img = np.broadcast_to(base_blk, (h, w, 3)).copy()
    img += rng.normal(0.0, 1.3, (h, w, 1)).astype(np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    white = np.array([234.0, 236.0, 239.0], dtype=np.float32)
    smoked = np.array([24.0, 32.0, 28.0], dtype=np.float32)    # #18201C unlit smoked lens slit
    rim_col = np.array([11.0, 15.0, 13.0], dtype=np.float32)

    col_w = w / 7.0
    row_h = h / 2.0  # row 0 = bottom half (L06..L12, py in [0..256]), row 1 = top half (L01..L05, py in [256..512])

    layout = [
        # (row_idx_from_bottom, col_idx, code, is_crimson)
        (1, 0, "L01", False), (1, 1, "L02", False), (1, 2, "L03", False), (1, 3, "L04", False), (1, 4, "L05", True),
        (0, 0, "L06", False), (0, 1, "L07", False), (0, 2, "L08", False), (0, 3, "L09", False),
        (0, 4, "L10", False), (0, 5, "L11", False), (0, 6, "L12", False),
    ]
    for r_bot, c_i, code, is_red in layout:
        x0, x1 = int(round(c_i * col_w)), int(round((c_i + 1) * col_w))
        # PNG y=0 is top of image (v=1.0), so r_bot=1 is y in [0, 256], r_bot=0 is y in [256, 512]
        y0 = 0 if r_bot == 1 else int(row_h)
        y1 = int(row_h) if r_bot == 1 else h

        sub_u = (xx[y0:y1, x0:x1] - x0) / col_w
        sub_v = 1.0 - (yy[y0:y1, x0:x1] - y0) / row_h  # +v UP within cell!

        if is_red:
            img[y0:y1, x0:x1] = base_red + rng.normal(0.0, 1.4, (y1 - y0, x1 - x0, 1)).astype(np.float32)

        # Unlit dark smoked indicator slit in lower third
        lens_d = sd_box(sub_u, sub_v, 0.50, 0.20, 0.25, 0.040, 0.012)
        lens_m = 1.0 - smoothstep(0.0, 0.020, lens_d)
        rim_m = 1.0 - smoothstep(0.0, 0.020, np.abs(lens_d) - 0.012)
        slit_c = np.array([70.0, 16.0, 16.0], dtype=np.float32) if is_red else smoked
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1.0 - lens_m[..., None]) + slit_c * lens_m[..., None]
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1.0 - 0.65 * rim_m[..., None]) + rim_col * (0.65 * rim_m[..., None])

        icon_m = draw_left_wing_icon(sub_u, sub_v, code)
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1.0 - icon_m[..., None]) + white * icon_m[..., None]

    write_png(os.path.join(OUT_DIR, "left_wing_rockers_atlas.png"), np.clip(img, 0, 255).astype(np.uint8))
    print("  Wrote COLD & DARK left_wing_rockers_atlas.png (1024x512, 12 unique icons)")


# ---------------------------------------------------------------------------
# 2. left_wing_pa_radio.png (1024x320) — 1-DIN KING LONG PA / AUDIO Media Unit (Cold & Dark!)
# ---------------------------------------------------------------------------
def generate_left_pa_radio(rng: np.random.Generator) -> None:
    w, h = 1024, 320
    base = np.array([20.0, 22.0, 26.0], dtype=np.float32)  # #14161A brushed matte black
    img = np.broadcast_to(base, (h, w, 3)).copy()
    # Subtle horizontal brushed micro-grain
    img += rng.normal(0.0, 1.8, (h, 1, 1)).astype(np.float32) * 0.5 + rng.normal(0.0, 1.0, (h, w, 1)).astype(np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    py = (h - 1) - yy  # +py UP!
    white = np.array([232.0, 236.0, 240.0], dtype=np.float32)
    silver = np.array([172.0, 178.0, 188.0], dtype=np.float32)

    # Left rotary volume ring legend ("PWR / VOL" around (128, 176))
    dr_vol = np.sqrt((xx - 128.0) ** 2 + (py - 176.0) ** 2)
    m_ring = 1.0 - smoothstep(1.8, 3.6, np.abs(dr_vol - 72.0))
    img = img * (1.0 - 0.55 * m_ring[..., None]) + silver * (0.55 * m_ring[..., None])
    m_pwr = draw_text_mask(xx, py, "PWR/VOL", 128.0, 62.0, 14.0, 22.0, 4.0, 2.0)
    img = img * (1.0 - 0.85 * m_pwr[..., None]) + white * (0.85 * m_pwr[..., None])

    # Center Powered-Off Unlit Reflective Dark Olive-Charcoal LCD (#121A16, ZERO lit text!)
    lcd_off = np.array([18.0, 26.0, 22.0], dtype=np.float32)
    lcd_shd = np.array([9.0, 12.0, 11.0], dtype=np.float32)
    d_lcd = sd_box(xx, py, 488.0, 198.0, 218.0, 64.0, 10.0)
    m_lcd = 1.0 - smoothstep(0.0, 2.0, d_lcd)
    m_ishd = smoothstep(-14.0, -1.0, d_lcd) * m_lcd
    m_lrim = 1.0 - smoothstep(0.0, 2.0, np.abs(d_lcd) - 3.0)
    img = img * (1.0 - m_lcd[..., None]) + lcd_off * m_lcd[..., None]
    img = img * (1.0 - 0.55 * m_ishd[..., None]) + lcd_shd * (0.55 * m_ishd[..., None])
    img = img * (1.0 - 0.55 * m_lrim[..., None]) + np.array([46.0, 50.0, 56.0]) * (0.55 * m_lrim[..., None])

    # Top header branding: "KING LONG  PA / AUDIO"
    m_hdr = draw_text_mask(xx, py, "KING LONG  PA/AUDIO", 488.0, 288.0, 13.0, 18.0, 4.5, 1.8)
    img = img * (1.0 - 0.78 * m_hdr[..., None]) + silver * (0.78 * m_hdr[..., None])

    # Bottom strip button legends (6 preset/function buttons: PA, MIC, CH-, CH+, MUTE, AUX)
    labels = ["PA", "MIC", "CH-", "CH+", "MUTE", "AUX"]
    for idx, lbl in enumerate(labels):
        bx = 290.0 + idx * 79.0
        by = 96.0
        m_b = draw_text_mask(xx, py, lbl, bx, by, 11.0, 17.0, 3.0, 1.7)
        img = img * (1.0 - 0.85 * m_b[..., None]) + white * (0.85 * m_b[..., None])

    # Right Zone: MP3/PA Badge + Realistic USB Slot & 3.5 mm AUX Jack Markings!
    m_badge = draw_text_mask(xx, py, "MP3/PA", 865.0, 258.0, 16.0, 22.0, 5.0, 2.0)
    img = img * (1.0 - 0.80 * m_badge[..., None]) + white * (0.80 * m_badge[..., None])

    # USB slot recess (x=820, py=162) + label
    d_usb = sd_box(xx, py, 822.0, 166.0, 36.0, 16.0, 3.0)
    m_usb = 1.0 - smoothstep(0.0, 1.6, d_usb)
    m_usbr = 1.0 - smoothstep(0.0, 1.6, np.abs(d_usb) - 2.4)
    img = img * (1.0 - 0.85 * m_usb[..., None]) + np.array([6.0, 7.0, 9.0]) * (0.85 * m_usb[..., None])
    img = img * (1.0 - 0.65 * m_usbr[..., None]) + silver * (0.65 * m_usbr[..., None])
    m_ulbl = draw_text_mask(xx, py, "USB", 822.0, 122.0, 12.0, 17.0, 3.5, 1.7)
    img = img * (1.0 - 0.78 * m_ulbl[..., None]) + silver * (0.78 * m_ulbl[..., None])

    # 3.5 mm AUX jack circle (x=928, py=166) + label
    dr_aux = np.sqrt((xx - 928.0) ** 2 + (py - 166.0) ** 2)
    m_aux_h = 1.0 - smoothstep(11.0, 13.0, dr_aux)
    m_aux_r = 1.0 - smoothstep(1.8, 3.2, np.abs(dr_aux - 18.0))
    img = img * (1.0 - 0.90 * m_aux_h[..., None]) + np.array([5.0, 5.0, 6.0]) * (0.90 * m_aux_h[..., None])
    img = img * (1.0 - 0.75 * m_aux_r[..., None]) + silver * (0.75 * m_aux_r[..., None])
    m_albl = draw_text_mask(xx, py, "AUX", 928.0, 122.0, 12.0, 17.0, 3.5, 1.7)
    img = img * (1.0 - 0.78 * m_albl[..., None]) + silver * (0.78 * m_albl[..., None])

    write_png(os.path.join(OUT_DIR, "left_wing_pa_radio.png"), np.clip(img, 0, 255).astype(np.uint8))
    print("  Wrote COLD & DARK left_wing_pa_radio.png (1024x320)")


# ---------------------------------------------------------------------------
# 3. left_console_switches_atlas.png (512x256) — 5 UNIQUE Aux Console Switches
#    C01: Unlit satin royal-blue (#1E4396) HOLD | C02: Mirror Fold | C03: EXT PA | C04: CAM | C05: TEST
# ---------------------------------------------------------------------------
def generate_left_console_switches(rng: np.random.Generator) -> None:
    w, h = 512, 256
    base_blk = np.array([21.0, 23.0, 27.0], dtype=np.float32)
    base_blue = np.array([30.0, 67.0, 150.0], dtype=np.float32)  # #1E4396 unlit satin royal-blue!
    img = np.broadcast_to(base_blk, (h, w, 3)).copy()
    img += rng.normal(0.0, 1.3, (h, w, 1)).astype(np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 1.0 - (yy / float(h))
    col_w = w / 5.0
    white = np.array([236.0, 238.0, 242.0], dtype=np.float32)
    smoked = np.array([24.0, 32.0, 28.0], dtype=np.float32)

    for s in range(5):
        x0, x1 = int(round(s * col_w)), int(round((s + 1) * col_w))
        sub_u = (xx[:, x0:x1] - x0) / col_w
        sub_v = v[:, x0:x1]

        if s == 0:  # C01: Unlit royal-blue Hill-Holder / Bus Stop Brake (HOLD)
            img[:, x0:x1] = base_blue + rng.normal(0.0, 1.4, (h, x1 - x0, 1)).astype(np.float32)
            m = draw_text_mask(sub_u, sub_v, "HOLD", 0.50, 0.70, 0.16, 0.13, 0.03, 0.018, aa=0.012)
        elif s == 1:  # C02: Mirror Fold / Side Glass
            lx, ly = (sub_u - 0.50), (sub_v - 0.70) * 2.1
            d = np.abs(sd_box(lx, ly, -0.06, 0.0, 0.15, 0.13, 0.03))
            d = np.minimum(d, sd_arc(lx, ly, 0.12, -0.02, 0.14, -1.1, 1.2, 12))
            m = 1.0 - smoothstep(0.020, 0.036, d)
        elif s == 2:  # C03: Exterior Boarding Announcement Speaker (EXT PA)
            m1 = draw_text_mask(sub_u, sub_v, "EXT", 0.50, 0.78, 0.18, 0.11, 0.035, 0.016, aa=0.011)
            m2 = draw_text_mask(sub_u, sub_v, "PA", 0.50, 0.60, 0.20, 0.11, 0.04, 0.016, aa=0.011)
            m = np.maximum(m1, m2)
        elif s == 3:  # C04: CCTV / DVR Mode (CAM)
            m = draw_text_mask(sub_u, sub_v, "CAM", 0.50, 0.70, 0.19, 0.13, 0.035, 0.018, aa=0.012)
        else:  # C05: Dashboard Lamp / Warning Test (TEST)
            m = draw_text_mask(sub_u, sub_v, "TEST", 0.50, 0.70, 0.16, 0.12, 0.03, 0.016, aa=0.011)

        img[:, x0:x1] = img[:, x0:x1] * (1.0 - m[..., None]) + white * m[..., None]

        # Unlit dark smoked lower indicator bar
        lens_d = sd_box(sub_u, sub_v, 0.50, 0.22, 0.25, 0.038, 0.010)
        lens_m = 1.0 - smoothstep(0.0, 0.022, lens_d)
        sc = np.array([14.0, 32.0, 74.0], dtype=np.float32) if s == 0 else smoked
        img[:, x0:x1] = img[:, x0:x1] * (1.0 - lens_m[..., None]) + sc * lens_m[..., None]

    write_png(os.path.join(OUT_DIR, "left_console_switches_atlas.png"), np.clip(img, 0, 255).astype(np.uint8))
    print("  Wrote COLD & DARK left_console_switches_atlas.png (512x256)")


# ---------------------------------------------------------------------------
# 4. left_console_emg_btn.png (256x256) — Unlit Satin Crimson-Red Emergency Override Cap
# ---------------------------------------------------------------------------
def generate_left_emg_btn(rng: np.random.Generator) -> None:
    w, h = 256, 256
    base = np.array([154.0, 26.0, 26.0], dtype=np.float32)  # #9A1A1A unlit satin crimson-red!
    img = np.broadcast_to(base, (h, w, 3)).copy()
    img += rng.normal(0.0, 1.5, (h, w, 1)).astype(np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    py = (h - 1) - yy
    white = np.array([240.0, 240.0, 242.0], dtype=np.float32)

    # Recessed outer white border rectangle + crisp "EMG" + opposing door-override arrows!
    d_fr = np.abs(sd_box(xx, py, 128.0, 128.0, 96.0, 86.0, 14.0)) - 3.5
    m_fr = 1.0 - smoothstep(0.0, 2.2, d_fr)
    m_txt = draw_text_mask(xx, py, "EMG", 128.0, 152.0, 36.0, 52.0, 10.0, 4.5, aa=1.6)
    d_arr = sd_seg(xx, py, 64.0, 82.0, 114.0, 82.0)
    d_arr = np.minimum(d_arr, sd_seg(xx, py, 142.0, 82.0, 192.0, 82.0))
    d_arr = np.minimum(d_arr, sd_seg(xx, py, 82.0, 96.0, 64.0, 82.0))
    d_arr = np.minimum(d_arr, sd_seg(xx, py, 82.0, 68.0, 64.0, 82.0))
    d_arr = np.minimum(d_arr, sd_seg(xx, py, 174.0, 96.0, 192.0, 82.0))
    d_arr = np.minimum(d_arr, sd_seg(xx, py, 174.0, 68.0, 192.0, 82.0))
    m_arr = 1.0 - smoothstep(3.0, 5.0, d_arr)

    m_all = np.clip(np.maximum(np.maximum(0.65 * m_fr, m_txt), m_arr), 0.0, 1.0)
    img = img * (1.0 - m_all[..., None]) + white * m_all[..., None]
    write_png(os.path.join(OUT_DIR, "left_console_emg_btn.png"), np.clip(img, 0, 255).astype(np.uint8))
    print("  Wrote COLD & DARK left_console_emg_btn.png (256x256)")


# ---------------------------------------------------------------------------
# 5. left_console_pbrake_gate.png (512x512) — Pneumatic Brake Quadrant ((P)/PARKING <-> DRIVE)
# ---------------------------------------------------------------------------
def generate_pbrake_gate(rng: np.random.Generator) -> None:
    w, h = 512, 512
    base = np.array([22.0, 24.0, 28.0], dtype=np.float32)
    img = np.broadcast_to(base, (h, w, 3)).copy()
    img += rng.normal(0.0, 1.4, (h, w, 1)).astype(np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    py = (h - 1) - yy  # +py UP = Forward (DRIVE), lower py = Rearward (PARKING)!
    white = np.array([236.0, 238.0, 242.0], dtype=np.float32)

    # Central dark lever slot band (x in [218, 294])
    d_slot = sd_box(xx, py, 256.0, 256.0, 38.0, 180.0, 16.0)
    m_slot = 1.0 - smoothstep(0.0, 2.0, d_slot)
    img = img * (1.0 - 0.65 * m_slot[..., None]) + np.array([8.0, 9.0, 11.0]) * (0.65 * m_slot[..., None])

    # Crisp white "DRIVE" at forward top (py=458) & "(P) PARKING" at rear bottom (py=58)
    m_drv = draw_text_mask(xx, py, "DRIVE", 256.0, 466.0, 26.0, 34.0, 8.0, 3.2)
    m_prk = draw_text_mask(xx, py, "PARKING", 256.0, 44.0, 22.0, 30.0, 6.0, 2.8)
    m_p = draw_text_mask(xx, py, "(P)", 128.0, 118.0, 24.0, 34.0, 4.0, 3.2)

    # Curved double-arrow arc on both flanks of lever channel
    d_arc = sd_arc(xx, py, 256.0, 256.0, 146.0, math.radians(-50), math.radians(50), 24)
    d_arc = np.minimum(d_arc, sd_arc(xx, py, 256.0, 256.0, 146.0, math.radians(130), math.radians(230), 24))
    # Arrowheads at ends of left/right arcs
    for sx in (-1.0, 1.0):
        ax, ay_t, ay_b = 256.0 + sx * 94.0, 368.0, 144.0
        d_arc = np.minimum(d_arc, sd_seg(xx, py, ax, ay_t, ax - sx * 16.0, ay_t - 18.0))
        d_arc = np.minimum(d_arc, sd_seg(xx, py, ax, ay_t, ax + sx * 12.0, ay_t - 20.0))
        d_arc = np.minimum(d_arc, sd_seg(xx, py, ax, ay_b, ax - sx * 16.0, ay_b + 18.0))
        d_arc = np.minimum(d_arc, sd_seg(xx, py, ax, ay_b, ax + sx * 12.0, ay_b + 20.0))
    m_arc = 1.0 - smoothstep(3.2, 5.2, d_arc)

    m_all = np.clip(np.maximum(np.maximum(m_drv, m_prk), np.maximum(m_p, m_arc)), 0.0, 1.0)
    img = img * (1.0 - m_all[..., None]) + white * m_all[..., None]
    write_png(os.path.join(OUT_DIR, "left_console_pbrake_gate.png"), np.clip(img, 0, 255).astype(np.uint8))
    print("  Wrote COLD & DARK left_console_pbrake_gate.png (512x512)")


# ---------------------------------------------------------------------------
# 6. left_console_battery_decal.png (512x320) — Bilingual Amman BRT Safety Placard
#    Uses native Windows System.Drawing / GDI+ RTL Arabic shaping so مفتاح فصل البطارية
#    renders 100% authentically connected right-to-left!
# ---------------------------------------------------------------------------
def generate_battery_decal() -> None:
    out_path = os.path.join(OUT_DIR, "left_console_battery_decal.png")
    ps_script = r"""
Add-Type -AssemblyName System.Drawing
$w = 512; $h = 320
$bmp = New-Object System.Drawing.Bitmap($w, $h)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

# Clean satin white safety placard background (#ECEEEB)
$bgBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 236, 238, 235))
$g.FillRectangle($bgBrush, 0, 0, $w, $h)

# Thin authentic crimson-red border (#B41E1E)
$redPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 180, 30, 30), 10)
$g.DrawRectangle($redPen, 12, 12, $w - 24, $h - 24)

# Header red accent bar divider
$thinRed = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 180, 30, 30), 3)
$g.DrawLine($thinRed, 28, 108, $w - 28, 108)

$blackBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 22, 24, 28))
$redBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 172, 24, 24))
$blueBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 24, 72, 160))
$bluePen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 24, 72, 160), 6)
$blkPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 22, 24, 28), 5)

# Top RTL connected Arabic title: مفتاح فصل البطارية
$arFont = New-Object System.Drawing.Font("Tahoma", 28, [System.Drawing.FontStyle]::Bold)
$sfRtl = New-Object System.Drawing.StringFormat
$sfRtl.Alignment = [System.Drawing.StringAlignment]::Center
$sfRtl.LineAlignment = [System.Drawing.StringAlignment]::Center
$sfRtl.FormatFlags = [System.Drawing.StringFormatFlags]::DirectionRightToLeft
$arText = [string]([char]0x0645 + [char]0x0641 + [char]0x062A + [char]0x0627 + [char]0x062D + ' ' +
                   [char]0x0641 + [char]0x0635 + [char]0x0644 + ' ' +
                   [char]0x0627 + [char]0x0644 + [char]0x0628 + [char]0x0637 + [char]0x0627 + [char]0x0631 + [char]0x064A + [char]0x0629)
$g.DrawString($arText, $arFont, $redBrush, [float]256, [float]62, $sfRtl)

# English subtitle: Emergency Battery Switch / Master Isolator
$enFont1 = New-Object System.Drawing.Font("Arial", 20, [System.Drawing.FontStyle]::Bold)
$enFont2 = New-Object System.Drawing.Font("Arial", 16, [System.Drawing.FontStyle]::Bold)
$sfCtr = New-Object System.Drawing.StringFormat
$sfCtr.Alignment = [System.Drawing.StringAlignment]::Center
$sfCtr.LineAlignment = [System.Drawing.StringAlignment]::Center
$g.DrawString("EMERGENCY BATTERY SWITCH", $enFont1, $blackBrush, [float]256, [float]136, $sfCtr)
$g.DrawString("MASTER ISOLATOR", $enFont2, $blueBrush, [float]256, [float]168, $sfCtr)

# Left Pictogram: Automotive Battery Symbol (box + terminals + +/-)
$g.DrawRectangle($blkPen, 82, 212, 116, 68)
$g.FillRectangle($blackBrush, 102, 198, 22, 14)
$g.FillRectangle($blackBrush, 156, 198, 22, 14)
$symFont = New-Object System.Drawing.Font("Arial", 24, [System.Drawing.FontStyle]::Bold)
$g.DrawString("+", $symFont, $redBrush, 96, 228)
$g.DrawString("-", $symFont, $blackBrush, 156, 226)

# Right Pictogram: Blue Rotary Twist Arrow Icon (0 -> 90 deg OFF)
$g.DrawArc($bluePen, 314, 196, 92, 92, -135, 225)
$g.FillPolygon($blueBrush, @(
    (New-Object System.Drawing.Point(406, 238)),
    (New-Object System.Drawing.Point(390, 224)),
    (New-Object System.Drawing.Point(420, 224))
))
$g.DrawLine($redPen, 338, 242, 382, 242)
$offFont = New-Object System.Drawing.Font("Arial", 13, [System.Drawing.FontStyle]::Bold)
$g.DrawString("OFF", $offFont, $blueBrush, 342, 256)

$bmp.Save("__OUT_PATH__", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
""".replace("__OUT_PATH__", out_path)

    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0, f"Battery decal PowerShell render failed: {res.stderr}"
    print("  Wrote COLD & DARK bilingual left_console_battery_decal.png (512x320, native RTL Arabic!)")


def main() -> None:
    rng = np.random.default_rng(20260417)
    generate_left_wing_rockers(rng)
    generate_left_pa_radio(rng)
    generate_left_console_switches(rng)
    generate_left_emg_btn(rng)
    generate_pbrake_gate(rng)
    generate_battery_decal()
    print("All 6 unique Cold & Dark left-cockpit textures generated successfully.")


if __name__ == "__main__":
    main()
