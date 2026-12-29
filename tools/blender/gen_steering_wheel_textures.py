"""Generate 1024x1024 high-res PBR textures for M4_Steering_Wheel (King Long XMQ6127AGW).

Outputs in C:\\BRT Project\\assets\\textures\\cockpit\\:
  1. wheel_leather_perf_albedo.png   (1024x1024 RGB)
  2. wheel_leather_perf_bump.png     (1024x1024 Grayscale)
  3. wheel_leather_smooth_albedo.png (1024x1024 RGB)
  4. wheel_leather_smooth_bump.png   (1024x1024 Grayscale)
  5. wheel_boss_grain_albedo.png     (1024x1024 RGB)
  6. wheel_boss_grain_bump.png       (1024x1024 Grayscale)

UV Layout (Blender UV space, u in [0, 1] left-to-right, v in [0, 1] bottom-to-top):
  - wheel_leather_smooth_*:
      Band 1 (v in [0.625, 1.000]): Top smooth rim arch (46 deg -> 134 deg) with radial wrap
                                    seams at u=0/1 and continuous white inner-rim X-stitching.
      Band 2 (v in [0.250, 0.625]): Bottom smooth rim arch (225 deg -> 315 deg) with radial wrap
                                    seams at u=0/1 and white inner-rim X-stitching between the
                                    5 & 7 o'clock flared spoke roots and outer bottom segments.
      Band 3 (v in [0.000, 0.250]): Flared 5 & 7 o'clock lower-spoke leather boots terminating in
                                    a crisp skived leather edge bevel + dark seam groove at v=0.230.
  - wheel_leather_perf_*:
      Band 1 (v in [0.625, 1.000]): Left 9 o'clock perforated grip (134 deg -> 225 deg) with
                                    skived radial wrap seams at u=0/1 and white inner-rim
                                    X-stitching along upper/lower thumb & grip arches.
      Band 2 (v in [0.250, 0.625]): Right 3 o'clock perforated grip (315 deg -> 46 deg) with
                                    skived radial wrap seams at u=0/1 and white inner-rim
                                    X-stitching along lower/upper grip & thumb arches.
      Band 3 (v in [0.000, 0.250]): Flared 3 & 9 o'clock horizontal-spoke leather boots with
                                    fine perforations + skived edge seam at v=0.230.
  - wheel_boss_grain_*:
      v in [0.00, 0.50]: Airbag horn pad planar region (debossed horn icon at u=0.50, v=0.24).
      v in [0.50, 0.88]: Clean isotropic matte polyurethane pebble grain (#282C32).
      v in [0.88, 1.00]: Spoke plastic termination band with recessed seam lip at v=0.965.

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
    ox = rng.uniform(0.15, 0.85, (cells, cells)).astype(np.float32)
    oy = rng.uniform(0.15, 0.85, (cells, cells)).astype(np.float32)

    coords = np.linspace(0.0, cells, size, endpoint=False, dtype=np.float32)
    cx = np.floor(coords).astype(np.int32)
    cy = np.floor(coords).astype(np.int32)
    fx = coords - cx
    fy = coords - cy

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

    edge = np.clip((f2 - f1) * 1.85, 0.0, 1.0)
    dome = np.sqrt(edge) * 0.72 + edge * 0.28
    return np.clip(dome, 0.0, 1.0)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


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


def apply_radial_wrap_seams(
    albedo: np.ndarray,
    bump: np.ndarray,
    v_lo: float,
    v_hi: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Paint crisp recessed radial leather wrap seams + rolled leather bevel highlights
    at u = 0.0 and u = 1.0 inside UV band [v_lo, v_hi]."""
    h, w = bump.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v_uv = 1.0 - (yy + 0.5) / float(h)
    band_mask = ((v_uv >= v_lo) & (v_uv <= v_hi)).astype(np.float32)

    # Distance in pixels from the left (u=0) or right (u=1) wrap joint
    edge_px = np.minimum(xx, (w - 1.0) - xx)

    # Deep dark seam fold crease (0..4.2 px) + rolled skived leather lip (5.0..11.5 px)
    crease = (1.0 - smoothstep(1.4, 4.6, edge_px)) * band_mask
    roll_lip = np.exp(-0.5 * ((edge_px - 7.8) / 2.6) ** 2) * band_mask
    sub_shadow = np.exp(-0.5 * ((edge_px - 13.0) / 2.8) ** 2) * band_mask

    crease_col = np.array([5.0, 6.0, 8.0], dtype=np.float32)
    albedo = albedo * (1.0 - 0.88 * crease[..., None]) + crease_col[None, None, :] * (0.88 * crease[..., None])
    albedo = albedo + (8.5 * roll_lip[..., None]) - (2.2 * sub_shadow[..., None])

    bump = bump * (1.0 - 0.88 * crease) + 0.05 * crease + 0.14 * roll_lip - 0.03 * sub_shadow
    return albedo, bump


