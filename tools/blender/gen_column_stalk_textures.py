"""Generate crisp OEM King Long steering column stalk pictogram PBR textures.

Outputs in C:\\BRT Project\\assets\\textures\\cockpit\\:
  1. stalk_left_signal_icons.png   (512x512 RGB)  — Turn arrows, high-beam, wiper/washer
  2. stalk_right_retarder_icons.png (512x512 RGB) — Progressive 5-bar stage wedge + retarder icon
  3. stalk_retarder_endcap.png     (256x256 RGB)  — Exhaust-brake / auxiliary end-cap push button

Uses only numpy + stdlib zlib/struct (runs under Blender's bundled Python).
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


def make_plastic_base(size: int, rng: np.random.Generator) -> np.ndarray:
    """Deep matte-satin automotive black (#141619) with fine molded micro-grain."""
    base = np.array([20.0, 22.0, 25.0], dtype=np.float32)
    n1 = rng.normal(0.0, 1.8, (size, size)).astype(np.float32)
    # Soft 2x2 box blur for micro-stipple
    n1 = 0.25 * (n1 + np.roll(n1, 1, 0) + np.roll(n1, 1, 1) + np.roll(np.roll(n1, 1, 0), 1, 1))
    img = base[None, None, :] + n1[..., None]
    return img


def sd_segment(px: np.ndarray, py: np.ndarray, ax: float, ay: float, bx: float, by: float) -> np.ndarray:
    pax = px - ax
    pay = py - ay
    bax = bx - ax
    bay = by - ay
    h = np.clip((pax * bax + pay * bay) / (bax * bax + bay * bay + 1e-12), 0.0, 1.0)
    dx = pax - bax * h
    dy = pay - bay * h
    return np.sqrt(dx * dx + dy * dy)


def sd_box(px: np.ndarray, py: np.ndarray, cx: float, cy: float, hx: float, hy: float, r: float = 0.0) -> np.ndarray:
    qx = np.abs(px - cx) - (hx - r)
    qy = np.abs(py - cy) - (hy - r)
    return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - r


def sd_triangle(px: np.ndarray, py: np.ndarray, p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float]) -> np.ndarray:
    """Exact signed distance to a CCW 2D triangle."""
    e0x, e0y = p1[0] - p0[0], p1[1] - p0[1]
    e1x, e1y = p2[0] - p1[0], p2[1] - p1[1]
    e2x, e2y = p0[0] - p2[0], p0[1] - p2[1]

    v0x, v0y = px - p0[0], py - p0[1]
    v1x, v1y = px - p1[0], py - p1[1]
    v2x, v2y = px - p2[0], py - p2[1]

    pq0x = v0x - e0x * np.clip((v0x * e0x + v0y * e0y) / (e0x * e0x + e0y * e0y + 1e-12), 0.0, 1.0)
    pq0y = v0y - e0y * np.clip((v0x * e0x + v0y * e0y) / (e0x * e0x + e0y * e0y + 1e-12), 0.0, 1.0)

    pq1x = v1x - e1x * np.clip((v1x * e1x + v1y * e1y) / (e1x * e1x + e1y * e1y + 1e-12), 0.0, 1.0)
    pq1y = v1y - e1y * np.clip((v1x * e1x + v1y * e1y) / (e1x * e1x + e1y * e1y + 1e-12), 0.0, 1.0)

    pq2x = v2x - e2x * np.clip((v2x * e2x + v2y * e2y) / (e2x * e2x + e2y * e2y + 1e-12), 0.0, 1.0)
    pq2y = v2y - e2y * np.clip((v2x * e2x + v2y * e2y) / (e2x * e2x + e2y * e2y + 1e-12), 0.0, 1.0)

    s = math.copysign(1.0, e0x * e2y - e0y * e2x)
    d0 = pq0x * pq0x + pq0y * pq0y
    d1 = pq1x * pq1x + pq1y * pq1y
    d2 = pq2x * pq2x + pq2y * pq2y
    c0 = s * (v0x * e0y - v0y * e0x)
    c1 = s * (v1x * e1y - v1y * e1x)
    c2 = s * (v2x * e2y - v2y * e2x)

    min_d = np.minimum(np.minimum(d0, d1), d2)
    min_c = np.minimum(np.minimum(c0, c1), c2)
    return -np.sqrt(min_d) * np.sign(min_c)


def sd_arc(px: np.ndarray, py: np.ndarray, cx: float, cy: float, radius: float, ang_start: float, ang_end: float, n_seg: int = 24) -> np.ndarray:
    d = np.full_like(px, 1e6)
    pts = [(cx + radius * math.cos(ang_start + (ang_end - ang_start) * (i / float(n_seg))),
            cy + radius * math.sin(ang_start + (ang_end - ang_start) * (i / float(n_seg))))
           for i in range(n_seg + 1)]
    for i in range(n_seg):
        d = np.minimum(d, sd_segment(px, py, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]))
    return d


