# Building

The ready-built programs and disks are in [`application/`](../application) and on the
[releases page](https://github.com/M64GitHub/sid-wizard-vessel/releases). To build them yourself:

## Tools

| tool | version | why |
|---|---|---|
| [64tass](https://sourceforge.net/projects/tass64/) | any recent | assembler |
| exomizer | **2.0.7 – 2.0.9** | packer; see below |
| c1541 | from [VICE](https://vice-emu.sourceforge.io/) | disk images |
| make, sh | | |

exomizer 2.0.9 isn't in package managers any more. Build it from source:

```sh
tools/build-exomizer.sh            # clones the 2.0.9 tag, builds, installs to ~/.local/bin
export PATH="$HOME/.local/bin:$PATH"
```

## Build

```sh
cd sources
make                # everything into ../application
make wizard         # just SID-Wizard-Vessel-1.8.prg
make wizardlabels   # VICE label file WIZARDLABELS.txt, for debugging in the monitor
make wizarddump     # full assembler listing WIZARD.asm
```

If c1541 isn't on PATH: `make CBMDISK=/path/to/c1541`.

`make` builds the editor (normal and KERNAL-load), SID-Maker (1.8, SFX, SWP, SWP-FX, KERNAL-load), the built-in
manual, and three disks: disk 1 (programs + example tunes), disk 2 (more tunes), the instrument disk. The
`SWMconvert` / `sng2swm` converters are Hermit's 32-bit Linux tools; their build steps are allowed to fail.

## Why exactly exomizer 2.0.7 – 2.0.9

The splash wrapper (`sources/SID-Wizard-Vessel-splashed.asm`) takes over exomizer's launcher: it rewrites the
BASIC `SYS` line to point at the splash code, which overwrites the byte at `$080D`. After the splash it writes
`$A0` back there and jumps to `$080D`. That only works with the 2.0.x decruncher, which starts with `LDY #`:

```
2.0.x decruncher at $080D:  A0 38 78 E6 01 BA BD ..   LDY #$38 / SEI / INC $01 / TSX ...
3.x   decruncher at $080D:  78 E6 01 BA BD .. A0 38   SEI / INC $01 / TSX ... LDY #$38
```

With 3.x the program crashes at start, without any build error. 2.0.10 and later work, but compress
differently, so the result isn't byte-identical to the released files. The Makefile checks the version
(`make toolcheck`) and stops with a message otherwise.

## The 64tass trap (fixed)

64tass's `GEQ` / `GNE` / ... are "always taken" branches: the assembler may turn them into a `JMP`, or, since
1.60 (2025), into an `RTS` if the target is one. Hermit's source used `geq` twice as a real conditional branch
to an `RTS` (paste in `insdelcopy.inc`, jump-to-instrument in `keyhandler.inc`); with 64tass 1.60 both would
silently stop working. They're plain `beq` now, which assembles to the same bytes as before with every 64tass.

## The splash picture

The splash is painted as a PNG: [`sources/graphics/splash-vessel-live.png`](../sources/graphics/splash-vessel-live.png),
128×120 pixels (16×15 character cells), C64 colours, at most 2 colours per 8×8 cell (hires). `make` converts it
with [`tools/gfx/splash.py`](../tools/gfx/splash.py) (pure Python 3) into `sources/graphics/sw-splash-vessel.prg`
whenever the PNG changes, and reports any cell with more than 2 colours.

```sh
tools/gfx/splash.py build sources/graphics/splash-vessel-live.png sources/graphics/sw-splash-vessel.prg
tools/gfx/splash.py show sources/graphics/sw-splash-vessel.prg preview.png --scale 4
tools/gfx/splash.py design new.png    # regenerate the generated design (needs ImageMagick and the C64 TrueType font)
```

Paint in any pixel editor at native size; colours are matched to the nearest C64 colour (Pepto palette).

## The header sprites

The logo band in the top border is 7 hires sprites side by side, X-expanded on screen. It's painted as
[`sources/graphics/sw-header.png`](../sources/graphics/sw-header.png): 168×21, one image pixel per sprite pixel,
any non-black pixel is set. `make` converts it with [`tools/gfx/sprites.py`](../tools/gfx/sprites.py) into
`sources/graphics/sw-header.prg`. A 336×21 version with doubled pixels works too (handy in GIMP).

In Aseprite, *Sprite → Properties → Pixel Aspect Ratio: Double-wide Pixels (2:1)* shows it as on screen.

The editor writes into parts of the header while it runs (track and pattern numbers, octave, tempo, the meters,
the oscilloscope, the letter after "1.8"): pixels painted there are replaced on screen.
[`sw-header-guide.png`](../sources/graphics/sw-header-guide.png) shows those areas (yellow: written by the
editor, red: changes while playing); load it as a layer while painting.

```sh
tools/gfx/sprites.py export sources/graphics/sw-header.prg header.png [--wide]
tools/gfx/sprites.py build header.png sources/graphics/sw-header.prg
```

## Reproducible

With these tools the build is byte-identical to the committed `application/` files. The
[build workflow](../.github/workflows/build.yml) checks that on every push: it rebuilds everything from source
and fails if anything differs.

## Release

Push a tag `sw-live-X.Y.Z`: the [release workflow](../.github/workflows/release.yml) builds, verifies, packs
`sid-wizard-vessel-live-X.Y.Z.zip` (`tools/package.sh`) and creates a **draft** GitHub release with it. Check
the draft, then publish it.
