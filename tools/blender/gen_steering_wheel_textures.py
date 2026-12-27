"""Generate 1024x1024 high-res PBR textures for M4_Steering_Wheel (King Long XMQ6127AGW).

Outputs in C:\\BRT Project\\assets\\textures\\cockpit\\:
  1. wheel_leather_perf_albedo.png   (1024x1024 RGB)
  2. wheel_leather_perf_bump.png     (1024x1024 Grayscale)
  3. wheel_leather_smooth_albedo.png (1024x1024 RGB)
  4. wheel_leather_smooth_bump.png   (1024x1024 Grayscale)
  5. wheel_boss_grain_albedo.png     (1024x1024 RGB)
  6. wheel_boss_grain_bump.png       (1024x1024 Grayscale)

Uses only numpy + Python stdlib (zlib/struct) so it runs cleanly under Blender's Python.
"""

from __future__ import annotations

import math
import os
import struct
import zlib
import numpy as np

OUT_DIR = r"C:\BRT Project\assets\textures\cockpit"
SIZE = 1024


def write_png(path: str, arr: np.ndarray) -> None:
    """Write a uint8 HxW (grayscale) or HxWx3 (RGB) numpy array to PNG."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if arr.ndim == 2:
        h, w = arr.shape
        color_type = 0  # grayscale
        raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    elif arr.ndim == 3 and arr.shape[2] == 3:
        h, w, _ = arr.shape
        color_type = 2  # RGB
        raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    else:
        raise ValueError(f"Unsupported array shape: {arr.shape}")

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    idat = zlib.compress(raw, level=6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def tileable_value_noise(size: int, grid: int, rng: np.random.Generator) -> np.ndarray:
    """Smoothly interpolated 2D periodic value noise in [0, 1] of shape (size, size)."""
    g = rng.random((grid, grid), dtype=np.float32)
    coords = np.linspace(0.0, grid, size, endpoint=False, dtype=np.float32)
    idx0 = np.floor(coords).astype(np.int32) % grid
    idx1 = (idx0 + 1) % grid
    t = coords - np.floor(coords)
    # Quintic smoothstep
    s = t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

    sx = s[None, :]
    sy = s[:, None]

    v00 = g[np.ix_(idx0, idx0)]
    v10 = g[np.ix_(idx0, idx1)]
    v01 = g[np.ix_(idx1, idx0)]
    v11 = g[np.ix_(idx1, idx1)]

    top = v00 * (1.0 - sx) + v10 * sx
    bot = v01 * (1.0 - sx) + v11 * sx
    return top * (1.0 - sy) + bot * sy


def tileable_pebble_cellular(size: int, cells: int, rng: np.random.Generator) -> np.ndarray:
    """Fast periodic Worley/pebble dome heightfield in [0, 1] (creases dark, pebbles domed)."""
    # Feature point offsets inside each cell
    ox = rng.uniform(0.15, 0.85, (cells, cells)).astype(np.float32)
    oy = rng.uniform(0.15, 0.85, (cells, cells)).astype(np.float32)

    coords = np.linspace(0.0, cells, size, endpoint=False, dtype=np.float32)
    cx = np.floor(coords).astype(np.int32)
    cy = np.floor(coords).astype(np.int32)
    fx = coords - cx
    fy = coords - cy

    # Compute F1 and F2 distances across 3x3 periodic neighborhood
    f1 = np.full((size, size), 1e9, dtype=np.float32)
    f2 = np.full((size, size), 1e9, dtype=np.float32)

    for dy in (-1, 0, 1):
        ny = (cy + dy) % cells
        for dx in (-1, 0, 1):
            nx = (cx + dx) % cells
            px = dx + ox[np.ix_(ny, nx)] - fx[None, :]
            py = dy + oy[np.ix_(ny, nx)] - fy[:, None]
            d = np.sqrt(px * px + py * py)
            mask1 = d < f1
            f2 = np.where(mask1, f1, np.minimum(f2, d))
            f1 = np.where(mask1, d, f1)

    # Edge distance (f2 - f1) is 0 at pebble crease, larger inside pebble dome
    edge = np.clip((f2 - f1) * 1.85, 0.0, 1.0)
    # Soft pillow profile
    dome = np.sqrt(edge) * 0.72 + edge * 0.28
    return np.clip(dome, 0.0, 1.0)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def apply_inner_seam_and_stitching(
    albedo: np.ndarray,
    bump: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Overlay continuous inner-rim recessed leather fold + double-needle contrast stitching
    along v in [0.47, 0.53] (image center y = 512). Seamless horizontally!"""
    h, w = bump.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy = h * 0.5  # v = 0.50 exact center

    dy = yy - cy
    abs_dy = np.abs(dy)

    # 1. Central recessed leather fold groove (|dy| < 4.5 px) + rolled edges (|dy| ~ 7..11 px)
    groove = 1.0 - smoothstep(1.2, 5.2, abs_dy)
    roll = np.exp(-0.5 * ((abs_dy - 8.2) / 2.8) ** 2)

    bump = bump * (1.0 - 0.78 * groove) + 0.10 * groove + 0.09 * roll
    # Darken inside the fold crease
    fold_color = np.array([9.0, 10.0, 12.0], dtype=np.float32)
    albedo = albedo * (1.0 - 0.78 * groove[..., None]) + fold_color[None, None, :] * (0.78 * groove[..., None])
    # Subtle highlight on rolled fold lip
    albedo = albedo + (3.2 * roll[..., None])

    # 2. Double-needle contrast stitching on both sides (dy = -16 px and dy = +16 px -> v = 0.484 & 0.516)
    # Period = 1024 / 68 = 15.0588 px (exact seamless wrap across 1024 px: ~10 px stitch + ~5 px gap)
    n_stitches = 68
    period = w / float(n_stitches)
    stitch_half_len = 4.6  # ~9.2 px visible thread length
    stitch_half_w = 1.15
    angle = math.radians(10.0)
    ca, sa = math.cos(angle), math.sin(angle)

    stitch_col_base = np.array([66.0, 70.0, 77.0], dtype=np.float32)   # #42464D
    stitch_col_hi = np.array([82.0, 87.0, 95.0], dtype=np.float32)
    hole_col = np.array([7.0, 8.0, 10.0], dtype=np.float32)

    for sign in (-1.0, 1.0):
        row_y = cy + sign * 16.0
        # Local coordinates within each stitch cell
        cell_x = (xx % period) - (period * 0.5)
        cell_y = yy - row_y

        # Slight opposite slant on top vs bottom stitch row
        s_ang = sa * sign
        rx = cell_x * ca + cell_y * s_ang
        ry = -cell_x * s_ang + cell_y * ca

        # Needle entry pinholes at the two ends of each stitch
        for end_x in (-stitch_half_len - 0.5, stitch_half_len + 0.5):
            dh = np.sqrt((rx - end_x) ** 2 + ry ** 2)
            h_mask = 1.0 - smoothstep(0.6, 2.0, dh)
            bump = bump * (1.0 - 0.75 * h_mask) + 0.08 * h_mask
            albedo = albedo * (1.0 - 0.75 * h_mask[..., None]) + hole_col[None, None, :] * (0.75 * h_mask[..., None])

        # Capsule SDF for raised angled thread segment
        qx = np.maximum(np.abs(rx) - (stitch_half_len - stitch_half_w), 0.0)
        dist = np.sqrt(qx * qx + ry * ry) - stitch_half_w
        thread_mask = 1.0 - smoothstep(-0.4, 0.75, dist)

        # Cylindrical thread crown shading across ry & subtle arch along rx
        crown = np.clip(1.0 - (ry / (stitch_half_w + 0.35)) ** 2, 0.0, 1.0)
        arch = np.clip(1.0 - (rx / (stitch_half_len + 0.6)) ** 2, 0.0, 1.0)
        prof = np.sqrt(crown * (0.35 + 0.65 * arch))

        thread_rgb = stitch_col_base[None, None, :] * (1.0 - 0.55 * prof[..., None]) + stitch_col_hi[None, None, :] * (0.55 * prof[..., None])
        albedo = albedo * (1.0 - thread_mask[..., None]) + thread_rgb * thread_mask[..., None]
        bump = bump * (1.0 - thread_mask) + (0.58 + 0.34 * prof) * thread_mask

    return albedo, bump


