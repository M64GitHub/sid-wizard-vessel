#!/usr/bin/env python3
"""sprites.py - SID-Wizard's header sprites (the logo band in the top border): .prg <-> PNG.

The header is 7 hires sprites side by side (sources/graphics/sw-header.prg, shown at updispr). On screen they
are X-expanded: every sprite pixel is two screen pixels wide. As an image that's a 168x21 band, one image
pixel per sprite pixel; any non-black pixel is "set". In Aseprite, Sprite > Properties > Pixel Aspect Ratio
"Double-wide Pixels (2:1)" shows it as on screen. A 336x21 image (pixels doubled) is accepted too.

  sprites.py export IN.prg OUT.png [--wide]      header -> PNG (white on black)
  sprites.py build IN.png OUT.prg                PNG -> header (byte-identical for an unchanged picture)
  sprites.py guide IN.prg DUMP.bin ... OUT.png   reference image: which bytes the editor writes at runtime

The editor overwrites parts of the header while it runs: track and pattern numbers, octave, tempo, the meters,
the oscilloscope box, and sprite 4 rows 6-12 left byte: the letter after "1.8" (the player type E/L/M/B/D, or
M64's "V" for the normal player). Pixels painted there are replaced on screen; sources/graphics/sw-header-guide.png
shows those areas.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from splash import png_read, png_write  # noqa: E402  (pure-Python PNG I/O)

SPRITES, W, H = 7, 7 * 24, 21
META = [1 + 16 * n for n in range(SPRITES)]   # sprite byte 63 in Hermit's file (SPRedit's sprite info)
TRAILER = bytes([0x0C])                       # and one byte after the last sprite


def bit_at(data, x, y):
    n, sx = divmod(x, 24)
    b, bit = divmod(sx, 8)
    return bool(data[n * 64 + y * 3 + b] & (0x80 >> bit))


def cmd_export(args):
    data = open(args.prg, "rb").read()[2:]
    sx = 2 if args.wide else 1
    rows = [[(255, 255, 255) if bit_at(data, x, y) else (0, 0, 0) for x in range(W) for _ in range(sx)]
            for y in range(H)]
    png_write(args.png, rows)
    print("%s -> %s (%dx%d)" % (args.prg, args.png, W * sx, H))


def cmd_build(args):
    w, h, rows = png_read(args.png)
    if h != H or w not in (W, 2 * W):
        sys.exit("sprites: %s is %dx%d, need %dx%d (or %dx%d double-wide)" % (args.png, w, h, W, H, 2 * W, H))
    step = w // W
    data = bytearray(SPRITES * 64)
    for n in range(SPRITES):
        data[n * 64 + 63] = META[n]
    for y in range(H):
        for x in range(W):
            px = [rows[y][x * step + i] for i in range(step)]
            on = [sum(p) > 3 * 60 for p in px]
            if len(set(on)) > 1:
                sys.exit("sprites: %s: the two halves of double-wide pixel %d,%d differ" % (args.png, x, y))
            if on[0]:
                n, sx = divmod(x, 24)
                b, bit = divmod(sx, 8)
                data[n * 64 + y * 3 + b] |= 0x80 >> bit
    with open(args.prg, "wb") as f:
        f.write(bytes([0x00, 0x20]) + data + TRAILER)
    print("%s -> %s" % (args.png, args.prg))


def cmd_guide(args):
    static = open(args.prg, "rb").read()[2:2 + SPRITES * 64]
    dumps = [open(d, "rb").read()[2:2 + SPRITES * 64] for d in args.dumps]   # VICE "save" files of updispr
    runtime = {i for i in range(SPRITES * 64) if any(d[i] != static[i] for d in dumps)}
    animated = {i for i in range(SPRITES * 64) if len({d[i] for d in dumps}) > 1}
    rows = []
    for y in range(H):
        row = []
        for x in range(W):
            n, sx = divmod(x, 24)
            i = n * 64 + y * 3 + sx // 8
            on = bit_at(static, x, y)
            if i in animated:
                row.append((255, 80, 80) if on else (110, 20, 20))       # changes while playing
            elif i in runtime:
                row.append((255, 220, 0) if on else (100, 80, 0))        # written by the editor
            else:
                row.append((200, 200, 200) if on else (0, 0, 0))        # your picture, shown as painted
        rows.append(row)
    png_write(args.png, rows)
    print("%s: %d runtime bytes, %d of them animated -> %s" % (args.prg, len(runtime), len(animated), args.png))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("export"); p.add_argument("prg"); p.add_argument("png"); p.add_argument("--wide", action="store_true")
    p.set_defaults(fn=cmd_export)
    p = sub.add_parser("build"); p.add_argument("png"); p.add_argument("prg"); p.set_defaults(fn=cmd_build)
    p = sub.add_parser("guide"); p.add_argument("prg"); p.add_argument("dumps", nargs="+"); p.add_argument("png")
    p.set_defaults(fn=cmd_guide)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
