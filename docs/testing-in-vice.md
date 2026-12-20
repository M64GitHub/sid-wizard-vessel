# Testing in VICE

VICE doesn't emulate Vessel. SID-Wizard-Vessel still runs, and even SYNC MODE arms (entering it only writes to
the user port), but the MIDI clock never comes. [`tools/vice/vsync.py`](../tools/vice/vsync.py) stands in for
Vessel and a sequencer: a MIDI clock, MIDI Start and Stop, plus virtual keys, snapshots and screenshots. All the
screenshots in these docs were made with it.

Everything happens through VICE's remote monitor and in emulator RAM only: the release build isn't changed.

## Needs

- [VICE](https://vice-emu.sourceforge.io/) (`x64sc`, `c1541`): on PATH, or set `X64SC` / `C1541`. On macOS the
  usual `/Applications/vice-*/bin/` is found by itself.
- Python 3, and `64tass` on PATH (for the label file).
- A build in `application/` ([building.md](building.md)).

## Quick start

```sh
tools/vice/vsync.py run                        # VICE + SID-Wizard-Vessel; drive 8: the example tunes, club64 first
                                               # (or: run --tune my-tune.swm)
tools/vice/vsync.py setup                      # scripted: player, load the tune, MIDI device VESSEL, SYNC MODE
tools/vice/vsync.py start                      # MIDI Start (+ clock at 125 BPM)
```

Now play live with your real keyboard in the VICE window: cursor up/down, F3, F1, SHIFT 1-3.

```sh
tools/vice/vsync.py bpm 140                    # tempo change
tools/vice/vsync.py stop                       # MIDI Stop: back to the editor (the clock keeps running)
tools/vice/vsync.py snap load armed            # back to "armed" in a second (setup saved it)
tools/vice/vsync.py start
```

## Commands

| command | does |
|---|---|
| `run [--tune F.swm ...] [--prg P]` | start VICE with the remote monitor and SID-Wizard-Vessel. Drive 8 gets a tune disk made from the given `.swm` files (default: `examples/*.swm`, `club64.swm` first) |
| `setup [--player P] [--shots DIR]` | from the startup menu to "armed": player (default `extra`), load the first tune on the disk, MIDI device VESSEL, SYNC MODE; saves the snapshot `armed`. `--shots` takes a screenshot at each step |
| `clock [BPM\|off]` | MIDI clock on (default 125 BPM) or off. It runs until you turn it off, like a sequencer that always sends clock |
| `start [BPM]` | MIDI Start; turns the clock on first if it's off. Only works in sync mode, like on hardware |
| `stop` | MIDI Stop: SID-Wizard leaves sync mode |
| `bpm BPM` | change the tempo |
| `key KEY ...` | tap keys in order: `key f8`, `key down down return`, `key shift+1`. Names: `a`-`z` `0`-`9` `return` `space` `del` `stop` `home` `f1`-`f8` `up` `down` `left` `right` `shift` `cbm` `ctrl` `larrow` `uparrow` `pound` `+ - . , : ; @ * = /` |
| `shot FILE.png` | screenshot (native 384×272) |
| `snap save\|load NAME` | VICE snapshot in `tools/vice/work/snapshots/` |
| `status` | sync mode, clock, NMI vector, helpers |
| `mon "CMD" ...` | raw VICE monitor commands, e.g. `mon "m 27 27"` (playback position of track 1) |
| `labels` | regenerate the label file (done by itself when the sources change) |
| `quit` | close VICE |

Generated files (label file, tune disk, snapshots, VICE config, log) go to `tools/vice/work/`, which is
gitignored. Your own VICE settings are not touched: vsync runs VICE with its own config file.

## How it fakes Vessel

| real setup | in VICE |
|---|---|
| Vessel pulses /FLAG for each MIDI clock → NMI | CIA2 timer A fires the NMIs: 24 per quarter note, so 125 BPM = 50 Hz |
| Vessel only sends NMIs while SID-Wizard has switched them on (`FD 04 09` on entering sync mode, `FD 04 00` on leaving) | `MIDIC64.setNMI` is hooked: when SID-Wizard installs `VESSELNMI` the timer NMI is enabled, any other vector disables it |
| `NMIReadMIDI` reads `$F8` / `$FA` / `$FC` from Vessel | `NMIReadMIDI` is patched to `LDY #$F8 / RTS` (every NMI is a clock); Start and Stop set `NMI_MIDI_START` / `NMI_MIDI_STOP` directly |
| outside sync mode SID-Wizard polls Vessel every frame; an idle Vessel answers "0 bytes" | the poll's byte-count read (`MIDIC64.GetData`) is patched to `LDY #0`. Without it, VICE's empty user port reads as 255 bytes every frame: the editor crawls and the header sprites miss the top border |
| you press keys | SID-Wizard's `lda $dc01` keyboard reads become `jsr vkeys`, which ANDs the real keyboard with a virtual key matrix. The real keyboard keeps working |

The helpers are in [`tools/vice/vhelper.asm`](../tools/vice/vhelper.asm), loaded at `$CF80`, in the free RAM
between the Vessel code and `$D000`. vsync finds SID-Wizard's addresses through a VICE label file built from
the sources, so it follows source changes.

`setup` steers the menus by reading SID-Wizard's own variables (`menu.menucurpos`, `Config.MIDIdev`,
`VESSELMODE`, the startup menu's `selection`), not by counting key presses blind.

## Limits

- The clock is perfectly steady; real MIDI has jitter, and Vessel's timing isn't emulated.
- MIDI notes and MIDI out aren't emulated.
- Keys are taps of 200 ms by default (SID-Wizard repeats a held key after 260 ms).
- One VICE with the remote monitor at a time (port 6510).