def apply_white_inner_x_stitching(
    albedo: np.ndarray,
    bump: np.ndarray,
    v_lo: float,
    v_hi: float,
    u_spans: list[tuple[float, float]],
) -> tuple[np.ndarray, np.ndarray]:
    """Paint crisp, high-contrast off-white/light-silver interlocking X cross-stitching
    (baseball/corset stitch) along the inner-rim seam centerline of UV band [v_lo, v_hi]
    across each active u interval in u_spans."""
    h, w = bump.shape
    # Inner seam sits at phi = 166 deg -> t_phi = 166/360 = 0.461111 within band [v_lo, v_hi]
    v_seam = v_lo + (v_hi - v_lo) * (166.0 / 360.0)
    y_seam = (1.0 - v_seam) * float(h)

    # Restrict work to +/- 28 px horizontal strip around y_seam for speed and cleanliness
    y0 = max(0, int(math.floor(y_seam - 28)))
    y1 = min(h, int(math.ceil(y_seam + 28)))

    yy, xx = np.mgrid[y0:y1, 0:w].astype(np.float32)
    u_uv = (xx + 0.5) / float(w)
    dy = yy - y_seam
    abs_dy = np.abs(dy)

    sub_alb = albedo[y0:y1].copy()
    sub_bmp = bump[y0:y1].copy()

    # Build smooth envelope for active stitched u intervals (seam groove + stitches)
    groove_env = np.zeros_like(dy)
    stitch_env = np.zeros_like(dy)
    for u_a, u_b in u_spans:
        # Groove extends slightly (~5 px) beyond first/last stitch into spoke/seam tuck
        g_in = smoothstep(u_a - 0.008, u_a - 0.001, u_uv) * (1.0 - smoothstep(u_b + 0.001, u_b + 0.008, u_uv))
        groove_env = np.maximum(groove_env, g_in)

        s_in = smoothstep(u_a - 0.0015, u_a + 0.0025, u_uv) * (1.0 - smoothstep(u_b - 0.0025, u_b + 0.0015, u_uv))
        stitch_env = np.maximum(stitch_env, s_in)

    # 1. Recessed dark inner leather butt-seam groove + subtle rolled cushions underneath X-stitches
    groove = (1.0 - smoothstep(1.1, 4.0, abs_dy)) * groove_env
    cushion = np.exp(-0.5 * ((abs_dy - 6.8) / 2.4) ** 2) * groove_env

    seam_col = np.array([6.0, 7.0, 9.0], dtype=np.float32)
    sub_alb = sub_alb * (1.0 - 0.86 * groove[..., None]) + seam_col[None, None, :] * (0.86 * groove[..., None])
    sub_alb = sub_alb + (4.2 * cushion[..., None])
    sub_bmp = sub_bmp * (1.0 - 0.85 * groove) + 0.06 * groove + 0.09 * cushion

    # 2. Periodic Interlocking X (Cross-Stitch / Baseball Stitch) Cells
    # 64 X-stitches across 1024 px -> exact 16.0 px (~5.2 mm physical pitch at R=193 mm)
    n_cells = 64
    period = float(w) / float(n_cells)  # 16.0 px
    cell_x = ((xx + period * 0.5) % period) - (period * 0.5)  # in [-8.0, +8.0]

    # Geometry of each interlocking X inside its 16 px cell:
    # Pinhole rows sit at dy = +/- 5.0 px (~1.6 mm each side of seam), spanning dx = +/- 5.6 px (~11.2 px wide X)
    dx_span = 5.6
    dy_span = 5.0
    thread_r = 1.22  # ~2.45 px wide thick waxed stitching cord

    # Needle puncture holes at all 4 corners of the X cell (shared slightly across tightly spaced X tips)
    hole_col = np.array([5.0, 6.0, 8.0], dtype=np.float32)
    for hx in (-dx_span, dx_span):
        for hy in (-dy_span, dy_span):
            dh = np.sqrt((cell_x - hx) ** 2 + (dy - hy) ** 2)
            h_mask = (1.0 - smoothstep(0.8, 2.2, dh)) * stitch_env
            sub_alb = sub_alb * (1.0 - 0.82 * h_mask[..., None]) + hole_col[None, None, :] * (0.82 * h_mask[..., None])
            sub_bmp = sub_bmp * (1.0 - 0.80 * h_mask) + 0.07 * h_mask

    # Leg 1 (Under-thread '/'): (-dx_span, +dy_span) -> (+dx_span, -dy_span)
    d_leg1 = sd_segment(cell_x, dy, -dx_span, dy_span, dx_span, -dy_span)
    # Leg 2 (Over-thread '\'): (-dx_span, -dy_span) -> (+dx_span, +dy_span)
    d_leg2 = sd_segment(cell_x, dy, -dx_span, -dy_span, dx_span, dy_span)

    # Subtle ambient-occlusion contact shadow around threads so white X pops cleanly on black leather
    d_any = np.minimum(d_leg1, d_leg2)
    ao_halo = (1.0 - smoothstep(thread_r, thread_r + 1.6, d_any)) * stitch_env
    sub_alb = sub_alb * (1.0 - 0.42 * ao_halo[..., None])

    # Off-white / light-silver automotive waxed thread palette
    th_shadow = np.array([156.0, 162.0, 172.0], dtype=np.float32)  # #9CA2AC
    th_body = np.array([218.0, 223.0, 230.0], dtype=np.float32)    # #DADFE6
    th_crown = np.array([245.0, 248.0, 252.0], dtype=np.float32)   # #F5F8FC

    # Draw Leg 1 (under-thread) first
    m_leg1 = (1.0 - smoothstep(thread_r - 0.45, thread_r + 0.45, d_leg1)) * stitch_env
    prof1 = np.sqrt(np.clip(1.0 - (d_leg1 / (thread_r + 0.35)) ** 2, 0.0, 1.0))
    # Longitudinal arch (dips slightly into needle holes at ends)
    arch1 = np.clip(1.0 - 0.35 * (np.hypot(cell_x, dy) / math.hypot(dx_span, dy_span)) ** 3, 0.55, 1.0)
    # Crossover contact shadow where Leg 2 crosses over Leg 1 at (0, 0)
    cross_ao = 1.0 - 0.32 * (1.0 - smoothstep(thread_r * 0.7, thread_r * 2.1, d_leg2))
    shade1 = prof1 * arch1 * cross_ao

    rgb1 = (
        th_shadow[None, None, :] * (1.0 - shade1[..., None])
        + (th_body[None, None, :] * 0.45 + th_crown[None, None, :] * 0.55) * shade1[..., None]
    )
    sub_alb = sub_alb * (1.0 - m_leg1[..., None]) + rgb1 * m_leg1[..., None]
    sub_bmp = sub_bmp * (1.0 - m_leg1) + (0.56 + 0.28 * shade1) * m_leg1

    # Draw Leg 2 (over-thread) on top with slightly higher crown bump & highlight at crossover
    m_leg2 = (1.0 - smoothstep(thread_r - 0.45, thread_r + 0.45, d_leg2)) * stitch_env
    prof2 = np.sqrt(np.clip(1.0 - (d_leg2 / (thread_r + 0.35)) ** 2, 0.0, 1.0))
    arch2 = np.clip(1.0 - 0.32 * (np.hypot(cell_x, dy) / math.hypot(dx_span, dy_span)) ** 3, 0.58, 1.0)
    over_boost = 1.0 + 0.08 * np.exp(-0.5 * (np.hypot(cell_x, dy) / 2.2) ** 2)
    shade2 = np.clip(prof2 * arch2 * over_boost, 0.0, 1.0)

    rgb2 = (
        th_shadow[None, None, :] * (1.0 - shade2[..., None])
        + (th_body[None, None, :] * 0.30 + th_crown[None, None, :] * 0.70) * shade2[..., None]
    )
    sub_alb = sub_alb * (1.0 - m_leg2[..., None]) + rgb2 * m_leg2[..., None]
    sub_bmp = sub_bmp * (1.0 - m_leg2) + (0.62 + 0.34 * shade2) * m_leg2

    # 3. Neat vertical lock/tuck bar stitch right at each active span endpoint
    for u_a, u_b in u_spans:
        for u_end in (u_a, u_b):
            x_end = u_end * float(w)
            d_lock = sd_segment(xx, dy, x_end, -dy_span * 0.88, x_end, dy_span * 0.88)
            m_lock = 1.0 - smoothstep(thread_r - 0.4, thread_r + 0.45, d_lock)
            p_lock = np.sqrt(np.clip(1.0 - (d_lock / (thread_r + 0.35)) ** 2, 0.0, 1.0))
            rgb_l = th_shadow[None, None, :] * (1.0 - p_lock[..., None]) + th_body[None, None, :] * p_lock[..., None]
            sub_alb = sub_alb * (1.0 - m_lock[..., None]) + rgb_l * m_lock[..., None]
            sub_bmp = sub_bmp * (1.0 - m_lock) + (0.60 + 0.28 * p_lock) * m_lock

    albedo[y0:y1] = sub_alb
    bump[y0:y1] = sub_bmp
    return albedo, bump


