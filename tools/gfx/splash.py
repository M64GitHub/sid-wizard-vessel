#!/usr/bin/env python3
"""splash.py - the SID-Wizard-Vessel splash picture: PNG <-> C64 hires.

The splash (sources/SID-Wizard-Vessel-splashed.asm) shows the top-left 16x15 character cells (128x120 pixels)
of a full-screen hires picture in the usual .prg layout: load address, 8000 bytes bitmap, 1000 bytes screen
colours (high nibble = colour of set pixels, low nibble = background), 1 byte background.

  splash.py build IN.png OUT.prg   PNG (C64 palette, max. 2 colours per 8x8 cell) -> hires .prg
  splash.py show IN.prg OUT.png    hires .prg -> PNG of the splash area (--full: the whole 320x200)

Pure Python (no imaging libraries), so the normal build needs nothing but python3. Colours are
matched to the nearest C64 colour (Pepto palette); cells with more than 2 colours are reported and fail.
"""
import argparse
import struct
import sys
import zlib

PALETTE = [  # Pepto
    (0x00, 0x00, 0x00), (0xFF, 0xFF, 0xFF), (0x68, 0x37, 0x2B), (0x70, 0xA4, 0xB2),
    (0x6F, 0x3D, 0x86), (0x58, 0x8D, 0x43), (0x35, 0x28, 0x79), (0xB8, 0xC7, 0x6F),
    (0x6F, 0x4F, 0x25), (0x43, 0x39, 0x00), (0x9A, 0x67, 0x59), (0x44, 0x44, 0x44),
    (0x6C, 0x6C, 0x6C), (0x9A, 0xD2, 0x84), (0x6C, 0x5E, 0xB5), (0x95, 0x95, 0x95),
]
BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW = range(8)
ORANGE, BROWN, LRED, DGREY, GREY, LGREEN, LBLUE, LGREY = range(8, 16)
SPLASH_W, SPLASH_H = 128, 120          # 16 x 15 cells


# ------------------------------------------------------------------------------------------- minimal PNG I/O
def png_read(path):
    """Non-interlaced PNG -> (w, h, [[(r,g,b)]]). Palette and grey: 1, 2, 4 or 8 bits per pixel (Aseprite saves
    a 16-colour picture as 4-bit indexed); RGB, grey+alpha, RGBA: 8 bits."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        sys.exit("splash: %s is not a PNG" % path)
    pos, idat, plte = 8, b"", None
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"PLTE":
            plte = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif typ == b"IDAT":
            idat += chunk
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    if interlace or depth == 16 or (depth < 8 and ctype not in (0, 3)):
        sys.exit("splash: %s: needs a non-interlaced PNG, 8 bits per channel (or 1/2/4-bit palette/grey)" % path)
    bits = depth * channels                         # bits per pixel
    bpp = max(1, bits // 8)                         # bytes per pixel, for the filters
    raw = zlib.decompress(idat)
    stride = (w * bits + 7) // 8
    prev = bytearray(stride)
    rows = []
    for y in range(h):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        px = []
        for x in range(w):
            if depth < 8:                           # packed palette index / grey level, MSB first
                pos = x * depth
                v = [(line[pos >> 3] >> (8 - depth - (pos & 7))) & ((1 << depth) - 1)]
                if ctype == 0:
                    v = [v[0] * 255 // ((1 << depth) - 1)]
            else:
                v = line[x * bpp:(x + 1) * bpp]
            if ctype == 3:
                px.append(plte[v[0]])
            elif ctype in (0, 4):
                px.append((v[0], v[0], v[0]))
            else:
                px.append(tuple(v[:3]))
        rows.append(px)
    return w, h, rows


def png_write(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in rows)

    def chunk(typ, payload):
        return struct.pack(">I", len(payload)) + typ + payload + struct.pack(">I", zlib.crc32(typ + payload))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def nearest(rgb):
    return min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(rgb, PALETTE[i])))


# ------------------------------------------------------------------------------------------- build / show
def cmd_build(args):
    w, h, rows = png_read(args.png)
    if w > 320 or h > 200:
        sys.exit("splash: %s is %dx%d, max. 320x200" % (args.png, w, h))
    if (w, h) != (SPLASH_W, SPLASH_H):
        print("splash: note: %s is %dx%d; the splash shows the top-left %dx%d" % (args.png, w, h, SPLASH_W, SPLASH_H))
    idx = [[nearest(px) for px in row] for row in rows]
    bitmap, screen, clashes = bytearray(8000), bytearray(1000), []
    for cy in range((h + 7) // 8):
        for cx in range((w + 7) // 8):
            cell = [idx[y][x] for y in range(cy * 8, min(cy * 8 + 8, h)) for x in range(cx * 8, min(cx * 8 + 8, w))]
            colours = sorted(set(cell), key=lambda c: -cell.count(c))
            if len(colours) > 2:
                clashes.append((cx, cy, colours))
                continue
            bg = BLACK if BLACK in colours else colours[0]
            fg = next((c for c in colours if c != bg), bg)
            screen[cy * 40 + cx] = fg << 4 | bg
            for y in range(8):
                byte = 0
                for x in range(8):
                    py, px = cy * 8 + y, cx * 8 + x
                    if py < h and px < w and idx[py][px] == fg and fg != bg:
                        byte |= 0x80 >> x
                bitmap[cy * 320 + cx * 8 + y] = byte
    if clashes:
        for cx, cy, cols in clashes:
            print("splash: cell %d,%d (pixels %d,%d) has %d colours: %s"
                  % (cx, cy, cx * 8, cy * 8, len(cols), ", ".join(str(c) for c in cols)), file=sys.stderr)
        sys.exit("splash: %d cells with more than 2 colours" % len(clashes))
    with open(args.prg, "wb") as f:
        f.write(bytes([0x00, 0x20]) + bitmap + screen + bytes([BLACK]))
    print("%s -> %s" % (args.png, args.prg))


def cmd_show(args):
    data = open(args.prg, "rb").read()[2:]
    bitmap, screen = data[:8000], data[8000:9000]
    w, h = (320, 200) if args.full else (SPLASH_W, SPLASH_H)
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            cx, cy = x // 8, y // 8
            col = screen[cy * 40 + cx]
            bit = bitmap[cy * 320 + cx * 8 + (y & 7)] & (0x80 >> (x & 7))
            row.append(PALETTE[col >> 4 if bit else col & 15])
        rows.append(row)
    if args.scale > 1:
        rows = [[px for px in row for _ in range(args.scale)] for row in rows for _ in range(args.scale)]
    png_write(args.png, rows)
    print("%s -> %s" % (args.prg, args.png))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build"); p.add_argument("png"); p.add_argument("prg"); p.set_defaults(fn=cmd_build)
    p = sub.add_parser("show"); p.add_argument("prg"); p.add_argument("png")
    p.add_argument("--full", action="store_true"); p.add_argument("--scale", type=int, default=1)
    p.set_defaults(fn=cmd_show)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
