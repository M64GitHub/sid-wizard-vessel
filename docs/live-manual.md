# SID-Wizard-Vessel Live: the manual

Step by step from power-on to playing live in sync. The screenshots come from VICE with the fake MIDI clock of
[`tools/vice`](testing-in-vice.md); on a real C64 with Vessel it looks the same. The tune is "CLUB64" by M64 (Mario64 in HVSC):
[`examples/club64.swm`](../examples/club64.swm), also on disk 1.

For the editor itself (patterns, instruments, tables) see Hermit's manual:
[`manuals/SID-Wizard-1.8-UserManual.txt`](../manuals/SID-Wizard-1.8-UserManual.txt).

1. [What you need](#1-what-you-need)
2. [Start the editor](#2-start-the-editor)
3. [Load your tune](#3-load-your-tune)
4. [Select MIDI device VESSEL](#4-select-midi-device-vessel)
5. [Arm: SYNC MODE](#5-arm-sync-mode)
6. [Press play on your gear](#6-press-play-on-your-gear)
7. [Jump around in the orderlist](#7-jump-around-in-the-orderlist)
8. [Hold, move, continue](#8-hold-move-continue)
9. [Mute channels](#9-mute-channels)
10. [Stop, and start again](#10-stop-and-start-again)
11. [Keys](#11-keys)
12. [Tips for the stage](#12-tips-for-the-stage)

## 1. What you need

- A C64 (tested on an original PAL C64) and a [Vessel](https://github.com/anarkiwi/vessel) MIDI interface on the
  user port.
- A MIDI clock source on Vessel's MIDI in: drum machine, sequencer, DAW. It must send MIDI Start, Clock and Stop.
- A tune that fits this version: single-speed, **tempo 06**, at most **90 patterns**, and orderlists whose
  tracks line up (see [tips](#12-tips-for-the-stage)).

## 2. Start the editor

Disk 1 (`SID-Wizard-Vessel-1.8-disk1.d64`):

```
LOAD"SW-VESSEL-LIVE",8
RUN
```

(`sw-vessel-kernal` is the KERNAL-load version, for fastloader cartridges that clash with SID-Wizard's own
loader, like the Final Cartridge III.)

The splash shows while the editor depacks:

![Splash](images/00-splash.png)

The startup menu lets you pick the player type. Pick the one your tune was made with (club64 uses EXTRA) and
press RETURN.

![Startup menu](images/01-startup-menu.png)

## 3. Load your tune

F8 opens the menu. LOAD TUNE, RETURN, pick the file, RETURN.

![Tune loaded](images/02-tune-loaded.png)

Check the tempo in the line at the bottom right: **Subtune 00 – Tempo 06**. If it's something else, change it
with `<` / `>` (SHIFT + `,` / `.`). Why 06: one MIDI clock plays one player tick, 24 per beat, so tempo 6 gives
four rows per beat ([details](how-it-works.md#why-tempo-06)).

## 4. Select MIDI device VESSEL

F8, go down to **MIDIDEV**, press RETURN until it shows **VESSEL**. On a real Vessel you'll see `MIDIDEV: VESSEL`;
a `!` instead of the `:` means SID-Wizard couldn't talk to the device (in VICE that's expected: there's no
Vessel). Without an answering Vessel the editor slows down and the sprites in the top border disappear: the MIDI
poll reads the empty user port as 255 bytes every frame. (In VICE, [`tools/vice`](testing-in-vice.md) emulates an
idle Vessel.)

![MIDI device VESSEL](images/03-menu-mididev.png)

## 5. Arm: SYNC MODE

Two rows further down: **SYNC MODE**, RETURN.

![SYNC MODE in the menu](images/04-menu-sync-mode.png)

SID-Wizard returns to the editor, **armed**. The instrument window is replaced by the status window, and nothing
plays until MIDI Start comes in. The top border stays empty in sync mode: without the raster interrupt there are
no border sprites, so the meters and the oscilloscope move into the status window.

![Armed](images/05-armed.png)

The status window:

<img src="images/status-window.png" align="right" width="164" alt="Status window">

- **VESSEL NMI**: "NMI" blinks once playback runs.
- **meters + scope**: pulse width and filter, and the channel 3 oscilloscope. Its colour shows the play mode:
  purple = playing on, green = holding.
- **OSC 01 02 03**: the three tracks.
- **WF / INS**: current waveform and instrument per track.
- **PRV / PTN**: previous and current pattern per track.
- below: the next 15 orderlist entries per track: where playback goes next.
- bottom: subtune and tempo.

<br clear="right">

## 6. Press play on your gear

Press play on your drum machine / sequencer / DAW. SID-Wizard starts on the first clock after MIDI Start, in time
with everything else. Follow play is on, so the pattern view follows the playback.

![Playing in sync](images/06-playing.png)

## 7. Jump around in the orderlist

**Cursor down / up** moves the playback position forward / back in the orderlist, all three tracks together.
The playing pattern is **not** cut off: the jump happens at its end, on the beat.

Pressed cursor down twice: the queue in the status window moved on, the current pattern still plays...

![Jump queued](images/07-jump-queued.png)

...and at its end playback continues from the new position.

![Jumped](images/08-jumped.png)

You can go back to the virtual position -1: the next pattern played is then the song start. That's how you play
the song again from the top.

## 8. Hold, move, continue

The live feature: hold a pattern, pick where to go next while it loops, then let go.

![Hold, move, continue](images/hold-move-continue.gif)

**F3: hold.** The playing pattern loops. The oscilloscope turns green.

![Hold](images/09-hold.png)

**Cursor up / down while holding** moves the position; the held pattern keeps looping.

![Moved while holding](images/10-moved-while-held.png)

![Still holding](images/11-still-held.png)

**F1: continue.** The loop is released (oscilloscope purple). The pattern plays to its end...

![Continue](images/12-continue.png)

...and playback goes on from the new position. F1 also sends MIDI Start out through Vessel.

![New position](images/13-new-position.png)

## 9. Mute channels

**SHIFT + 1 / 2 / 3** mutes and unmutes a track, as in normal SID-Wizard.

![Track 1 muted](images/14-mute.png)

## 10. Stop, and start again

**MIDI Stop** from your gear (or **F4**) leaves sync mode and returns to the normal editor. To play again, enter
SYNC MODE again (F8 → SYNC MODE): SID-Wizard waits for the next MIDI Start, so all devices start together again.

## 11. Keys

| Key | in sync mode |
|---|---|
| Cursor down / up | move the playback position forward / back in the orderlist; the jump happens at the end of the playing pattern |
| F3 | hold: loop the playing pattern (oscilloscope green); press again to release |
| F1 | continue: release the hold and play on from the current position (oscilloscope purple); sends MIDI Start out |
| SHIFT + 1-3 | mute / unmute track 1-3 |
| F4 or MIDI Stop | leave sync mode |

Editing works while syncing: the keys act on the pattern window.

## 12. Tips for the stage

- **Line up the orderlists.** Cursor up/down moves all three tracks by one entry. Build your song so that the
  three tracks' entries belong together (same lengths per position), then every position is a clean section.
- **Think in sections.** Short patterns give quick jumps; long ones keep a groove going while you plan the next
  move.
- **Hold to buy time.** F3 on a groove, move to the break or the drop, F1 when the crowd is ready: the switch
  lands on the pattern boundary.
- **Position -1** restarts the song cleanly after the current pattern.
- **Single-speed only.** Sync plays one tick per clock with the single-speed player; multispeed tunes don't sync.
- Limitations: [README](../README.md#limitations).
