# How it works

What SID-Wizard-Vessel Live changes in SID-Wizard 1.8.7 (Vessel port by anarkiwi), and why. Routine and label
names are given so you can find the code: almost all of it is in `sources/include/vessel/`, plus small hooks in
the key handler, the menu and the displayers.

- [The idea: one MIDI clock, one player tick](#the-idea-one-midi-clock-one-player-tick)
- [Entering sync mode](#entering-sync-mode)
- [The NMI handler](#the-nmi-handler)
- [The sync main loop](#the-sync-main-loop)
- [Why tempo 06](#why-tempo-06)
- [Moving in the orderlist: the jump waits for the pattern end](#moving-in-the-orderlist-the-jump-waits-for-the-pattern-end)
- [Hold and continue](#hold-and-continue)
- [Leaving sync mode](#leaving-sync-mode)
- [The status window](#the-status-window)
- [Menu, colours, sprites](#menu-colours-sprites)
- [Memory: where the code lives](#memory-where-the-code-lives)
- [Files touched](#files-touched)

## The idea: one MIDI clock, one player tick

Stock SID-Wizard does everything in a raster interrupt: playback, keyboard, display, and opening the borders
for the sprites. Its tempo comes from the C64's own frame rate.

In sync mode the raster interrupt is off. Vessel pulses CIA2's /FLAG line for every MIDI realtime message, each
pulse is an NMI, and every MIDI clock (`$F8`) plays exactly one player tick. The C64 follows the clock of your
drum machine, sequencer or DAW, not its own raster. The editor keeps running in a new main loop.

| | stock SID-Wizard | sync mode |
|---|---|---|
| player tick | raster IRQ, once per frame | NMI, once per MIDI clock |
| starts | F1 / F3 | MIDI Start (`$FA`) |
| stops | F4 / RUN/STOP | MIDI Stop (`$FC`) or F4 |
| keyboard, display | in the IRQ | in the sync main loop `vessel` |
| border sprites | yes | no (no raster IRQ to open the borders): a status window instead |

## Entering sync mode

Menu → **SYNC MODE** calls `run_menupoint_syncmode` (`vessel/vesselnmi.inc`). It refuses without a MIDI device
(`MIDIdev = 0`), then:

1. sets `VESSELMODE = VMODE_NMI_SYNC`
2. switches the raster IRQ off (`$D01A` bit 0)
3. `vessel_NMI_ON`: tells Vessel to pulse /FLAG for realtime messages only, and makes /FLAG an NMI:

   ```asm
   vessel_NMI_ON
           ...
           lda #$fd                ; Vessel command: FD 04 <features>
           sta $dd01
           lda #$04
           sta $dd01
           lda #%00001001          ; NMI on + NMI for realtime messages only (clock, start, stop)
           sta $dd01
           lda #<VESSELNMI
           ldy #>VESSELNMI
           jsr MIDIC64.setNMI      ; $FFFA/$FFFB and $0318/$0319
           lda #$90                ; CIA2: /FLAG interrupt only
           sta $dd0d
           rts
   ```

4. clears `NMI_MIDI_START` / `NMI_MIDI_STOP`, turns follow play on, initialises the player (`playadapter.inisubb`)
   and switches pattern-loop mode off (`playadapter.ptploff`)
5. saves the instrument-window area and draws the status window there (`v_scrn_save`, `clr_v_scrn`, `do_v_scrn`)
6. moves two of SID-Wizard's border sprites onto the screen: the pulse/filter meters and the channel 3
   oscilloscope (sprites 6 and 7, Y = 61)
7. jumps to the sync main loop `vessel`

Nothing plays yet: SID-Wizard is **armed** and waits for MIDI Start.

## The NMI handler

`VESSELNMI` (`vessel/vesselnmi.inc`):

```asm
VESSELNMI
        pha                     ; save A, $01, X, Y
        lda banksel
        pha
        txa
        pha
        tya
        pha
        lda #$35
        sta banksel             ; I/O on: the editor may have banked it out
        bit $dd0d               ; acknowledge CIA2, re-arm the NMI
        jsr NMIReadMIDI         ; read Vessel; flags START / STOP; Y = last byte
        lda NMI_MIDI_START
        beq _exitNMI            ; not started yet: ignore clocks
        cpy #MIDI.TimingClock   ; $F8?
        bne _exitNMI
        jsr playadapter.playsubb    ; one player tick
        jsr playadapter.followplay  ; follow play
        inc playadapter.seqrefr     ; ask the main loop to redraw the orderlist...
        inc display.insrefr+1       ; ...and the instrument data
        jsr playadapter.padapter
_exitNMI
        pla                     ; restore Y, X, $01, A
        tay
        pla
        tax
        pla
        sta banksel
        pla
        rti
```

`NMIReadMIDI` reads Vessel's byte count and the bytes from port B, and sets `NMI_MIDI_START` on `$FA` and
`NMI_MIDI_STOP` on `$FC`. Details that matter:

- **`$01` is forced to `$35`.** SID-Wizard's display code often runs with I/O banked out, and an NMI can come at
  any moment.
- **The port is always left in output mode**, SID-Wizard's idle state for Vessel, so a MIDI byte the editor is
  sending survives an NMI landing in the middle of it.
- **MIDI Stop is only flagged in the NMI.** The main loop does the actual exit.
- **The player itself (`player.asm`) is untouched.** Everything goes through SID-Wizard's own player entry
  points and variables.

## The sync main loop

`vessel` (`vessel/vesselsubs.inc`) replaces SID-Wizard's main loop while syncing:

```asm
vessel  ...
        lda NMI_MIDI_STOP
        beq +
        jmp VESSEL_NMISTOP      ; MIDI Stop came in: leave sync mode
+       ...
_vnmi_play
        lda #0
        sta curwind             ; keys act on the pattern window
        jsr keyhandler.keyer    ; keyboard: every pass
        dec DISP_SLOW_SKIP_CNT
        beq +
        jmp vessel
+       lda #DISP_SLOW_SKIP_SPEED   ; display: every 4th pass
        sta DISP_SLOW_SKIP_CNT
        jsr display
        jsr vessel_overlay_disp     ; the status window
        jsr playadapter.jamplay
        jsr cursord
        jsr display2
        jsr playadapter.dispScope   ; channel 3 oscilloscope
        jmp vessel              ; the NMI plays
```

The keyboard is read on every pass, so the keys stay responsive; the slow drawing happens on every 4th pass.

## Why tempo 06

MIDI clock runs at 24 pulses per quarter note, and SID-Wizard's tempo is ticks per row. At tempo 6 that's 4 rows
per beat: one row is a 16th note. At 125 BPM, 24 × 125 / 60 = 50 clocks per second, exactly the PAL frame rate,
so a tune sounds just as it does without sync.

## Moving in the orderlist: the jump waits for the pattern end

This is the heart of the live mode. SID-Wizard's player reads the next orderlist entry only when a pattern ends:
when the row data hits the `$FF` delimiter, it runs this instruction (`player.asm`):

```asm
ptncode .byte $BC, <SEQPOS, >SEQPOS ; ldy SEQPOS,x   (then: iny / jsr SEQSUB: read the next entry)
```

So moving the playback position only changes the three position bytes (`SEQPOS`, one per track at +0/+7/+14),
and the playing pattern always finishes first. Cursor up in sync mode (`keyhandler.inc`):

```asm
        lda VESSELMODE
        beq +                   ; not syncing: normal cursor up
        ldx player.SEQPOS
        inx
        beq +                   ; already at -1 ($FF): stop here
        dec player.SEQPOS
        dec player.SEQPOS+7
        dec player.SEQPOS+14    ; all three tracks
        rts
```

Position -1 is simply `$FF`: the player's own `iny` wraps it to 0, the song start. That's how you play the song
again from the top. Cursor down does the same with `inc`, and stops before the end of the orderlist: it checks
track 1's next entry for `$FE` / `$FF`. Because all three tracks move together, their orderlists have to line up.

## Hold and continue

SID-Wizard already has a pattern-loop mode (F3 "play pattern"): the editor rewrites `ptncode` in the player.
`playadapter.ptplyon` writes `JMP PTNPLAY` over it, `ptploff` puts `LDY SEQPOS,X` back:

```asm
ptnpcod jmp player.iPTNPLY                          ; pattern end: play the same pattern again
norpcod .byte $BC, <player.SEQPOS, >player.SEQPOS   ; pattern end: read the next orderlist entry
```

In sync mode:

- **F3** toggles this loop (`f3er`): **hold**. The oscilloscope sprite turns green (`$D02E = 5`).
- **F1** switches it off and plays on (`f1er` → `PlayBeg` → `ptploff`): **continue**. The oscilloscope turns
  purple (`$D02E = 4`). F1 also sends MIDI Start out through Vessel.

While holding, the position bytes can still be moved. The held pattern keeps looping; after F1 it plays to its
end, and only then does the player read the new position. That's the live trick: hold a groove, pick where to go
next, release, and the jump lands exactly on the pattern boundary.

![Status window while holding](images/status-window.png)

## Leaving sync mode

MIDI Stop (or F4, `f4er` → `jmp VESSEL_NMISTOP`) runs `VESSEL_NMISTOP`: playback off, `vessel_NMI_OFF`
(Vessel command `FD 04 00`, NMI vector back to SID-Wizard's own), status window restored (`v_scrn_restore`),
`VESSELMODE = 0`, back to the editor (`menu.retoedi`). Enter SYNC MODE again to wait for the next MIDI Start, so
all devices start together again.

## The status window

Without the raster IRQ there are no border sprites, so `do_v_scrn` draws a status window in screen columns
30-39, where the instrument editor normally is:

| row | shows | from |
|---|---|---|
| `VESSEL NMI` | "NMI" blinks once playback has started | `blink_vessel`, `NMI_MIDI_START` |
| meters + scope | pulse width / filter, channel 3 oscilloscope | border sprites 6 and 7, moved on screen |
| `WF` | current waveform per track | `player.WFGHOST` |
| `INS` | current instrument per track | `player.CURINS` |
| `PRV` | previous orderlist entry per track | `SEQUENCES` at `SEQPOS - 1` |
| `PTN` | current pattern per track | `player.CURPTN` |
| below | the next 15 orderlist entries per track | `v_disp_trackrow1..3` |

It's redrawn on the main loop's slow pass. Follow play is always on, for orientation.

## Menu, colours, sprites

- The menu was full: a separator line made room for **SYNC MODE** (`menu.inc`: `m64mode` →
  `run_menupoint_syncmode`). The author-info popup is skipped in sync mode.
- The **VESSEL** colour theme (`displayer2.inc`). To make room, four of Hermit's themes went: BRIGHTER,
  BROWNISH, RED&GREY and AMISH (9 → 6 themes).
- New header sprites (the logo band in the top border), hand-pixelled by M64: "SIDWIZ VESSEL". They're
  edited as a PNG ([building.md](building.md#the-header-sprites)). The player types other than NORMAL show their
  type letter in it, as in Hermit's original (`altplayers.inc`, `SetTypeIcon`).
- The startup menu reads "SW VESSEL-LIVE M64".
- A new splash picture, hand-pixelled by M64: "S.I.D. WIZARD", "VESSEL LIVE", SID-Wizard's WFARP table, an
  oscilloscope, the m64 logo and a starfield. It's painted as `sources/graphics/splash-vessel-live.png` and
  converted to hires by `tools/gfx/splash.py` ([building.md](building.md#the-splash-picture)); the splash code
  itself is unchanged. Hermit's original
  picture stays in `sources/graphics/sw-splash-hires.prg` / `.hbm`.

## Memory: where the code lives

The Vessel code (`vesselsubs.inc` + `vesselnmi.inc`, 2,451 bytes) sits at `$C36B–$CCFE`, right below `$D000`,
after the music data. That memory used to hold patterns: the pattern count went from 100 to 90 (`SWM-spec.src`),
10 × 256 bytes. 770 bytes are left (`$CCFE–$CFFF`); the build prints the remaining space as a warning.

The 2SID and 3SID editors no longer fit: their code area `$E400–$FFC0` overflows by `$20` / `$1C` bytes, whatever
the pattern count, so they're not built.

## Files touched

| file | change |
|---|---|
| `include/vessel/vesselnmi.inc` | NMI on/off, `VESSELNMI`, `NMIReadMIDI`, `VESSEL_NMISTOP`, `run_menupoint_syncmode` |
| `include/vessel/vesselsubs.inc` | sync main loop `vessel`, status window, screen save/restore |
| `include/keyhandler.inc` | sync branches in cursor up/down, F1, F3, F4 |
| `include/menu.inc` | SYNC MODE menu entry, no author popup in sync mode |
| `include/displayer1.inc`, `displayer2.inc` | skip parts of the display in sync mode, VESSEL colour theme |
| `include/altplayers.inc` | "V" in the logo sprite |
| `include/startupmenu.inc` | startup title |
| `MIDI-C64.asm` | 2021 polling path (`vesselReadMIDI`) also flags MIDI Start / Stop |
| `editor.asm` | main loop hands over to `vessel`, Vessel code included below `$D000` |
| `SWM-spec.src` | 90 patterns |
| `include/insdelcopy.inc`, `include/keyhandler.inc` | two `geq` → `beq` (see [building.md](building.md)) |

`player.asm` is unchanged: hold and continue use the pattern-loop mechanism SID-Wizard already had.