def apply_spoke_boot_seam_band(
    albedo: np.ndarray,
    bump: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Paint the skived leather termination cuff, rolled bevel highlight, dark seam crease,
    and lateral spoke-edge tucks inside Band 3 (v in [0.000, 0.250])."""
    h, w = bump.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u_uv = (xx + 0.5) / float(w)
    v_uv = 1.0 - (yy + 0.5) / float(h)

    band3 = ((v_uv >= 0.0) & (v_uv <= 0.250)).astype(np.float32)

    # Top termination seam at v = 0.230 (where spoke leather boot meets matte spoke plastic)
    dv_px = np.abs(v_uv - 0.230) * float(h)
    crease = (1.0 - smoothstep(1.2, 4.4, dv_px)) * band3
    # Rolled skived leather cuff highlight just below the seam (v ~ 0.218)
    roll = np.exp(-0.5 * (((v_uv - 0.219) * float(h)) / 2.6) ** 2) * band3

    crease_col = np.array([5.0, 6.0, 8.0], dtype=np.float32)
    albedo = albedo * (1.0 - 0.90 * crease[..., None]) + crease_col[None, None, :] * (0.90 * crease[..., None])
    albedo = albedo + (8.5 * roll[..., None])

    bump = bump * (1.0 - 0.88 * crease) + 0.05 * crease + 0.14 * roll
    return albedo, bump


def generate_leather_textures(rng: np.random.Generator) -> None:
    print("Generating isotropic 3-band leather grain, radial seams & white inner X-stitching...")
    # Multi-scale fine organic leather pebble grain tailored to 3.1 px/mm physical scale
    pebble_fine = tileable_pebble_cellular(SIZE, 220, rng)
    pebble_med = tileable_pebble_cellular(SIZE, 120, rng)
    micro_n = tileable_value_noise(SIZE, 320, rng)
    macro_n = tileable_value_noise(SIZE, 32, rng)

    grain = 0.56 * pebble_fine + 0.29 * pebble_med + 0.15 * micro_n
    grain_centered = grain - float(np.mean(grain))

    # --- 1. SMOOTH FINE-GRAIN BLACK LEATHER (Top Arch, Bottom Arch & Lower 5/7 Spoke Boots) ---
    # Deep rich automotive black leather #16181B (22, 24, 27) — contrasts cleanly against #282C32 spoke plastic
    smooth_base = np.array([22.0, 24.0, 27.0], dtype=np.float32)
    smooth_albedo = smooth_base[None, None, :] + (grain_centered * 10.5 + (macro_n - 0.5) * 3.5)[..., None]
    smooth_bump = np.clip(0.50 + grain_centered * 0.26 + (macro_n - 0.5) * 0.04, 0.38, 0.62)

    # Band 1: Top smooth arch (46 -> 134 deg, ~1:30 to ~10:30)
    smooth_albedo, smooth_bump = apply_radial_wrap_seams(smooth_albedo, smooth_bump, 0.625, 1.000)
    smooth_albedo, smooth_bump = apply_white_inner_x_stitching(
        smooth_albedo, smooth_bump, 0.625, 1.000, [(0.020, 0.980)]
    )

    # Band 2: Bottom smooth arch (225 -> 315 deg, ~7:30 to ~4:30)
    # White X-stitching along outer 7:30 segment, center bottom arch (between 7 & 5 o'clock spokes), and outer 4:30 segment
    smooth_albedo, smooth_bump = apply_radial_wrap_seams(smooth_albedo, smooth_bump, 0.250, 0.625)
    smooth_albedo, smooth_bump = apply_white_inner_x_stitching(
        smooth_albedo,
        smooth_bump,
        0.250,
        0.625,
        [(0.020, 0.112), (0.388, 0.612), (0.888, 0.980)],
    )

    # Band 3: Lower 5 & 7 o'clock flared spoke leather boots + curved seam termination
    smooth_albedo, smooth_bump = apply_spoke_boot_seam_band(smooth_albedo, smooth_bump)

    write_png(os.path.join(OUT_DIR, "wheel_leather_smooth_albedo.png"), np.clip(smooth_albedo, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "wheel_leather_smooth_bump.png"), np.clip(smooth_bump * 255.0, 0, 255).astype(np.uint8))
    print("  Wrote wheel_leather_smooth_albedo.png & wheel_leather_smooth_bump.png")

    # --- 2. PERFORATED BLACK LEATHER (Left 9 & Right 3 Grips + Flared 3/9 Spoke Boots) ---
    perf_base = np.array([25.0, 27.0, 31.0], dtype=np.float32)
    perf_albedo = perf_base[None, None, :] + (grain_centered * 13.5 + (macro_n - 0.5) * 4.0)[..., None]
    perf_bump = np.clip(0.58 + grain_centered * 0.22, 0.42, 0.72)

    # True-scale OEM fine diamond micro-perforation grid:
    # 128 cells across 1024 px -> period = 8.0 px (~2.6 mm, diagonal spacing ~1.84 mm, hole diam ~0.95 mm)
    n_cells = 128
    period = SIZE / float(n_cells)  # 8.0 px
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    u_uv = (xx + 0.5) / float(SIZE)
    v_uv = 1.0 - (yy + 0.5) / float(SIZE)

    ax = ((xx + period * 0.5) % period) - period * 0.5
    ay = ((yy + period * 0.5) % period) - period * 0.5
    d_a = np.sqrt(ax * ax + ay * ay)

    bx = (xx % period) - period * 0.5
    by = (yy % period) - period * 0.5
    d_b = np.sqrt(bx * bx + by * by)
    d_hole = np.minimum(d_a, d_b)

    # Keep perforations clear of:
    #   a) radial wrap seam borders (14 px skived smooth leather margin at u=0 and u=1 in Bands 1 & 2)
    #   b) inner-rim X-stitch margins (v_seam_1 = 0.7979 in Band 1, v_seam_2 = 0.4229 in Band 2)
    #   c) horizontal-spoke seam cuff at v >= 0.198 in Band 3
    edge_px = np.minimum(xx, (SIZE - 1.0) - xx)
    radial_clear = smoothstep(11.0, 16.0, edge_px)

    v_seam_b1 = 0.625 + 0.375 * (166.0 / 360.0)
    v_seam_b2 = 0.250 + 0.375 * (166.0 / 360.0)
    d_vseam_px = np.minimum(np.abs(v_uv - v_seam_b1), np.abs(v_uv - v_seam_b2)) * float(SIZE)
    stitch_clear = smoothstep(16.0, 23.0, d_vseam_px)

    in_rim_bands = (v_uv >= 0.250).astype(np.float32)
    in_boot_band = (v_uv < 0.250).astype(np.float32)
    boot_cuff_clear = (1.0 - smoothstep(0.188, 0.204, v_uv)) * smoothstep(0.006, 0.018, v_uv)

    perf_allow = in_rim_bands * (radial_clear * stitch_clear) + in_boot_band * boot_cuff_clear

    # Crisp circular micro-perforation dimple (radius ~ 1.55 px with soft beveled lip)
    core_mask = (1.0 - smoothstep(1.05, 1.85, d_hole)) * perf_allow
    bevel_mask = (1.0 - smoothstep(0.95, 2.55, d_hole)) * perf_allow
    lip_ring = np.exp(-0.5 * ((d_hole - 2.40) / 0.55) ** 2) * perf_allow

    hole_core_col = np.array([5.0, 6.0, 8.0], dtype=np.float32)
    perf_albedo = perf_albedo * (1.0 - 0.93 * core_mask[..., None]) + hole_core_col[None, None, :] * (0.93 * core_mask[..., None])
    perf_albedo = perf_albedo * (1.0 - 0.26 * (bevel_mask - core_mask)[..., None]) + (3.4 * lip_ring[..., None])
    perf_bump = perf_bump * (1.0 - bevel_mask) + (0.07 * core_mask + 0.26 * (bevel_mask - core_mask)) + 0.04 * lip_ring

    # Band 1: Left 9 o'clock grip (134 -> 225 deg)
    # Flared 9 o'clock spoke root sits in u in [0.365, 0.668]; white X-stitching on upper & lower side arches
    perf_albedo, perf_bump = apply_radial_wrap_seams(perf_albedo, perf_bump, 0.625, 1.000)
    perf_albedo, perf_bump = apply_white_inner_x_stitching(
        perf_albedo, perf_bump, 0.625, 1.000, [(0.020, 0.360), (0.672, 0.980)]
    )

    # Band 2: Right 3 o'clock grip (315 -> 46 deg)
    # Flared 3 o'clock spoke root sits in u in [0.332, 0.635] (exact mirror of Band 1)
    perf_albedo, perf_bump = apply_radial_wrap_seams(perf_albedo, perf_bump, 0.250, 0.625)
    perf_albedo, perf_bump = apply_white_inner_x_stitching(
        perf_albedo, perf_bump, 0.250, 0.625, [(0.020, 0.328), (0.640, 0.980)]
    )

    # Band 3: Flared 3 & 9 o'clock horizontal-spoke leather boots + clean spoke-edge seam
    perf_albedo, perf_bump = apply_spoke_boot_seam_band(perf_albedo, perf_bump)

    write_png(os.path.join(OUT_DIR, "wheel_leather_perf_albedo.png"), np.clip(perf_albedo, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "wheel_leather_perf_bump.png"), np.clip(perf_bump * 255.0, 0, 255).astype(np.uint8))
    print("  Wrote wheel_leather_perf_albedo.png & wheel_leather_perf_bump.png")


def render_horn_icon_mask(h: int, w: int, cx: float, cy: float, width_px: float = 78.0) -> np.ndarray:
    """Render a crisp antialiased automotive bugle/horn outline SDF mask centered at (cx, cy)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x = (xx - cx) / width_px
    y = -(yy - cy) / width_px  # +y up

    d = np.full((h, w), 10.0, dtype=np.float32)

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

    d = np.minimum(d, sd_segment(x, y, -0.46, -0.08, -0.46, 0.08))
    t_vals = np.linspace(-math.pi * 0.5, math.pi * 0.5, 16)
    bell_pts = [(0.44 + 0.045 * math.cos(t), 0.265 * math.sin(t)) for t in t_vals]
    bell_pts_back = [(0.44 - 0.032 * math.cos(t), 0.265 * math.sin(t)) for t in t_vals]
    for pts in (bell_pts, bell_pts_back):
        for i in range(len(pts) - 1):
            d = np.minimum(d, sd_segment(x, y, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]))

    loop_pts = []
    for k in range(25):
        ang = math.radians(-18.0 - k * (144.0 / 24.0))
        lx = -0.06 + 0.165 * math.cos(ang)
        ly = -0.045 + 0.155 * math.sin(ang)
        loop_pts.append((lx, ly))
    for i in range(len(loop_pts) - 1):
        d = np.minimum(d, sd_segment(x, y, loop_pts[i][0], loop_pts[i][1], loop_pts[i + 1][0], loop_pts[i + 1][1]))

    d_px = d * width_px
    stroke_r = 1.9
    mask = 1.0 - smoothstep(stroke_r - 0.6, stroke_r + 1.4, d_px)
    return mask


