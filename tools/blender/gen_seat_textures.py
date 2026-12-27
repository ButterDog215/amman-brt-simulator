"""Generate matte automotive black leather PBR textures for M4_Driver_Seat (M2.3j).

Outputs in C:\\BRT Project\\assets\\textures\\cockpit\\:
  - driver_seat_leather_albedo.png (1024x1024 RGB, tileable deep charcoal-black #17191C w/ subtle +/-5 pebble variation)
  - driver_seat_leather_bump.png   (1024x1024 RGB, tileable fine organic automotive leather pebble grain heightmap)

Strictly matte, zero blotches, uses numpy + stdlib zlib/struct.
"""

from __future__ import annotations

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


def tileable_value_noise(size: int, grid: int, rng: np.random.Generator) -> np.ndarray:
    """Smooth tileable 2D value noise via bicubic/cosine interpolation."""
    g = rng.uniform(0.0, 1.0, (grid, grid)).astype(np.float32)
    coords = np.linspace(0.0, grid, size, endpoint=False).astype(np.float32)
    i0 = np.floor(coords).astype(np.int32) % grid
    i1 = (i0 + 1) % grid
    t = coords - np.floor(coords)
    s = t * t * (3.0 - 2.0 * t)
    # Bilinear smoothstep on grid
    v00 = g[i0[:, None], i0[None, :]]
    v10 = g[i0[:, None], i1[None, :]]
    v01 = g[i1[:, None], i0[None, :]]
    v11 = g[i1[:, None], i1[None, :]]
    top = v00 * (1.0 - s[None, :]) + v10 * s[None, :]
    bot = v01 * (1.0 - s[None, :]) + v11 * s[None, :]
    return top * (1.0 - s[:, None]) + bot * s[:, None]


def main() -> None:
    rng = np.random.default_rng(20260419)
    n = 1024

    # Multi-scale organic matte automotive leather pebble grain (tileable!)
    n_pebble = tileable_value_noise(n, 128, rng)
    n_fine = tileable_value_noise(n, 256, rng)
    n_micro = tileable_value_noise(n, 512, rng)

    # Soft rounded leather pebble domes (creased valleys between rounded grain islands)
    pebble_ridge = 1.0 - np.abs(n_pebble * 2.0 - 1.0)
    pebble_dome = np.power(np.clip(pebble_ridge, 0.0, 1.0), 0.65)
    height = 0.55 * pebble_dome + 0.30 * n_fine + 0.15 * n_micro
    height = (height - height.min()) / max(1e-6, (height.max() - height.min()))

    # Albedo: #17191C (23, 25, 28) deep matte charcoal-black w/ gentle +/-5 organic pebble variation
    base = np.array([23.0, 25.0, 28.0], dtype=np.float32)
    albedo = base[None, None, :] + (height[..., None] - 0.5) * 9.5 + rng.normal(0.0, 0.9, (n, n, 1)).astype(np.float32)
    bump = np.repeat((height[..., None] * 255.0), 3, axis=2)

    write_png(os.path.join(OUT_DIR, "driver_seat_leather_albedo.png"), np.clip(albedo, 0, 255).astype(np.uint8))
    write_png(os.path.join(OUT_DIR, "driver_seat_leather_bump.png"), np.clip(bump, 0, 255).astype(np.uint8))
    print("  Wrote matte driver_seat_leather_albedo.png & driver_seat_leather_bump.png (1024x1024)")


if __name__ == "__main__":
    main()