def generate_leather_textures(rng: np.random.Generator) -> None:
    print("Generating leather pebble grain...")
    # Multi-scale fine organic leather pebble grain (seamless 1024x1024)
    pebble_fine = tileable_pebble_cellular(SIZE, 160, rng)
    pebble_med = tileable_pebble_cellular(SIZE, 88, rng)
    micro_n = tileable_value_noise(SIZE, 256, rng)
    macro_n = tileable_value_noise(SIZE, 32, rng)

    grain = 0.55 * pebble_fine + 0.30 * pebble_med + 0.15 * micro_n
    grain_centered = grain - float(np.mean(grain))

    # --- 1. SMOOTH FINE-GRAIN BLACK LEATHER (12 & 6 o'clock) ---
    # Base #181A1D (24, 26, 29), bump variation 0.42..0.58
    smooth_base = np.array([24.0, 26.0, 29.0], dtype=np.float32)
    smooth_albedo = smooth_base[None, None, :] + (grain_centered * 11.0 + (macro_n - 0.5) * 4.0)[..., None]
    smooth_bump = np.clip(0.50 + grain_centered * 0.28 + (macro_n - 0.5) * 0.04, 0.40, 0.62)

    smooth_albedo, smooth_bump = apply_inner_seam_and_stitching(smooth_albedo, smooth_bump)
    write_png(os.path.join(OUT_DIR, "wheel_leather_smooth_albedo.png"), np.clip(smooth_albedo, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "wheel_leather_smooth_bump.png"), np.clip(smooth_bump * 255.0, 0, 255).astype(np.uint8))
    print("  Wrote wheel_leather_smooth_albedo.png & wheel_leather_smooth_bump.png")

    # --- 2. PERFORATED BLACK LEATHER (9 & 3 o'clock grips) ---
    # Base #1C1E21 (28, 30, 33) with +/-6 luminance pebble grain
    perf_base = np.array([28.0, 30.0, 33.0], dtype=np.float32)
    perf_albedo = perf_base[None, None, :] + (grain_centered * 15.0 + (macro_n - 0.5) * 4.5)[..., None]
    perf_bump = np.clip(0.60 + grain_centered * 0.24, 0.44, 0.74)

    # Staggered diamond grid of micro-perforation dimples
    # Period = 1024 / 73 = 14.027 px (seamless in U and V), hole diameter = 5.5 px (r = 2.75 px)
    n_cells = 73
    period = SIZE / float(n_cells)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)

    # Sublattice A: (i*P, j*P), Sublattice B: ((i+0.5)*P, (j+0.5)*P)
    ax = ((xx + period * 0.5) % period) - period * 0.5
    ay = ((yy + period * 0.5) % period) - period * 0.5
    d_a = np.sqrt(ax * ax + ay * ay)

    bx = (xx % period) - period * 0.5
    by = (yy % period) - period * 0.5
    d_b = np.sqrt(bx * bx + by * by)

    d_hole = np.minimum(d_a, d_b)

    # Keep perforations clear of the inner stitched seam band (v in [0.455, 0.545] -> |y - 512| < 46 px)
    seam_clear = smoothstep(32.0, 44.0, np.abs(yy - SIZE * 0.5))

    # Crisp circular dimple: radius = 2.75 px, soft 2 px beveled rim (r in [1.9, 3.9])
    core_mask = (1.0 - smoothstep(1.85, 3.05, d_hole)) * seam_clear
    bevel_mask = (1.0 - smoothstep(1.65, 4.15, d_hole)) * seam_clear
    lip_ring = np.exp(-0.5 * ((d_hole - 3.9) / 0.85) ** 2) * seam_clear

    hole_core_col = np.array([7.0, 8.0, 9.0], dtype=np.float32)  # #070809
    perf_albedo = perf_albedo * (1.0 - 0.92 * core_mask[..., None]) + hole_core_col[None, None, :] * (0.92 * core_mask[..., None])
    # Slight darkening on beveled wall + subtle sheen on rim lip
    perf_albedo = perf_albedo * (1.0 - 0.25 * (bevel_mask - core_mask)[..., None]) + (3.2 * lip_ring[..., None])

    # Bump: dark 0.08 depression with smooth 2 px beveled rim
    perf_bump = perf_bump * (1.0 - bevel_mask) + (0.08 * core_mask + 0.28 * (bevel_mask - core_mask)) + 0.04 * lip_ring

    perf_albedo, perf_bump = apply_inner_seam_and_stitching(perf_albedo, perf_bump)
    write_png(os.path.join(OUT_DIR, "wheel_leather_perf_albedo.png"), np.clip(perf_albedo, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "wheel_leather_perf_bump.png"), np.clip(perf_bump * 255.0, 0, 255).astype(np.uint8))
    print("  Wrote wheel_leather_perf_albedo.png & wheel_leather_perf_bump.png")