def generate_boss_textures(rng: np.random.Generator) -> None:
    print("Generating molded airbag & spoke polyurethane grain + debossed horn icon + seam lip...")
    peb1 = tileable_pebble_cellular(SIZE, 200, rng)
    peb2 = tileable_pebble_cellular(SIZE, 115, rng)
    fine = tileable_value_noise(SIZE, 256, rng)
    macro = tileable_value_noise(SIZE, 24, rng)

    grain = 0.58 * peb1 + 0.27 * peb2 + 0.15 * fine
    grain_c = grain - float(np.mean(grain))

    # Matte-charcoal molded polyurethane #282C32 (40, 44, 50) — clearly lighter matte plastic vs #16181B rim leather
    boss_base = np.array([40.0, 44.0, 50.0], dtype=np.float32)
    boss_albedo = boss_base[None, None, :] + (grain_c * 13.5 + (macro - 0.5) * 4.0)[..., None]
    boss_bump = np.clip(0.54 + grain_c * 0.42 + (macro - 0.5) * 0.04, 0.28, 0.78)

    # Debossed horn icon at exact UV (u = 0.50, v = 0.24)
    horn_cx = 0.50 * SIZE
    horn_cy = (1.0 - 0.24) * SIZE
    horn_mask = render_horn_icon_mask(SIZE, SIZE, horn_cx, horn_cy, width_px=78.0)

    horn_col = np.array([23.0, 25.0, 29.0], dtype=np.float32)
    boss_albedo = boss_albedo * (1.0 - 0.85 * horn_mask[..., None]) + horn_col[None, None, :] * (0.85 * horn_mask[..., None])
    boss_bump = boss_bump * (1.0 - 0.80 * horn_mask) + 0.12 * horn_mask

    # Complementary spoke plastic seam groove at v = 0.965 (used by plastic edge of 5/7 and 3/9 spoke transitions)
    yy, _ = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    v_uv = 1.0 - (yy + 0.5) / float(SIZE)
    dv_px = np.abs(v_uv - 0.965) * float(SIZE)
    seam_band = (v_uv >= 0.89).astype(np.float32)
    p_crease = (1.0 - smoothstep(1.2, 4.2, dv_px)) * seam_band
    p_bevel = np.exp(-0.5 * (((v_uv - 0.954) * float(SIZE)) / 2.4) ** 2) * seam_band

    crease_col = np.array([7.0, 8.0, 10.0], dtype=np.float32)
    boss_albedo = boss_albedo * (1.0 - 0.85 * p_crease[..., None]) + crease_col[None, None, :] * (0.85 * p_crease[..., None])
    boss_albedo = boss_albedo + (5.5 * p_bevel[..., None])
    boss_bump = boss_bump * (1.0 - 0.85 * p_crease) + 0.06 * p_crease + 0.10 * p_bevel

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
