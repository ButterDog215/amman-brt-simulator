"""Generate crisp textures for M4_Right_Panel_Controls and M4_ZF_Gearbox_Keypad (M2.3f).

Outputs in C:\\BRT Project\\assets\\textures\\cockpit\\:
  1. right_panel_rockers_atlas.png  (1024x256 RGB) + right_panel_rockers_emit.png
  2. right_panel_tachograph.png     (1024x420 RGB) + right_panel_tachograph_emit.png
  3. zf_keypad_face.png             (1024x440 RGB) + zf_keypad_emit.png

Uses only numpy + stdlib zlib/struct (runs cleanly under Blender's bundled Python).
"""

from __future__ import annotations

import math
import os
import struct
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


# Clean vector stroke glyph dictionary in normalized [0,1]x[0,1] cell (+y UP)
GLYPHS: dict[str, list[tuple[float, float, float, float]]] = {
    "0": [(0.2, 0.1, 0.8, 0.1), (0.8, 0.1, 0.8, 0.9), (0.8, 0.9, 0.2, 0.9), (0.2, 0.9, 0.2, 0.1)],
    "1": [(0.35, 0.75, 0.55, 0.9), (0.55, 0.9, 0.55, 0.1), (0.3, 0.1, 0.8, 0.1)],
    "2": [(0.2, 0.78, 0.35, 0.9), (0.35, 0.9, 0.72, 0.9), (0.72, 0.9, 0.82, 0.72), (0.82, 0.72, 0.2, 0.1), (0.2, 0.1, 0.84, 0.1)],
    "3": [(0.2, 0.85, 0.75, 0.88), (0.75, 0.88, 0.82, 0.70), (0.82, 0.70, 0.50, 0.52), (0.50, 0.52, 0.84, 0.32), (0.84, 0.32, 0.74, 0.12), (0.74, 0.12, 0.2, 0.12)],
    "4": [(0.70, 0.1, 0.70, 0.9), (0.70, 0.9, 0.18, 0.38), (0.18, 0.38, 0.86, 0.38)],
    "6": [(0.76, 0.86, 0.34, 0.88), (0.34, 0.88, 0.20, 0.62), (0.20, 0.62, 0.20, 0.22), (0.20, 0.22, 0.36, 0.10), (0.36, 0.10, 0.74, 0.10), (0.74, 0.10, 0.82, 0.32), (0.82, 0.32, 0.72, 0.50), (0.72, 0.50, 0.22, 0.50)],
    "A": [(0.16, 0.1, 0.50, 0.9), (0.50, 0.9, 0.84, 0.1), (0.28, 0.36, 0.72, 0.36)],
    "C": [(0.82, 0.78, 0.62, 0.90), (0.62, 0.90, 0.30, 0.86), (0.30, 0.86, 0.18, 0.50), (0.18, 0.50, 0.30, 0.14), (0.30, 0.14, 0.62, 0.10), (0.62, 0.10, 0.82, 0.22)],
    "D": [(0.22, 0.1, 0.22, 0.9), (0.22, 0.9, 0.62, 0.9), (0.62, 0.9, 0.84, 0.68), (0.84, 0.68, 0.84, 0.32), (0.84, 0.32, 0.62, 0.1), (0.62, 0.1, 0.22, 0.1)],
    "E": [(0.80, 0.9, 0.22, 0.9), (0.22, 0.9, 0.22, 0.1), (0.22, 0.1, 0.80, 0.1), (0.22, 0.50, 0.68, 0.50)],
    "G": [(0.80, 0.78, 0.55, 0.90), (0.55, 0.90, 0.24, 0.80), (0.24, 0.80, 0.20, 0.24), (0.20, 0.24, 0.52, 0.10), (0.52, 0.10, 0.82, 0.20), (0.82, 0.20, 0.82, 0.48), (0.82, 0.48, 0.54, 0.48)],
    "H": [(0.22, 0.1, 0.22, 0.9), (0.78, 0.1, 0.78, 0.9), (0.22, 0.50, 0.78, 0.50)],
    "I": [(0.34, 0.9, 0.66, 0.9), (0.50, 0.9, 0.50, 0.1), (0.34, 0.1, 0.66, 0.1)],
    "K": [(0.22, 0.1, 0.22, 0.9), (0.78, 0.9, 0.24, 0.48), (0.36, 0.56, 0.80, 0.1)],
    "L": [(0.24, 0.9, 0.24, 0.1), (0.24, 0.1, 0.80, 0.1)],
    "M": [(0.14, 0.1, 0.14, 0.9), (0.14, 0.9, 0.50, 0.42), (0.50, 0.42, 0.86, 0.9), (0.86, 0.9, 0.86, 0.1)],
    "N": [(0.22, 0.1, 0.22, 0.9), (0.22, 0.9, 0.78, 0.1), (0.78, 0.1, 0.78, 0.9)],
    "O": [(0.30, 0.9, 0.70, 0.9), (0.70, 0.9, 0.84, 0.68), (0.84, 0.68, 0.84, 0.32), (0.84, 0.32, 0.70, 0.1), (0.70, 0.1, 0.30, 0.1), (0.30, 0.1, 0.16, 0.32), (0.16, 0.32, 0.16, 0.68), (0.16, 0.68, 0.30, 0.9)],
    "R": [(0.22, 0.1, 0.22, 0.9), (0.22, 0.9, 0.68, 0.9), (0.68, 0.9, 0.82, 0.74), (0.82, 0.74, 0.82, 0.58), (0.82, 0.58, 0.66, 0.48), (0.66, 0.48, 0.22, 0.48), (0.50, 0.48, 0.84, 0.1)],
    "V": [(0.18, 0.9, 0.50, 0.1), (0.50, 0.1, 0.82, 0.9)],
    ":": [(0.48, 0.68, 0.52, 0.68), (0.48, 0.32, 0.52, 0.32)],
    "/": [(0.22, 0.1, 0.78, 0.9)],
    "k": [(0.24, 0.1, 0.24, 0.88), (0.72, 0.60, 0.26, 0.36), (0.40, 0.44, 0.76, 0.1)],
    "m": [(0.12, 0.1, 0.12, 0.60), (0.12, 0.60, 0.50, 0.60), (0.50, 0.60, 0.50, 0.1), (0.50, 0.60, 0.88, 0.60), (0.88, 0.60, 0.88, 0.1)],
    "h": [(0.22, 0.1, 0.22, 0.88), (0.22, 0.52, 0.74, 0.52), (0.74, 0.52, 0.74, 0.1)],
    "^": [(0.20, 0.28, 0.50, 0.76), (0.50, 0.76, 0.80, 0.28)],
    "v": [(0.20, 0.72, 0.50, 0.24), (0.50, 0.24, 0.80, 0.72)],
}