def sd_segment(px: np.ndarray, py: np.ndarray, ax: float, ay: float, bx: float, by: float) -> np.ndarray:
    """Unsigned distance from 2D points (px, py) to segment (a, b)."""
    pax = px - ax
    pay = py - ay
    bax = bx - ax
    bay = by - ay
    h = np.clip((pax * bax + pay * bay) / (bax * bax + bay * bay + 1e-12), 0.0, 1.0)
    dx = pax - bax * h
    dy = pay - bay * h
    return np.sqrt(dx * dx + dy * dy)


def render_horn_icon_mask(h: int, w: int, cx: float, cy: float, width_px: float = 78.0) -> np.ndarray:
    """Render a crisp antialiased automotive bugle/horn outline SDF mask centered at (cx, cy)."""
    # Local normalized coords where horn spans x in [-0.5, +0.5] * width_px
    # Note: image +Y is down, so negate dy so +y is UP in icon space
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x = (xx - cx) / width_px
    y = -(yy - cy) / width_px  # +y up

    # Bounding optimization: only evaluate near icon
    d = np.full((h, w), 10.0, dtype=np.float32)

    # Classic ISO automotive horn icon (bugle facing right, centered horizontally)
    # 1. Outer body contour polyline (mouthpiece left -> slender tube -> flared bell right)
    top_curve = [
        (-0.46,  0.08),
        (-0.40,  0.08),
        (-0.37,  0.045),
        (-0.04,  0.052),
        ( 0.14,  0.085),
        ( 0.28,  0.155),
        ( 0.40,  0.255),
        ( 0.44,  0.265),
    ]
    bot_curve = [
        (-0.46, -0.08),
        (-0.40, -0.08),
        (-0.37, -0.045),
        (-0.04, -0.052),
        ( 0.14, -0.085),
        ( 0.28, -0.155),
        ( 0.40, -0.255),
        ( 0.44, -0.265),
    ]

    for poly in (top_curve, bot_curve):
        for i in range(len(poly) - 1):
            d = np.minimum(d, sd_segment(x, y, poly[i][0], poly[i][1], poly[i + 1][0], poly[i + 1][1]))

    # Left mouthpiece cap & right bell mouth ellipse/vertical lip
    d = np.minimum(d, sd_segment(x, y, -0.46, -0.08, -0.46, 0.08))
    # Curved bell opening on right (oval arc)
    t_vals = np.linspace(-math.pi * 0.5, math.pi * 0.5, 16)
    bell_pts = [(0.44 + 0.045 * math.cos(t), 0.265 * math.sin(t)) for t in t_vals]
    bell_pts_back = [(0.44 - 0.032 * math.cos(t), 0.265 * math.sin(t)) for t in t_vals]
    for pts in (bell_pts, bell_pts_back):
        for i in range(len(pts) - 1):
            d = np.minimum(d, sd_segment(x, y, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]))

    # Classic lower curved bugle coil loop underneath tube (centered around x = -0.05, y = -0.14)
    loop_pts = []
    for k in range(25):
        ang = math.radians(-18.0 - k * (144.0 / 24.0))  # bottom arc from right to left
        lx = -0.06 + 0.165 * math.cos(ang)
        ly = -0.045 + 0.155 * math.sin(ang)
        loop_pts.append((lx, ly))
    for i in range(len(loop_pts) - 1):
        d = np.minimum(d, sd_segment(x, y, loop_pts[i][0], loop_pts[i][1], loop_pts[i + 1][0], loop_pts[i + 1][1]))

    # Convert normalized distance to pixels
    d_px = d * width_px
    # Crisp 3.4 px debossed outline stroke with soft 1.5 px bevel falloff
    stroke_r = 1.9
    mask = 1.0 - smoothstep(stroke_r - 0.6, stroke_r + 1.4, d_px)
    return mask


