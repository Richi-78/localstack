#!/usr/bin/env python3
"""
Generate the LocalStack application icon as PNG files -- pure standard
library, no imaging dependencies.

The mark mirrors the in-app logo (src/ui.py::_paint_logo): three rounded
horizontal bars on a dark rounded tile. Output follows the freedesktop icon
layout: <out-dir>/<size>x<size>/apps/localstack.png
"""

import argparse
import os
import struct
import zlib

SIZES = (48, 64, 128, 256, 512)

BG = (0x14, 0x19, 0x22, 255)        # dark surface, like the app sidebar
BAR_TOP = (0x5B, 0x8C, 0xFF, 255)   # accent_hover (dark palette)
BAR_MID = (0x3F, 0x78, 0xF5, 255)   # accent
BAR_BOT = (0x8A, 0xB4, 0xFF, 255)   # accent_on_soft

# Geometry in 256-unit space; scaled to whatever size we render.
TILE = (8, 8, 248, 248, 48)         # x0, y0, x1, y1, radius
BARS = (
    (32, 32, 224, 72, 14, BAR_TOP),
    (32, 104, 224, 144, 14, BAR_MID),
    (32, 176, 224, 216, 14, BAR_BOT),
)


def in_round_rect(x, y, x0, y0, x1, y1, r):
    """True if (x, y) lies in the rounded rectangle (Minkowski disk test)."""
    dx = max(x0 + r - x, 0, x - (x1 - r))
    dy = max(y0 + r - y, 0, y - (y1 - r))
    return dx * dx + dy * dy <= r * r


def render(size):
    """Return RGBA rows for a size x size icon, 3x3 supersampled."""
    scale = size / 256.0
    rows = bytearray()
    for py in range(size):
        row = bytearray()
        for px in range(size):
            acc = [0, 0, 0, 0]
            for iy in range(3):
                sy = (py + (iy + 0.5) / 3) / scale
                for ix in range(3):
                    sx = (px + (ix + 0.5) / 3) / scale
                    color = (0, 0, 0, 0)
                    if in_round_rect(sx, sy, *(t * scale for t in TILE)):
                        color = BG
                        for bx0, by0, bx1, by1, br, col in BARS:
                            if in_round_rect(sx, sy, bx0 * scale, by0 * scale,
                                             bx1 * scale, by1 * scale, br * scale):
                                color = col
                                break
                    for c in range(4):
                        acc[c] += color[c]
            # average the 3x3 samples
            row += bytes((v + 4) // 9 for v in acc)
        rows += row
    return rows


def write_png(path, size, rows):
    def chunk(tag, data):
        block = tag + data
        return (struct.pack(">I", len(data)) + block
                + struct.pack(">I", zlib.crc32(block) & 0xFFFFFFFF))

    stride = size * 4
    raw = bytearray()
    for y in range(size):
        raw.append(0)  # filter: none
        raw += rows[y * stride:(y + 1) * stride]

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True,
                        help="icon theme root, e.g. ~/.local/share/icons/hicolor")
    parser.add_argument("--sizes", type=int, nargs="+", default=list(SIZES))
    args = parser.parse_args()

    for size in args.sizes:
        target = os.path.join(args.out_dir, f"{size}x{size}", "apps")
        os.makedirs(target, exist_ok=True)
        path = os.path.join(target, "localstack.png")
        write_png(path, size, render(size))
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