def draw_text_mask(
    px: np.ndarray,
    py: np.ndarray,
    text: str,
    cx: float,
    cy: float,
    char_w: float,
    char_h: float,
    spacing: float,
    stroke: float,
    aa: float = 1.4,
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


def draw_rocker_icon(u: np.ndarray, v: np.ndarray, slot: int) -> np.ndarray:
    """Draw crisp automotive bus pictogram in local cell u in [0,1], v in [0,1] (+v UP)."""
    # Icon lives in upper half: center (0.50, 0.68), normalized local coords (lx, ly)
    lx = (u - 0.50) * 1.0
    ly = (v - 0.68) * 2.4  # aspect-corrected since each cell is 64x256 (1:4)!
    d = np.full_like(u, 1e6)

    if slot == 0:  # Headlights (D-dome + angled rays)
        d = np.minimum(d, sd_arc(lx, ly, 0.04, 0.0, 0.16, -math.pi * 0.48, math.pi * 0.48, 16))
        d = np.minimum(d, sd_seg(lx, ly, 0.04, -0.16, 0.04, 0.16))
        for ry in (-0.11, 0.0, 0.11):
            d = np.minimum(d, sd_seg(lx, ly, -0.26, ry - 0.05, -0.05, ry))
    elif slot == 1:  # Fog lights (D + vertical wavy line)
        d = np.minimum(d, sd_arc(lx, ly, 0.06, 0.0, 0.15, -math.pi * 0.48, math.pi * 0.48, 14))
        d = np.minimum(d, sd_seg(lx, ly, 0.06, -0.15, 0.06, 0.15))
        for ry in (-0.10, 0.0, 0.10):
            d = np.minimum(d, sd_seg(lx, ly, -0.26, ry, -0.04, ry))
        d = np.minimum(d, sd_seg(lx, ly, -0.16, -0.16, -0.12, 0.16))
    elif slot == 2:  # Cabin interior lights (bulb + rays)
        d = np.minimum(d, np.abs(np.sqrt(lx ** 2 + (ly - 0.03) ** 2) - 0.11))
        d = np.minimum(d, sd_seg(lx, ly, -0.07, -0.14, 0.07, -0.14))
        for a_deg in (0, 45, 90, 135, 180, 225, 315):
            a = math.radians(a_deg)
            d = np.minimum(d, sd_seg(lx, ly, 0.16 * math.cos(a), 0.03 + 0.16 * math.sin(a),
                                     0.24 * math.cos(a), 0.03 + 0.24 * math.sin(a)))
    elif slot == 3:  # AC Fan (4-blade hub)
        d = np.minimum(d, np.abs(np.sqrt(lx ** 2 + ly ** 2) - 0.05))
        for a_deg in (0, 90, 180, 270):
            a = math.radians(a_deg)
            d = np.minimum(d, sd_seg(lx, ly, 0.05 * math.cos(a), 0.05 * math.sin(a),
                                     0.21 * math.cos(a + 0.25), 0.21 * math.sin(a + 0.25)))
            d = np.minimum(d, sd_arc(lx, ly, 0.13 * math.cos(a + 0.15), 0.13 * math.sin(a + 0.15), 0.08, a - 0.5, a + 1.2, 8))
    elif slot == 4:  # Defrost windshield
        d = np.minimum(d, sd_arc(lx, ly, 0.0, -0.35, 0.48, math.radians(58), math.radians(122), 14))
        d = np.minimum(d, sd_seg(lx, ly, -0.25, 0.06, -0.17, -0.12))
        d = np.minimum(d, sd_seg(lx, ly, 0.25, 0.06, 0.17, -0.12))
        d = np.minimum(d, sd_seg(lx, ly, -0.17, -0.12, 0.17, -0.12))
        for rx in (-0.09, 0.0, 0.09):
            d = np.minimum(d, sd_seg(lx, ly, rx, -0.18, rx + 0.02, 0.02))
    elif slot == 5:  # ECAS Kneeling (tilted bus outline + down arrow)
        d = np.minimum(d, sd_seg(lx, ly, -0.24, 0.10, 0.22, 0.00))
        d = np.minimum(d, sd_seg(lx, ly, 0.22, 0.00, 0.20, -0.14))
        d = np.minimum(d, sd_seg(lx, ly, -0.24, -0.06, 0.20, -0.14))
        d = np.minimum(d, sd_seg(lx, ly, -0.24, 0.10, -0.24, -0.06))
        d = np.minimum(d, sd_seg(lx, ly, 0.10, 0.22, 0.10, 0.06))
        d = np.minimum(d, sd_seg(lx, ly, 0.04, 0.12, 0.10, 0.06))
        d = np.minimum(d, sd_seg(lx, ly, 0.16, 0.12, 0.10, 0.06))
    elif slot in (6, 7):  # Door 1 & Door 2 (opposing arrows + door frame)
        d = np.minimum(d, sd_box(lx, ly, 0.0, 0.0, 0.23, 0.18, 0.02))
        d = np.abs(d)
        d = np.minimum(d, sd_seg(lx, ly, 0.0, -0.16, 0.0, 0.16))
        d = np.minimum(d, sd_seg(lx, ly, -0.16, 0.0, -0.05, 0.0))
        d = np.minimum(d, sd_seg(lx, ly, 0.05, 0.0, 0.16, 0.0))
        if slot == 7:
            d = np.minimum(d, sd_seg(lx, ly, -0.10, 0.10, -0.10, 0.16))
            d = np.minimum(d, sd_seg(lx, ly, 0.10, 0.10, 0.10, 0.16))
    elif slot == 8:  # Ramp / Wheelchair
        d = np.minimum(d, np.abs(np.sqrt((lx + 0.04) ** 2 + (ly + 0.06) ** 2) - 0.10))
        d = np.minimum(d, sd_seg(lx, ly, -0.04, 0.16, -0.04, 0.02))
        d = np.minimum(d, sd_seg(lx, ly, -0.04, 0.02, 0.14, 0.02))
        d = np.minimum(d, sd_seg(lx, ly, 0.14, 0.02, 0.20, -0.14))
    elif slot == 9:  # Hazard double triangle
        for sc in (1.0, 0.56):
            d = np.minimum(d, sd_seg(lx, ly, 0.0, 0.20 * sc, -0.22 * sc, -0.16 * sc))
            d = np.minimum(d, sd_seg(lx, ly, -0.22 * sc, -0.16 * sc, 0.22 * sc, -0.16 * sc))
            d = np.minimum(d, sd_seg(lx, ly, 0.22 * sc, -0.16 * sc, 0.0, 0.20 * sc))
    elif slot == 10:  # Wiper wash
        d = np.minimum(d, sd_arc(lx, ly, 0.0, -0.25, 0.36, math.radians(52), math.radians(128), 12))
        d = np.minimum(d, sd_seg(lx, ly, 0.0, -0.14, 0.14, 0.14))
    elif slot == 11:  # Mirror heat
        d = np.minimum(d, np.abs(sd_box(lx, ly, 0.0, 0.0, 0.18, 0.16, 0.04)))
        for rx in (-0.07, 0.0, 0.07):
            d = np.minimum(d, sd_seg(lx, ly, rx, -0.09, rx + 0.02, 0.09))
    elif slot == 12:  # Exhaust brake / Aux
        d = np.minimum(d, np.abs(np.sqrt(lx ** 2 + ly ** 2) - 0.12))
        d = np.minimum(d, sd_arc(lx, ly, 0.0, 0.0, 0.19, -0.9, 0.9, 10))
        d = np.minimum(d, sd_arc(lx, ly, 0.0, 0.0, 0.19, math.pi - 0.9, math.pi + 0.9, 10))
        d = np.minimum(d, sd_seg(lx, ly, -0.09, -0.07, 0.09, 0.07))
    elif slot == 13:  # Driver fan
        d = np.minimum(d, np.abs(np.sqrt(lx ** 2 + ly ** 2) - 0.16))
        d = np.minimum(d, sd_seg(lx, ly, -0.12, 0.0, 0.12, 0.0))
        d = np.minimum(d, sd_seg(lx, ly, 0.0, -0.12, 0.0, 0.12))
    elif slot == 14:  # Destination LED Sign
        d = np.minimum(d, np.abs(sd_box(lx, ly, 0.0, 0.0, 0.24, 0.12, 0.02)))
        for rx in (-0.14, -0.05, 0.05, 0.14):
            d = np.minimum(d, np.sqrt((lx - rx) ** 2 + ly ** 2) - 0.022)
    else:  # Slot 15: Roof hatch
        d = np.minimum(d, sd_seg(lx, ly, -0.22, -0.06, 0.22, -0.06))
        d = np.minimum(d, sd_seg(lx, ly, -0.16, 0.10, 0.18, 0.02))
        d = np.minimum(d, sd_seg(lx, ly, 0.0, -0.16, 0.0, 0.16))

    return 1.0 - smoothstep(0.020, 0.036, d)


def generate_rockers_atlas(rng: np.random.Generator) -> None:
    w, h = 1024, 256
    base = np.array([21.0, 23.0, 26.0], dtype=np.float32)  # #15171A matte black
    img = np.broadcast_to(base, (h, w, 3)).copy()
    img += rng.normal(0.0, 1.4, (h, w, 1)).astype(np.float32)
    emit = np.zeros((h, w, 3), dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 1.0 - (yy / float(h))  # +v UP!
    col_w = w / 16.0
    white = np.array([240.0, 242.0, 246.0], dtype=np.float32)
    pale_gray = np.array([150.0, 158.0, 168.0], dtype=np.float32)
    green_glow = np.array([28.0, 232.0, 98.0], dtype=np.float32)
    red_hazard = np.array([235.0, 48.0, 40.0], dtype=np.float32)

    for s in range(16):
        x0 = int(round(s * col_w))
        x1 = int(round((s + 1) * col_w))
        sub_u = (xx[:, x0:x1] - x0) / col_w
        sub_v = v[:, x0:x1]

        # Bank 2 (slots 8..15): authentic two-tone subtle pale-gray translucent lower actuator half!
        if s >= 8:
            lower_m = (1.0 - smoothstep(0.36, 0.40, sub_v)) * smoothstep(0.04, 0.08, sub_v) * smoothstep(0.08, 0.14, sub_u) * (1.0 - smoothstep(0.86, 0.92, sub_u))
            img[:, x0:x1] = img[:, x0:x1] * (1.0 - 0.72 * lower_m[..., None]) + pale_gray * (0.72 * lower_m[..., None])
        else:
            # Subtle white/pale-gray lower actuator bar on Bank 1
            bar_d = sd_box(sub_u, sub_v, 0.50, 0.20, 0.24, 0.032, 0.010)
            bar_m = 1.0 - smoothstep(0.0, 0.025, bar_d)
            if s == 6:  # Bank 1 Switch #7: vivid glowing emerald-green indicator lens!
                lens_d = sd_box(sub_u, sub_v, 0.50, 0.20, 0.28, 0.055, 0.015)
                lens_m = 1.0 - smoothstep(0.0, 0.028, lens_d)
                img[:, x0:x1] = img[:, x0:x1] * (1.0 - lens_m[..., None]) + green_glow * lens_m[..., None]
                emit[:, x0:x1] = np.maximum(emit[:, x0:x1], green_glow * lens_m[..., None])
            else:
                img[:, x0:x1] = img[:, x0:x1] * (1.0 - 0.55 * bar_m[..., None]) + pale_gray * (0.55 * bar_m[..., None])

        # Upper crisp pictogram icon
        icon_m = draw_rocker_icon(sub_u, sub_v, s)
        col = red_hazard if s == 9 else white
        img[:, x0:x1] = img[:, x0:x1] * (1.0 - icon_m[..., None]) + col * icon_m[..., None]
        if s == 9:
            emit[:, x0:x1] = np.maximum(emit[:, x0:x1], red_hazard * 0.45 * icon_m[..., None])

    write_png(os.path.join(OUT_DIR, "right_panel_rockers_atlas.png"), np.clip(img, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "right_panel_rockers_emit.png"), np.clip(emit, 0, 255).astype(np.uint8))
    print("  Wrote right_panel_rockers_atlas.png & right_panel_rockers_emit.png")


def generate_tachograph(rng: np.random.Generator) -> None:
    w, h = 1024, 420
    base = np.array([20.0, 22.0, 25.0], dtype=np.float32)  # #141619 matte black
    img = np.broadcast_to(base, (h, w, 3)).copy()
    img += rng.normal(0.0, 1.5, (h, w, 1)).astype(np.float32)
    emit = np.zeros((h, w, 3), dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    py = (h - 1) - yy  # +py UP in pixels!

    # 1. Upper-left recessed dark-green backlit miniature LCD (x in [54, 446], py in [218, 368])
    lcd_bg = np.array([15.0, 48.0, 26.0], dtype=np.float32)
    lcd_fg = np.array([123.0, 242.0, 154.0], dtype=np.float32)  # #7BF29A crisp pale-green LCD!
    d_lcd = sd_box(xx, py, 250.0, 294.0, 194.0, 74.0, 10.0)
    m_lcd = 1.0 - smoothstep(0.0, 2.0, d_lcd)
    d_lcd_rim = np.abs(d_lcd) - 3.5
    m_rim = 1.0 - smoothstep(0.0, 2.0, d_lcd_rim)

    img = img * (1.0 - m_lcd[..., None]) + lcd_bg * m_lcd[..., None]
    img = img * (1.0 - 0.5 * m_rim[..., None]) + np.array([48.0, 52.0, 58.0]) * (0.5 * m_rim[..., None])
    emit = np.maximum(emit, lcd_bg * 0.45 * m_lcd[..., None])

    # Crisp LCD text: "14:06  0 km/h"
    m_txt1 = draw_text_mask(xx, py, "14:06", 156.0, 314.0, 24.0, 42.0, 7.0, 2.8)
    m_txt2 = draw_text_mask(xx, py, "0 km/h", 342.0, 314.0, 18.0, 34.0, 5.0, 2.4)
    m_bar = 1.0 - smoothstep(0.0, 1.5, sd_box(xx, py, 250.0, 252.0, 165.0, 3.0, 1.0))
    m_lcd_all = np.clip(np.maximum(np.maximum(m_txt1, m_txt2), 0.5 * m_bar), 0.0, 1.0) * m_lcd
    img = img * (1.0 - m_lcd_all[..., None]) + lcd_fg * m_lcd_all[..., None]
    emit = np.maximum(emit, lcd_fg * 0.85 * m_lcd_all[..., None])

    # 2. Slim SD/Driver-Card slot below LCD + 4 silver-outlined circular buttons (M, ^, v, OK)
    d_slot = sd_box(xx, py, 250.0, 174.0, 140.0, 7.0, 3.0)
    m_slot = 1.0 - smoothstep(0.0, 1.5, d_slot)
    img = img * (1.0 - 0.85 * m_slot[..., None]) + np.array([6.0, 7.0, 8.0]) * (0.85 * m_slot[..., None])

    silver = np.array([185.0, 192.0, 202.0], dtype=np.float32)
    white = np.array([235.0, 238.0, 242.0], dtype=np.float32)
    btn_labels = ["M", "^", "v", "OK"]
    for idx, lbl in enumerate(btn_labels):
        bx = 108.0 + idx * 94.0
        by = 92.0
        dr = np.sqrt((xx - bx) ** 2 + (py - by) ** 2)
        m_ring = 1.0 - smoothstep(1.8, 3.4, np.abs(dr - 28.0))
        m_lbl = draw_text_mask(xx, py, lbl, bx, by, 14.0 if len(lbl) == 1 else 11.0, 22.0, 3.5, 2.0)
        img = img * (1.0 - 0.7 * m_ring[..., None]) + silver * (0.7 * m_ring[..., None])
        img = img * (1.0 - m_lbl[..., None]) + white * m_lbl[..., None]

    # 3. Right Side Matte-Black Technical Label Panel + Twin Circular CE / KL Icons
    d_div = sd_seg(xx, py, 486.0, 42.0, 486.0, 376.0)
    m_div = 1.0 - smoothstep(1.2, 2.8, d_div)
    img = img * (1.0 - 0.45 * m_div[..., None]) + silver * (0.45 * m_div[..., None])

    m_brand = draw_text_mask(xx, py, "KING LONG", 730.0, 326.0, 26.0, 34.0, 8.0, 2.6)
    m_sub = draw_text_mask(xx, py, "CAN / VDR", 730.0, 260.0, 16.0, 22.0, 6.0, 1.8)
    img = img * (1.0 - 0.85 * m_brand[..., None]) + white * (0.85 * m_brand[..., None])
    img = img * (1.0 - 0.55 * m_sub[..., None]) + silver * (0.55 * m_sub[..., None])

    # Subtle micro-spec line bars
    for row_y, bw in ((210.0, 180.0), (186.0, 150.0)):
        m_ln = 1.0 - smoothstep(0.0, 1.5, sd_box(xx, py, 730.0, row_y, bw, 2.5, 1.0))
        img = img * (1.0 - 0.30 * m_ln[..., None]) + silver * (0.30 * m_ln[..., None])

    # Twin circular CE & KL badge icons bottom-right
    for bx, lbl in ((835.0, "CE"), (925.0, "KL")):
        by = 96.0
        dr = np.sqrt((xx - bx) ** 2 + (py - by) ** 2)
        m_c = 1.0 - smoothstep(1.8, 3.2, np.abs(dr - 30.0))
        m_l = draw_text_mask(xx, py, lbl, bx, by, 13.0, 20.0, 4.0, 2.0)
        img = img * (1.0 - 0.75 * m_c[..., None]) + white * (0.75 * m_c[..., None])
        img = img * (1.0 - 0.85 * m_l[..., None]) + white * (0.85 * m_l[..., None])

    write_png(os.path.join(OUT_DIR, "right_panel_tachograph.png"), np.clip(img, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "right_panel_tachograph_emit.png"), np.clip(emit, 0, 255).astype(np.uint8))
    print("  Wrote right_panel_tachograph.png & right_panel_tachograph_emit.png")


def generate_zf_keypad(rng: np.random.Generator) -> None:
    """1024x440: 2 rows x 6 cols — Upper row 6 mode buttons, Lower row 1 2 3 D N R w/ vivid green bars!"""
    w, h = 1024, 440
    base = np.array([22.0, 24.0, 28.0], dtype=np.float32)
    img = np.broadcast_to(base, (h, w, 3)).copy()
    img += rng.normal(0.0, 1.4, (h, w, 1)).astype(np.float32)
    emit = np.zeros((h, w, 3), dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    py = (h - 1) - yy  # +py UP!

    col_w = w / 6.0
    white = np.array([242.0, 244.0, 248.0], dtype=np.float32)
    soft_w = np.array([196.0, 202.0, 210.0], dtype=np.float32)
    green = np.array([28.0, 232.0, 98.0], dtype=np.float32)  # #1CE862 vivid glowing emerald green!

    # Upper Row (py in [220, 440]): 6 secondary mode/diagnostic buttons
    top_labels = ["M", "ECO", "HILL", "DIAG", "^", "v"]
    for idx, lbl in enumerate(top_labels):
        cx = (idx + 0.5) * col_w
        cy = 330.0
        cw = 22.0 if len(lbl) <= 2 else (18.0 if len(lbl) == 3 else 15.0)
        ch = 44.0 if len(lbl) <= 2 else 32.0
        m = draw_text_mask(xx, py, lbl, cx, cy, cw, ch, 5.0, 3.0)
        img = img * (1.0 - 0.85 * m[..., None]) + soft_w * (0.85 * m[..., None])
        # Subtle recessed border frame per cap
        d_b = np.abs(sd_box(xx, py, cx, cy, col_w * 0.43, 88.0, 12.0)) - 2.0
        mb = 1.0 - smoothstep(0.0, 2.0, d_b)
        img = img * (1.0 - 0.25 * mb[..., None]) + np.array([62.0, 66.0, 72.0]) * (0.25 * mb[..., None])

    # Lower Row (py in [0, 220]): 6 primary ZF Ecolife gear buttons (1, 2, 3, D, N, R) + glowing emerald-green bars!
    bot_labels = ["1", "2", "3", "D", "N", "R"]
    for idx, lbl in enumerate(bot_labels):
        cx = (idx + 0.5) * col_w
        cy_lbl = 138.0
        cy_bar = 54.0
        m_l = draw_text_mask(xx, py, lbl, cx, cy_lbl, 46.0, 76.0, 6.0, 5.5)
        img = img * (1.0 - m_l[..., None]) + white * m_l[..., None]
        emit = np.maximum(emit, white * 0.35 * m_l[..., None])

        # Vivid glowing emerald-green backlit indicator bar beneath each gear letter!
        d_g = sd_box(xx, py, cx, cy_bar, col_w * 0.31, 18.0, 6.0)
        m_g = 1.0 - smoothstep(0.0, 2.4, d_g)
        img = img * (1.0 - m_g[..., None]) + green * m_g[..., None]
        emit = np.maximum(emit, green * m_g[..., None])

    write_png(os.path.join(OUT_DIR, "zf_keypad_face.png"), np.clip(img, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "zf_keypad_emit.png"), np.clip(emit, 0, 255).astype(np.uint8))
    print("  Wrote zf_keypad_face.png & zf_keypad_emit.png")


def generate_aux_meter(rng: np.random.Generator) -> None:
    """256x176: Compact lower-right auxiliary digital timer/meter (recessed pale-gray LCD '00:00' + tiny red LED dot)."""
    w, h = 256, 176
    base = np.array([22.0, 24.0, 27.0], dtype=np.float32)
    img = np.broadcast_to(base, (h, w, 3)).copy()
    img += rng.normal(0.0, 1.2, (h, w, 1)).astype(np.float32)
    emit = np.zeros((h, w, 3), dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    py = (h - 1) - yy  # +py UP!

    # Recessed pale-gray LCD window (centered slightly upper-left)
    lcd_bg = np.array([154.0, 164.0, 158.0], dtype=np.float32)
    lcd_fg = np.array([24.0, 30.0, 28.0], dtype=np.float32)
    d_lcd = sd_box(xx, py, 128.0, 102.0, 96.0, 44.0, 6.0)
    m_lcd = 1.0 - smoothstep(0.0, 1.8, d_lcd)
    d_rim = np.abs(d_lcd) - 2.5
    m_rim = 1.0 - smoothstep(0.0, 1.5, d_rim)

    img = img * (1.0 - m_lcd[..., None]) + lcd_bg * m_lcd[..., None]
    img = img * (1.0 - 0.55 * m_rim[..., None]) + np.array([10.0, 11.0, 13.0]) * (0.55 * m_rim[..., None])
    emit = np.maximum(emit, lcd_bg * 0.22 * m_lcd[..., None])

    # Crisp dark digital "00:00" digits on pale-gray LCD
    m_txt = draw_text_mask(xx, py, "00:00", 128.0, 102.0, 26.0, 46.0, 7.0, 3.0, aa=1.2) * m_lcd
    img = img * (1.0 - 0.92 * m_txt[..., None]) + lcd_fg * (0.92 * m_txt[..., None])

    # Tiny red status LED dot in lower-right bezel corner + 2 tiny micro-button ticks on left
    red_led = np.array([245.0, 38.0, 32.0], dtype=np.float32)
    dr = np.sqrt((xx - 208.0) ** 2 + (py - 30.0) ** 2)
    m_dot = 1.0 - smoothstep(4.5, 6.8, dr)
    img = img * (1.0 - m_dot[..., None]) + red_led * m_dot[..., None]
    emit = np.maximum(emit, red_led * 0.95 * m_dot[..., None])

    silver = np.array([175.0, 180.0, 188.0], dtype=np.float32)
    for bx in (56.0, 96.0):
        d_b = sd_box(xx, py, bx, 30.0, 12.0, 6.0, 2.5)
        m_b = 1.0 - smoothstep(0.0, 1.4, d_b)
        img = img * (1.0 - 0.35 * m_b[..., None]) + silver * (0.35 * m_b[..., None])

    write_png(os.path.join(OUT_DIR, "right_panel_aux_meter.png"), np.clip(img, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "right_panel_aux_meter_emit.png"), np.clip(emit, 0, 255).astype(np.uint8))
    print("  Wrote right_panel_aux_meter.png & right_panel_aux_meter_emit.png")


def main() -> None:
    rng = np.random.default_rng(20260415)
    generate_rockers_atlas(rng)
    generate_tachograph(rng)
    generate_zf_keypad(rng)
    generate_aux_meter(rng)
    print("All right-panel, ZF keypad & aux meter textures generated successfully.")


if __name__ == "__main__":
    main()