def generate_boss_textures(rng: np.random.Generator) -> None:
    print("Generating molded airbag polyurethane grain + debossed horn icon...")
    # Automotive molded polyurethane stipple pebble texture
    peb1 = tileable_pebble_cellular(SIZE, 200, rng)
    peb2 = tileable_pebble_cellular(SIZE, 115, rng)
    fine = tileable_value_noise(SIZE, 256, rng)
    macro = tileable_value_noise(SIZE, 24, rng)

    grain = 0.58 * peb1 + 0.27 * peb2 + 0.15 * fine
    grain_c = grain - float(np.mean(grain))

    # Base matte-charcoal polyurethane #25282D (37, 40, 45) — clearly lighter than leather!
    boss_base = np.array([37.0, 40.0, 45.0], dtype=np.float32)
    boss_albedo = boss_base[None, None, :] + (grain_c * 14.0 + (macro - 0.5) * 4.0)[..., None]
    boss_bump = np.clip(0.54 + grain_c * 0.42 + (macro - 0.5) * 0.04, 0.28, 0.78)

    # Debossed horn icon at exact UV (u = 0.50, v = 0.24)
    # In Blender UVs: u = 0.50 -> x = 512; v = 0.24 -> y = (1 - 0.24) * 1024 = 778.24
    horn_cx = 0.50 * SIZE
    horn_cy = (1.0 - 0.24) * SIZE
    horn_mask = render_horn_icon_mask(SIZE, SIZE, horn_cx, horn_cy, width_px=78.0)

    # Subtle recessed dark groove (#17191D in albedo, recessed groove in bump)
    horn_col = np.array([23.0, 25.0, 29.0], dtype=np.float32)
    boss_albedo = boss_albedo * (1.0 - 0.85 * horn_mask[..., None]) + horn_col[None, None, :] * (0.85 * horn_mask[..., None])
    boss_bump = boss_bump * (1.0 - 0.80 * horn_mask) + 0.12 * horn_mask

    write_png(os.path.join(OUT_DIR, "wheel_boss_grain_albedo.png"), np.clip(boss_albedo, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "wheel_boss_grain_bump.png"), np.clip(boss_bump * 255.0, 0, 255).astype(np.uint8))
    print("  Wrote wheel_boss_grain_albedo.png & wheel_boss_grain_bump.png")


def main() -> None:
    rng = np.random.default_rng(20260412)
    generate_leather_textures(rng)
    generate_boss_textures(rng)
    print("All 6 steering wheel PBR textures generated successfully.")


if __name__ == "__main__":
    main()
