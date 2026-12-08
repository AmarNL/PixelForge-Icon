#!/usr/bin/env python3
"""PixelForge-Icon v0.1.0 — Zero-dependency multi-size PNG, ICO & iconset generator."""

from __future__ import annotations

import argparse
import struct
import zlib
from pathlib import Path
from typing import Iterable


def _crc_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def encode_png_rgba(width: int, height: int, rgba: bytes) -> bytes:
    """Encode raw RGBA bytes into a valid PNG image using only stdlib zlib."""
    if len(rgba) != width * height * 4:
        raise ValueError("RGBA buffer length mismatch")
    stride = width * 4
    rows = bytearray()
    for y in range(height):
        rows.append(0)  # filter type 0 (None)
        rows.extend(rgba[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _crc_chunk(b"IHDR", ihdr)
        + _crc_chunk(b"IDAT", idat)
        + _crc_chunk(b"IEND", b"")
    )


def decode_png_rgba(blob: bytes) -> tuple[int, int, bytes]:
    """Decode an uncompressed/filtered 8-bit RGB or RGBA PNG into RGBA bytes."""
    if not blob.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Not a valid PNG file")
    pos = 8
    width = height = 0
    color_type = 6
    idat = bytearray()
    while pos + 8 <= len(blob):
        length = struct.unpack(">I", blob[pos : pos + 4])[0]
        tag = blob[pos + 4 : pos + 8]
        data = blob[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", data)
            if bit_depth != 8 or color_type not in (2, 6):
                raise ValueError("Only 8-bit RGB or RGBA PNGs are supported")
        elif tag == b"IDAT":
            idat.extend(data)
        elif tag == b"IEND":
            break

    raw = zlib.decompress(bytes(idat))
    bpp = 4 if color_type == 6 else 3
    stride = width * bpp
    out = bytearray(width * height * 4)
    prev = bytearray(stride)
    idx = 0
    for y in range(height):
        flt = raw[idx]
        idx += 1
        cur = bytearray(raw[idx : idx + stride])
        idx += stride
        if flt == 1:  # Sub
            for i in range(bpp, stride):
                cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
        elif flt == 2:  # Up
            for i in range(stride):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif flt == 3:  # Average
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif flt == 4:  # Paeth
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[i] = (cur[i] + pr) & 0xFF
        prev = cur
        for x in range(width):
            si = x * bpp
            di = (y * width + x) * 4
            out[di : di + 3] = cur[si : si + 3]
            out[di + 3] = cur[si + 3] if bpp == 4 else 255
    return width, height, bytes(out)


def resize_bilinear(src_w: int, src_h: int, rgba: bytes, dst_w: int, dst_h: int) -> bytes:
    """Resize an RGBA buffer using bilinear interpolation."""
    out = bytearray(dst_w * dst_h * 4)
    for y in range(dst_h):
        sy = (y + 0.5) * src_h / dst_h - 0.5
        y0 = max(0, min(src_h - 1, int(sy)))
        y1 = min(src_h - 1, y0 + 1)
        fy = max(0.0, sy - y0)
        for x in range(dst_w):
            sx = (x + 0.5) * src_w / dst_w - 0.5
            x0 = max(0, min(src_w - 1, int(sx)))
            x1 = min(src_w - 1, x0 + 1)
            fx = max(0.0, sx - x0)
            i00 = (y0 * src_w + x0) * 4
            i10 = (y0 * src_w + x1) * 4
            i01 = (y1 * src_w + x0) * 4
            i11 = (y1 * src_w + x1) * 4
            di = (y * dst_w + x) * 4
            for ch in range(4):
                v = (
                    rgba[i00 + ch] * (1 - fx) * (1 - fy)
                    + rgba[i10 + ch] * fx * (1 - fy)
                    + rgba[i01 + ch] * (1 - fx) * fy
                    + rgba[i11 + ch] * fx * fy
                )
                out[di + ch] = max(0, min(255, int(round(v))))
    return bytes(out)


def generate_procedural_icon(size: int, accent: tuple[int, int, int] = (242, 179, 61)) -> bytes:
    """Generate a crisp geometric square app icon when no input PNG is given."""
    bg = (27, 20, 32, 255)
    out = bytearray(size * size * 4)
    pad = max(1, size // 12)
    border = max(1, size // 16)
    for y in range(size):
        for x in range(size):
            i = (y * size + x) * 4
            in_border = (
                pad <= x < size - pad
                and pad <= y < size - pad
                and (x < pad + border or x >= size - pad - border or y < pad + border or y >= size - pad - border)
            )
            in_core = size // 3 <= x < (2 * size) // 3 and size // 3 <= y < (2 * size) // 3
            if in_border or in_core:
                out[i : i + 4] = bytes([accent[0], accent[1], accent[2], 255])
            else:
                out[i : i + 4] = bytes(bg)
    return bytes(out)


def build_ico(png_entries: Iterable[tuple[int, bytes]]) -> bytes:
    """Pack PNG-encoded icon frames into a valid Windows .ico container."""
    entries = list(png_entries)
    header = struct.pack("<HHH", 0, 1, len(entries))
    offset = 6 + 16 * len(entries)
    dir_table = bytearray()
    payload = bytearray()
    for sz, png_bytes in entries:
        dim = 0 if sz >= 256 else sz
        dir_table.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png_bytes), offset))
        payload.extend(png_bytes)
        offset += len(png_bytes)
    return header + bytes(dir_table) + bytes(payload)


def parse_hex_color(value: str) -> tuple[int, int, int]:
    h = value.lstrip("#")
    if len(h) != 6:
        raise ValueError("Color must be 6-digit hex, e.g. #f2b33d")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PixelForge-Icon — Multi-size PNG & .ico icon generator")
    parser.add_argument("--input", "-i", help="Source 8-bit RGB/RGBA PNG path (omit to generate geometric icon)")
    parser.add_argument("--out", "-o", default="./icons_out", help="Output directory (default: ./icons_out)")
    parser.add_argument("--sizes", default="16,32,64,128,256", help="Comma-separated icon sizes")
    parser.add_argument("--accent", default="#f2b33d", help="Hex accent color for procedural icon")
    args = parser.parse_args(argv)

    sizes = sorted({int(s.strip()) for s in args.sizes.split(",") if s.strip()})
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.input:
        src_w, src_h, src_rgba = decode_png_rgba(Path(args.input).read_bytes())
    else:
        max_sz = max(sizes)
        src_w = src_h = max_sz
        src_rgba = generate_procedural_icon(max_sz, parse_hex_color(args.accent))

    ico_frames: list[tuple[int, bytes]] = []
    for sz in sizes:
        resized = src_rgba if (sz == src_w and sz == src_h) else resize_bilinear(src_w, src_h, src_rgba, sz, sz)
        png_bytes = encode_png_rgba(sz, sz, resized)
        (out_dir / f"icon_{sz}x{sz}.png").write_bytes(png_bytes)
        if sz <= 256:
            ico_frames.append((sz, png_bytes))

    if ico_frames:
        (out_dir / "app.ico").write_bytes(build_ico(ico_frames))

    print(f"PixelForge-Icon v0.1.0: wrote {len(sizes)} PNGs + app.ico to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
