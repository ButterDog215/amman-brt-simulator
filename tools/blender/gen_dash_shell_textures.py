"""Generate 1024x1024 seamless bare-console PBR textures for M4_Dashboard_Body.

Outputs in C:\\BRT Project\\assets\\textures\\cockpit\\:
  1. dash_brushed_silver_albedo.png (1024x1024 RGB)       — Fine horizontal brushed satin aluminum (#AEB4BC)
  2. dash_brushed_silver_bump.png   (1024x1024 Grayscale) — Matching horizontal brushed micro-grooves
  3. dash_softtouch_grain_bump.png  (1024x1024 Grayscale) — Fine matte automotive dashboard pebble grain

Uses only numpy + stdlib zlib/struct (runs under Blender's bundled Python).
"""

from __future__ import annotations

import os
import struct
import zlib
import numpy as np

OUT_DIR = r"C:\BRT Project\assets\textures\cockpit"
SIZE = 1024


def write_png(path: str, arr: np.ndarray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if arr.ndim == 2:
        h, w = arr.shape
        color_type = 0
        raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    elif arr.ndim == 3 and arr.shape[2] == 3:
        h, w, _ = arr.shape
        color_type = 2
        raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    else:
        raise ValueError(f"Unsupported shape: {arr.shape}")

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    idat = zlib.compress(raw, level=6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def periodic_aniso_blur(field: np.ndarray, sigma_x: float, sigma_y: float) -> np.ndarray:
    """Exact seamless periodic 2D Gaussian blur via FFT (ultra-fast & silky horizontal brush grain!)."""
    h, w = field.shape
    fx = np.fft.fftfreq(w) * w
    fy = np.fft.fftfreq(h) * h
    # Gaussian in frequency domain: exp(-2 * pi^2 * (sigma_x^2 * (fx/w)^2 + sigma_y^2 * (fy/h)^2))
    kx = np.exp(-2.0 * (np.pi * sigma_x * (fx / w)) ** 2)
    ky = np.exp(-2.0 * (np.pi * sigma_y * (fy / h)) ** 2)
    spec = np.fft.fft2(field) * (ky[:, None] * kx[None, :])
    return np.fft.ifft2(spec).real.astype(np.float32)


def generate_brushed_silver(rng: np.random.Generator) -> None:
    print("Generating seamless 1024x1024 horizontal brushed satin aluminum...")
    n_fine = rng.standard_normal((SIZE, SIZE)).astype(np.float32)
    n_med = rng.standard_normal((SIZE, SIZE)).astype(np.float32)
    n_broad = rng.standard_normal((SIZE, SIZE)).astype(np.float32)

    # Multi-scale horizontal brush streaks (very tight vertical sigma, long horizontal sigma!)
    s_fine = periodic_aniso_blur(n_fine, sigma_x=38.0, sigma_y=0.65)
    s_med = periodic_aniso_blur(n_med, sigma_x=95.0, sigma_y=1.40)
    s_broad = periodic_aniso_blur(n_broad, sigma_x=180.0, sigma_y=14.0)

    # Normalize each band to unit std
    s_fine /= float(np.std(s_fine) + 1e-8)
    s_med /= float(np.std(s_med) + 1e-8)
    s_broad /= float(np.std(s_broad) + 1e-8)

    # Subtle crisp brush mix (+/-10 luminance around #AEB4BC)
    brush = 0.50 * s_fine + 0.35 * s_med + 0.15 * s_broad

    base_rgb = np.array([206.0, 213.0, 222.0], dtype=np.float32)  # #CED5DE crisp cool brushed satin silver
    albedo = base_rgb[None, None, :] + (brush * 5.2)[..., None]
    bump = np.clip(0.50 + (0.65 * s_fine + 0.35 * s_med) * 0.085, 0.22, 0.78)

    write_png(os.path.join(OUT_DIR, "dash_brushed_silver_albedo.png"), np.clip(albedo, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "dash_brushed_silver_bump.png"), np.clip(bump * 255.0, 0, 255).astype(np.uint8))
    print("  Wrote dash_brushed_silver_albedo.png & dash_brushed_silver_bump.png")

    # Glossy dark-brushed titanium-slate laminate for recessed inner fascia panels (#5A626C base, #3F464F..#7A8390)
    print("Generating seamless 1024x1024 glossy dark-brushed titanium-slate laminate...")
    g_fine = periodic_aniso_blur(rng.standard_normal((SIZE, SIZE)).astype(np.float32), sigma_x=44.0, sigma_y=0.55)
    g_med = periodic_aniso_blur(rng.standard_normal((SIZE, SIZE)).astype(np.float32), sigma_x=110.0, sigma_y=1.60)
    g_sheen = periodic_aniso_blur(rng.standard_normal((SIZE, SIZE)).astype(np.float32), sigma_x=220.0, sigma_y=28.0)
    g_fine /= float(np.std(g_fine) + 1e-8)
    g_med /= float(np.std(g_med) + 1e-8)
    g_sheen /= float(np.std(g_sheen) + 1e-8)

    g_brush = 0.48 * g_fine + 0.34 * g_med + 0.18 * g_sheen
    dark_base = np.array([90.0, 98.0, 108.0], dtype=np.float32)  # #5A626C rich titanium-slate
    dark_albedo = dark_base[None, None, :] + (g_brush * 15.0)[..., None]
    dark_bump = np.clip(0.50 + (0.65 * g_fine + 0.35 * g_med) * 0.08, 0.24, 0.76)

    write_png(os.path.join(OUT_DIR, "dash_gloss_brushed_albedo.png"), np.clip(dark_albedo, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "dash_gloss_brushed_bump.png"), np.clip(dark_bump * 255.0, 0, 255).astype(np.uint8))
    print("  Wrote dash_gloss_brushed_albedo.png & dash_gloss_brushed_bump.png")


def tileable_pebble_cellular(size: int, cells: int, rng: np.random.Generator) -> np.ndarray:
    """Fast periodic Worley/pebble leatherette heightfield in [0, 1]."""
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
            m1 = d < f1
            f2 = np.where(m1, f1, np.minimum(f2, d))
            f1 = np.where(m1, d, f1)

    edge = np.clip((f2 - f1) * 1.9, 0.0, 1.0)
    return np.clip(np.sqrt(edge) * 0.72 + edge * 0.28, 0.0, 1.0)


def generate_softtouch_bump(rng: np.random.Generator) -> None:
    print("Generating seamless 1024x1024 automotive soft-touch micro-pebble grain...")
    peb1 = tileable_pebble_cellular(SIZE, 210, rng)
    peb2 = tileable_pebble_cellular(SIZE, 118, rng)
    fine = periodic_aniso_blur(rng.standard_normal((SIZE, SIZE)).astype(np.float32), 1.0, 1.0)
    fine /= float(np.std(fine) + 1e-8)

    grain = 0.62 * peb1 + 0.28 * peb2 + 0.10 * (0.5 + 0.12 * fine)
    grain_c = grain - float(np.mean(grain))
    bump = np.clip(0.50 + grain_c * 0.45, 0.26, 0.74)

    write_png(os.path.join(OUT_DIR, "dash_softtouch_grain_bump.png"), np.clip(bump * 255.0, 0, 255).astype(np.uint8))
    print("  Wrote dash_softtouch_grain_bump.png")


def main() -> None:
    rng = np.random.default_rng(20260414)
    generate_brushed_silver(rng)
    generate_softtouch_bump(rng)
    print("All 3 bare-console PBR textures generated successfully.")


if __name__ == "__main__":
    main()
