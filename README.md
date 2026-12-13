# SID-Wizard-Vessel 1.8.7 / live sync

**SID-Wizard on a real C64, locked to external MIDI clock, for playing live.**

Press play on your drum machine, sequencer or DAW, and the C64 comes in on the one and stays in time. While it plays you can jump around the song, loop a pattern and mute channels.

This is [SID-Wizard](https://csdb.dk/release/?id=165302) 1.8.7 by Hermit, as ported to the [Vessel](https://github.com/anarkiwi/vessel) MIDI interface by anarkiwi. On top of that port I added the sync engine, a status window and the live controls: about 1,250 lines of 6502 assembly.

![SID-Wizard-Vessel in sync mode](https://user-images.githubusercontent.com/84202356/232265826-bd0bfb01-f728-4c70-bf0b-20333d5b59da.png)

*Sync mode: the editor on the left, the status window on the right (waveforms, instruments, previous and current pattern, the next orderlist entries, pulse and filter meters, the channel 3 oscilloscope).*

[![SID-Wizard-Vessel feature demonstration](http://img.youtube.com/vi/GRh49hOucJw/0.jpg)](http://www.youtube.com/watch?v=GRh49hOucJw)

*Feature demonstration on YouTube.*

## Features

- **External MIDI clock sync, in an NMI.** Every MIDI clock makes Vessel fire an NMI, and each NMI is one player tick. The C64 follows your clock, not its own raster.
- **Starts with the band.** Sync mode waits for MIDI Start, so everything begins together. MIDI Stop drops back to the editor.
- **Move through the song while it plays.** Cursor up/down moves the playback position in the orderlist. The playing pattern finishes first, then playback continues from the new position.
- **Hold a pattern.** F3 loops the current pattern (the oscilloscope turns green), F1 lets it go (purple).
- **Mute channels** with SHIFT 1-3, as in normal SID-Wizard.
- **Status window** in place of the instrument editor, since the border sprites are gone in sync mode (see below).

The Vessel README lists this fork as a supported app: *"the M64 fork uses Vessel's NMI-on-MIDI-clock for tighter sync"*. Its protocol is documented in the Vessel repo as [test/sidwizard/PROTOCOL.md](https://github.com/anarkiwi/vessel/blob/main/test/sidwizard/PROTOCOL.md).

## Playing live

1. Connect Vessel to the user port and your MIDI gear to Vessel.
2. In SID-Wizard, select MIDI device **VESSEL**.
3. Set the tune's **tempo to 06** (see [why](#why-tempo-06)).
4. Open the menu and choose **SYNC MODE**. SID-Wizard returns to the editor, armed.
5. Press play on your MIDI gear. SID-Wizard starts on the first clock after MIDI Start.

Keys in sync mode:

| Key | What it does |
|---|---|
| Cursor up / down | move the playback position back / forward in the orderlist; the jump happens at the end of the playing pattern |
| F3 | hold: loop the playing pattern (oscilloscope green) |
| F1 | continue: release the hold and play on from the current position (oscilloscope purple); also sends MIDI Start out |
| SHIFT 1-3 | mute / unmute channel 1-3 |
| F4 or MIDI Stop | leave sync mode |

Notes:

- You can move to a virtual position -1, so the next pattern played is the song start: a way to play the song again from the top.
- Follow play is always on, for orientation.
- MIDI Stop leaves sync mode. Enter it again to wait for the next MIDI Start, and all devices start together again.

## How it works

### One MIDI clock, one player tick

Stock SID-Wizard does everything in a raster interrupt: playback, keyboard, display, opening the borders for the sprites. In sync mode SID-Wizard-Vessel:

1. switches the raster interrupt off;
2. tells Vessel (command `FD 04 09`) to pulse CIA2's /FLAG line for MIDI realtime messages only: clock, start, stop;
3. enables only the /FLAG interrupt on CIA2 (`$90` to `$DD0D`), so each pulse is an NMI;
4. keeps the editor running in a new main loop.

The NMI handler (`sources/include/vessel/vesselnmi.inc`):

```asm
VESSELNMI  pha ...              ; save A, X, Y and $01
        lda #$35
        sta banksel             ; I/O on: the editor may have banked it out
        bit $dd0d               ; acknowledge CIA2, re-arm the NMI
        jsr NMIReadMIDI         ; read Vessel, flag START / STOP
        lda NMI_MIDI_START
        beq _exitNMI            ; not started yet: ignore clocks
        cpy #MIDI.TimingClock   ; $F8?
        bne _exitNMI
        jsr playadapter.playsubb    ; one player tick
        jsr playadapter.followplay
        ...
```

Details that matter:

- **`$01` is forced to `$35`** because SID-Wizard's display code often runs with I/O banked out, and an NMI can arrive at any moment.
- **The port is always left in output mode**, SID-Wizard's idle state for Vessel, so a MIDI byte the editor is sending survives an NMI landing in the middle of it.
- **MIDI Stop is only flagged in the NMI.** The main loop does the actual exit.
- **The player itself (`player.asm`) is untouched.** Everything works through SID-Wizard's own player entry points and variables.

### Why tempo 06

MIDI clock runs at 24 pulses per quarter note, and SID-Wizard's tempo is ticks per row. At tempo 6 that's 4 rows per beat, so one row is a 16th note. At 125 BPM, 24 × 125 / 60 = 50 clocks per second: exactly the PAL frame rate, so a tune sounds just as it does without sync.

### Moving in the orderlist

SID-Wizard reads the next orderlist entry only when a pattern ends (`ldy SEQPOS,x` / `iny`). So moving the playback position just changes those position bytes, and the jump happens at the next pattern boundary:

```asm
; cursor up in sync mode (sources/include/keyhandler.inc)
        ldx player.SEQPOS
        inx
        beq +                   ; already at -1 ($FF): stop
        dec player.SEQPOS
        dec player.SEQPOS+7
        dec player.SEQPOS+14    ; all three tracks
        rts
```

Position -1 is simply `$FF`: the player's own `iny` wraps it to 0, the song start. Cursor down stops at the end of the orderlist.

**F3** uses SID-Wizard's own self-modifying pattern loop: the player's `LDY SEQPOS,X` is rewritten to `JMP PTNPLAY`. **F1** puts the original instruction back.

### The status window

With the raster interrupt off there are no border sprites, so sync mode draws its own status window in screen columns 30-39, where the instrument editor normally is:

- `VESSEL NMI`: the "NMI" blinks once playback has started
- WF and INS: current waveform and instrument per channel
- PRV and PTN: previous and current pattern per channel
- the next 15 orderlist entries per track
- two of SID-Wizard's border sprites moved onto the screen: the pulse width / filter meters and the channel 3 oscilloscope

The keyboard is read on every pass of the main loop, and the display is redrawn every 4th pass.

![The first sync display, 2021](manuals/VESSELSYNC-DISPLAY.png)

*The first sync display from 2021, a full screen of status. It later moved into the editor as the window above.*

### Menu

![SYNC MODE in the menu](sources/graphics/2-2.png)

The menu gets a new **SYNC MODE** entry in the VESSEL colour theme. The menu was already full, so a separator line made room. Selecting it enters sync mode; F4 or MIDI Stop leaves it.

## Limitations

- **Single-speed tunes only:** sync calls the single-speed player, so multispeed tunes don't sync.
- **1SID only:** the 2SID and 3SID builds were dropped from this version.
- **Aligned orderlists:** cursor up/down moves all three tracks together, which assumes their orderlists line up.
- **MIDI notes are ignored in sync mode:** Vessel only forwards clock, start and stop.

## Building

Requires [64tass](https://sourceforge.net/projects/tass64/), exomizer and c1541 (from VICE). In `sources/`:

```
make            # everything into ../application
make wizard     # just SID-Wizard-Vessel
make wizardlabels   # VICE label file WIZARDLABELS.txt, for debugging in the monitor
make wizarddump     # full assembler listing WIZARD.asm
```

The ready-built `SID-Wizard-Vessel-1.8.prg` and disk images are in `application/`.

## History

My work started from anarkiwi's Vessel port of SID-Wizard 1.8.7, [anarkiwi/sid-wizard@a2f057d](https://github.com/anarkiwi/sid-wizard/commit/a2f057d) (May 2021). The 2021 history is in my earlier fork, [M64GitHub/sid-wizard](https://github.com/M64GitHub/sid-wizard) (branch `m64/sid-wizard-vessel`).

- **Jul 2021:** fork; VESSEL colour theme; SYNC MODE in the menu; first sync-in by polling
- **Aug 2021:** first fully working NMI sync, with sound
- **Sep 2021:** the status window moves into the editor; 1.0.0 NMI SYNC
- **Oct 2021:** wait for MIDI Start, so all devices begin together
- **Apr 2023:** this repo; the live version: orderlist moves, F3 hold, F1 continue, a "V for Vessel" in the logo sprite

## Credits

- **SID-Wizard** by Hermit (Mihaly Horvath), with much help from Soci of Singular Crew
- **Vessel** interface and the Vessel port of SID-Wizard by anarkiwi
- **Sync engine, status window and live controls** by M64

---

<details>
<summary>My original notes (2021, 2023)</summary>

A SID-Wizard version for the Vessel MIDI interface, with features for using in a live act.  

 - external MIDI tempo sync IN
 - move playback position freely inside orderlist
 - pattern loop / continue
 - channel mute/unmute

```
;==============================================================================
;--- Features for live usage added --------------------------------------------
;04/23                                                                      M64
;------------------------------------------------------------------------------

This (the current) version has now matured and includes features for use
in a live act. 

Quick summary:

 - enter sync mode: menu -> sync mode
 - SID-Wizard is now armed for playback
 - Press Play on your MIDI gear -> SID Wizard will start playing in sync
   (Tempo must be set to 06)
 - Cursor UP/DWN: move back/forward in the orderlist:
   currently playing pattern is not interrupted, playback will advance after 
   end of pattern is reached
   - Note: you can move in orderlist to (virtual) position -1, so next played 
     pattern is the song start. 
     (To keep the logic of moving around, and have a way to play the song again 
     from start)
 - F3 to hold (loop) the currently played pattern (oscilloscope turns green)
 - F1 continue (release looping pattern): playback will advance to wherever
   you moved in the orderlist 
   (oscilloscope turns purple)
 - SW standard channel muting/unmuting via SHIFT 1-3
 - Follow play is always on for better orientation
 - MIDI stop will exit sync mode. Enter it again to wait for MIDI start 
   (and all devices will play together from start again)
```
 ![Preview](https://user-images.githubusercontent.com/84202356/232265826-bd0bfb01-f728-4c70-bf0b-20333d5b59da.png)
 
 ### SID-Wizard-Vessel feature demonstration: (Youtube)  
 [![SID-Wizard-Vessel feature demonstration](http://img.youtube.com/vi/GRh49hOucJw/0.jpg)](http://www.youtube.com/watch?v=GRh49hOucJw )


```
;==============================================================================
;--- external MIDI SYNC IN via NMI --------------------------------------------
;09/21                                                                      M64
;------------------------------------------------------------------------------

First release candidate: MIDI SYNC IN has matured and now uses VESSEL/NMI only:
in the menu you can select "SYNC MODE": ON (1) or OFF (0) to enable the playback
synchronisation via incoming MIDI SYNC messages.
Timing is only correct for tune tempo 6.

```
``` 
^ menu point to switch sync mode ON ^

MODE 0: sync OFF - normal mode ( default, original VESSEL MIDI support by anarkiwi )
MODE 1: sync ON  - external MIDI sync in via NMI

sync OFF: is the default behavior of SID-Wizard (SW) with an attached MIDI device, 
where anarkiwi has implemented the original VESSEL MIDI support. 
( see https://github.com/anarkiwi/sid-wizard ) 
Playback is running in IRQ, and no sync in is done. When you have your VESSEL 
enabled (and all MIDI channels enabled, too), SW will react on MIDI messages,
also for start and stop. It will start playback, but unsynchronized.

sync ON: NMI SYNC mode! In this mode VESSEL is configured to trigger NMIs on CIA2s
/FLAG input on MIDI start/stop/sync messages. Playback is running in NMI, 
the UI stays visible and functional, except of border sprites. 
When this mode is selected, SW drops back to the editor:

```
``` 
 ^ SW in SYNC MODE (NMI SYNC) ^

To make up for the missing border sprites, a playback status window is 
displayed over the instrument window - showing SID WF registers, the 
posistion in the current pattern, currently playing instruments,
the channel 3 oscilloscope, and the pulswewidth-/filter bars.

The keyboard is checked, and you can move around the cursor, enter notes/
values, etc. This is done during the wait for start and playback as well.
You can mute tracks, and use editor functions in the pattern window.

SW now waits for a MIDI START message. When it is received, synchronized
playback starts, in follow play mode.

```
```

  Have a lot of fun!  =8] 

```

</details>

<details>
<summary>Original SID-Wizard and Vessel port documentation</summary>

``` 
;===============================================================================
;--- SID-WIZARD for VESSEL ---

This is a port of SID Wizard 1.8.7, for the Vessel MIDI interface (https://github.com/anarkiwi/vessel).

Within SID Wizard, select MIDI device VESSEL.  Future versions will increase MIDI performance.

For releases, see https://github.com/anarkiwi/sid-wizard/releases.


;===============================================================================
;--- SID-WIZARD --- A native C64 music editor (tracker) tool
;-------------------------------------------------------------------------------
;by Hermit Software (Mihaly Horvath) - with much help from Soci of Singular Crew
;-------------------------------------------------------------------------------

The complete User Manual can be found in 'manuals' folder. The most recent version is
'SID-Wizard-1.8-UserManual.txt'. You can find older versions in PDF format in the
older SID-Wizard releases like 1.7 , if you need a more verbose documentation.

The latest Japanese translation is found here:
http://csdb.dk/release/?id=126819

Also, don't forget to check out WitchMaster's perfect book about SID-Wizard at CSDb.

You can find all executables in 'application' directory, including a d64 with instruments.
There's a KERNALload version of SID-Maker and SID-Wizard now which can be used with
fastloader cartridges that couldn't work with SID-Wizard, like the Final Cartridge III.
It completely turns off the cartridge fastloader and forces KERNAL loader and saver.
If there's no binary or you want to re-compile all the .prg and .d64 files,
here :


Assemble/compile/install (in Linux):
------------------------------------
 Prerequisites:
  -64tass (V1.53.1515 was used) in system-directory* to compile .asm and .inc source files
  -exomizer packer in system-directory* to compress the compiled binaries
  -c1541 in system-directory* to create .d64 diskimages via program and examples
   (it is part of VICE, while x64 is the emulator executable but not necessary)
  *system directory /usr/local/bin might be a good option for Linux
  -gcc, g++, make (should be in the system-path, part of 'build-essential' .deb package)
  (You can use mingw-gcc toolchain as well if you have M$ OS. On 64bit systems you need
   gcc-multilib and g++-multilib packages to compile SWMconvert and sng2swm. In case
   you want 64bit version, delete the -m32 gcc/g++ modifiers in the Makefile.)

 There is a 'Makefile' present in the 'sources' directory...
 Go to the 'sources' directory in shell, and simply type 'make' to create the 
 binaries into 'application' directory (one level upper in file-tree).
 
 -'make clean' : will purge all the binary/tune files created by 'make'.)
 
 -'make install' : the SWMconvert & sng2swm executables will be copied to /usr/local/bin
  system-resource directory to be executable from anywhere later.
  Also a copy of SID-Wizard, SID-Maker and example tunes & instruments will be
  copied to an '/opt/SID-Wizard' directory, and a desktop/menu entry file
  '/usr/applications/SID-Wizard.desktop' and icon will be created to point to SID-Wizard.
  (Of course 'x64' of VICE-emulator is a prerequisite for this to work.)
 
 -'make uninstall' : typing this in commandline will delete the executable & desktop 
  files that were copied to system-folders by 'make install'. (Instruments & tunes remain)
 
 *To re-compile only 2SID version of SID-Wizard, type 'make 2SID' in command prompt.



;Graphic-tools: sw-header was painted with SPRedit (.ols format) 
;               sw-splash was finalized in HermIRES (.hbm format)
;
;-------------------------------------------------------------------------------
;The PIC assembler source for the MIDI interface should be compiled separately.
;I used 'gpasm' for Linux, the syntax might be compatible with 'mpasm' as well.
;To design the little HerMIDI PCB I used gEDA's PCB Designer...

;-------------------------------------------------------------------------------
;License: You know I'm not into licensing and legal stuff but for the sake of completeness
;let's declare SID-Wizard as a WTF-licensed tool, so you can do WTF you want with it.

; 2018 Hermit Software Hungary  - contact:   by messagebox at hermit.sidrip.com
;===============================================================================
```


</details>