def composite_white(img: np.ndarray, mask: np.ndarray) -> np.ndarray:
    white = np.array([236.0, 238.0, 242.0], dtype=np.float32)  # #ECEEF2
    m = np.clip(mask, 0.0, 1.0)[..., None]
    return img * (1.0 - m) + white[None, None, :] * m


def generate_left_signal_icons(rng: np.random.Generator) -> None:
    """512x512 driver-facing left stalk face: u in [0,1] left(outer tip)->right(inner), v in [0,1] bot->top."""
    size = 512
    img = make_plastic_base(size, rng)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / float(size)
    v = 1.0 - (yy / float(size))  # +v UP in Blender UV space!

    mask = np.zeros((size, size), dtype=np.float32)
    aa = 0.0028

    # 1. Outer Zone (u ~ 0.12..0.33, v ~ 0.50): Wiper Windshield Arc + Blade + Washer Spray
    wcx, wcy = 0.225, 0.37
    # Curved top & bottom windshield boundary arcs
    d_w = np.minimum(
        sd_arc(u, v, wcx, wcy, 0.185, math.radians(54), math.radians(126), 20),
        sd_arc(u, v, wcx, wcy, 0.090, math.radians(54), math.radians(126), 16),
    )
    # Left & right angled windshield pillars
    for ang_d in (54.0, 126.0):
        a = math.radians(ang_d)
        d_w = np.minimum(d_w, sd_segment(u, v, wcx + 0.090 * math.cos(a), wcy + 0.090 * math.sin(a),
                                         wcx + 0.185 * math.cos(a), wcy + 0.185 * math.sin(a)))
    # Wiper blade arm pivoting up-right + pivot dot
    d_w = np.minimum(d_w, sd_segment(u, v, wcx, wcy + 0.055, wcx + 0.068, wcy + 0.19))
    d_w = np.minimum(d_w, np.sqrt((u - wcx) ** 2 + (v - (wcy + 0.055)) ** 2) - 0.008)
    # Washer spray fountain arcs (dashed dots)
    for sign in (-1.0, 1.0):
        for k in range(3):
            sx = wcx + sign * (0.013 + k * 0.016)
            sy = wcy + 0.140 + (0.028 - k * 0.010)
            d_w = np.minimum(d_w, np.sqrt((u - sx) ** 2 + (v - sy) ** 2) - 0.004)
    mask = np.maximum(mask, 1.0 - smoothstep(0.0055, 0.0055 + aa, d_w))

    # 2. Center Zone (u ~ 0.40..0.58, v ~ 0.50): High-Beam Headlamp Symbol (D-dome + 4 horizontal rays)
    hcx, hcy = 0.50, 0.50
    # Vertical chord of D-dome + semicircular right dome
    d_h = sd_arc(u, v, hcx, hcy, 0.056, math.radians(-85), math.radians(85), 24)
    d_h = np.minimum(d_h, sd_segment(u, v, hcx + 0.005, hcy - 0.056, hcx + 0.005, hcy + 0.056))
    # 4 crisp horizontal light rays extending left from dome
    for ry in (-0.042, -0.014, 0.014, 0.042):
        d_h = np.minimum(d_h, sd_segment(u, v, hcx - 0.088, hcy + ry, hcx - 0.018, hcy + ry))
    mask = np.maximum(mask, 1.0 - smoothstep(0.0065, 0.0065 + aa, d_h))

    # 3. Inner Zone (u ~ 0.64..0.88, v ~ 0.50): Distinct Opposing Turn Signal Arrows (◄  ►)
    t_left = sd_triangle(u, v, (0.642, 0.500), (0.706, 0.562), (0.706, 0.438))
    b_left = sd_box(u, v, 0.722, 0.500, 0.020, 0.024, 0.002)
    t_right = sd_triangle(u, v, (0.878, 0.500), (0.814, 0.438), (0.814, 0.562))
    b_right = sd_box(u, v, 0.798, 0.500, 0.020, 0.024, 0.002)

    d_arr = np.minimum(np.minimum(t_left, b_left), np.minimum(t_right, b_right))
    mask = np.maximum(mask, 1.0 - smoothstep(0.0, aa, d_arr))

    # Subtle crisp divider hairlines between icon zones
    for dx in (0.375, 0.615):
        d_div = sd_segment(u, v, dx, 0.36, dx, 0.64)
        mask = np.maximum(mask, 0.35 * (1.0 - smoothstep(0.002, 0.004, d_div)))

    img = composite_white(img, mask)
    write_png(os.path.join(OUT_DIR, "stalk_left_signal_icons.png"), np.clip(img, 0, 255).astype(np.uint8))
    print("  Wrote stalk_left_signal_icons.png")


def generate_right_retarder_icons(rng: np.random.Generator) -> None:
    """512x512 driver-facing right retarder paddle: progressive 5-bar stage wedge + retarder icon."""
    size = 512
    img = make_plastic_base(size, rng)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / float(size)          # 0 = inner base -> 1 = outer tip
    v = 1.0 - (yy / float(size))  # 0 = bottom -> 1 = top

    mask = np.zeros((size, size), dtype=np.float32)
    aa = 0.0030

    # 1. Progressive Stepped 5-Bar White Retarder Stage Wedge (u in [0.10, 0.56])
    # Bars increase cleanly in height & slightly in width from base (Stage 0/1) toward tip (Stage 4)!
    bar_specs = [
        # (u_center, half_w, v_bot, v_top)
        (0.145, 0.020, 0.42, 0.51),  # Bar 1 (Stage 0/1)
        (0.235, 0.022, 0.40, 0.55),  # Bar 2
        (0.328, 0.024, 0.38, 0.60),  # Bar 3
        (0.425, 0.026, 0.36, 0.65),  # Bar 4
        (0.525, 0.028, 0.34, 0.71),  # Bar 5 (Max Retarder)
    ]
    d_bars = np.full((size, size), 1e6, dtype=np.float32)
    for uc, hw, vb, vt in bar_specs:
        vc = 0.5 * (vb + vt)
        hh = 0.5 * (vt - vb)
        d_bars = np.minimum(d_bars, sd_box(u, v, uc, vc, hw, hh, 0.004))
    mask = np.maximum(mask, 1.0 - smoothstep(0.0, aa, d_bars))

    # 2. Classic International Retarder / Auxiliary Brake Icon outboard of stage bars (u = 0.76, v = 0.52)
    rcx, rcy = 0.765, 0.520
    # Inner solid ring
    d_ret = np.abs(np.sqrt((u - rcx) ** 2 + (v - rcy) ** 2) - 0.072)
    # Outer left & right concentric brake-shoe arcs
    d_ret = np.minimum(d_ret, sd_arc(u, v, rcx, rcy, 0.112, math.radians(-52), math.radians(52), 24))
    d_ret = np.minimum(d_ret, sd_arc(u, v, rcx, rcy, 0.112, math.radians(128), math.radians(232), 24))
    # Subtle stylized turbine/exhaust retarder cross-vane inside circle
    d_ret = np.minimum(d_ret, sd_segment(u, v, rcx - 0.044, rcy, rcx + 0.044, rcy))
    d_ret = np.minimum(d_ret, sd_segment(u, v, rcx - 0.022, rcy - 0.036, rcx + 0.022, rcy + 0.036))
    d_ret = np.minimum(d_ret, sd_segment(u, v, rcx - 0.022, rcy + 0.036, rcx + 0.022, rcy - 0.036))

    mask = np.maximum(mask, 1.0 - smoothstep(0.0085, 0.0085 + aa, d_ret))

    img = composite_white(img, mask)
    write_png(os.path.join(OUT_DIR, "stalk_right_retarder_icons.png"), np.clip(img, 0, 255).astype(np.uint8))
    print("  Wrote stalk_right_retarder_icons.png")


def generate_retarder_endcap(rng: np.random.Generator) -> None:
    """256x256 matte-black circular end-cap button face with white exhaust-brake / aux icon."""
    size = 256
    img = make_plastic_base(size, rng)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / float(size) - 0.5
    v = (1.0 - yy / float(size)) - 0.5
    r = np.sqrt(u * u + v * v)

    aa = 0.005
    # Subtle circular perimeter ring
    d_ring = np.abs(r - 0.39)
    mask = 0.65 * (1.0 - smoothstep(0.009, 0.009 + aa, d_ring))

    # Crisp centered exhaust-brake / auxiliary brake symbol:
    # Inner circle + concentric side brake arcs + butterfly valve diagonal
    d_sym = np.abs(r - 0.145)
    d_sym = np.minimum(d_sym, sd_arc(u, v, 0.0, 0.0, 0.235, math.radians(-50), math.radians(50), 20))
    d_sym = np.minimum(d_sym, sd_arc(u, v, 0.0, 0.0, 0.235, math.radians(130), math.radians(230), 20))
    # Exhaust valve diagonal + center pivot dot
    d_sym = np.minimum(d_sym, sd_segment(u, v, -0.095, -0.075, 0.095, 0.075))
    d_sym = np.minimum(d_sym, r - 0.028)

    mask = np.maximum(mask, 1.0 - smoothstep(0.014, 0.014 + aa, d_sym))

    img = composite_white(img, mask)
    write_png(os.path.join(OUT_DIR, "stalk_retarder_endcap.png"), np.clip(img, 0, 255).astype(np.uint8))
    print("  Wrote stalk_retarder_endcap.png")


def main() -> None:
    rng = np.random.default_rng(20260413)
    generate_left_signal_icons(rng)
    generate_right_retarder_icons(rng)
    generate_retarder_endcap(rng)
    print("All 3 column stalk pictogram textures generated successfully.")


if __name__ == "__main__":
    main()
