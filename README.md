# SID-Wizard-Vessel Live

**SID-Wizard on a stock C64, locked to external MIDI clock, made for playing live.**

[Download](#download) · [Walkthrough](docs/live-manual.md) · [Keys](#keys) · [Limitations](#limitations) · [Building](docs/building.md) · [Testing in VICE](#testing-in-vice) · [How it works](docs/how-it-works.md)

![Hold a pattern, move on in the orderlist, continue: the jump lands on the pattern end](docs/images/hold-move-continue.gif)

Press play on your drum machine, sequencer or DAW, and the C64 comes in on the one and stays in time. While it
plays you rearrange the song on the fly: jump around in the orderlist, hold a pattern, pick the next place while
it loops, and let go. The jump always lands on the pattern end, on the beat.

SID-Wizard 1.9 brought a PC version with PC MIDI. This one is made for the stage, on a **stock C64** with a
[Vessel](https://github.com/anarkiwi/vessel) MIDI interface: no laptop in the chain.

It's [SID-Wizard](https://csdb.dk/release/?id=165302) 1.8.7 by Hermit, as ported to Vessel by anarkiwi. On top
of that port, I moved playback from the raster interrupt to an NMI driven by the MIDI clock, reworked the UI
for live use and added the live controls.

## What it does

- **Locked to MIDI clock.** Every MIDI clock is an NMI, and every NMI is one player tick. The C64 follows your
  clock, not its own raster.
- **Starts with the band.** Sync mode waits for MIDI Start, so everything begins together. MIDI Stop drops back
  to the editor.
- **Rearrange while it plays.** Cursor up/down moves the playback position in the orderlist. The playing pattern
  finishes first, then playback continues from the new position.
- **Hold and continue.** F3 loops the playing pattern; meanwhile move wherever you want; F1 lets go, and the jump
  happens at the pattern end.
- **Mute** tracks with SHIFT 1-3, and keep editing: the editor stays live.
- **Status window** with waveforms, instruments, previous and current patterns, the next orderlist entries,
  pulse and filter meters and the channel 3 oscilloscope.

| | |
|---|---|
| ![Armed, waiting for MIDI Start](docs/images/05-armed.png) | ![F3: hold](docs/images/09-hold.png) |
| Armed: the status window replaces the instrument editor | F3 hold: the oscilloscope turns green |

[Feature demonstration on YouTube](http://www.youtube.com/watch?v=GRh49hOucJw) (2023).

## Playing live

1. Vessel on the user port, your MIDI gear on Vessel's MIDI in.
2. Load SID-Wizard-Vessel (`LOAD"SW-VESSEL-LIVE",8`, `RUN`), then your tune: single-speed, **tempo 06**, at most
   90 patterns.
3. F8 menu: **MIDIDEV** → **VESSEL**.
4. F8 menu: **SYNC MODE**. SID-Wizard returns to the editor, armed.
5. Press play on your MIDI gear. SID-Wizard starts on the first clock after MIDI Start.

The full walkthrough with screenshots of every step: **[docs/live-manual.md](docs/live-manual.md)**.

## Keys

| Key | in sync mode |
|---|---|
| Cursor down / up | move the playback position forward / back in the orderlist; the jump happens at the end of the playing pattern |
| F3 | hold: loop the playing pattern (oscilloscope green); again to release |
| F1 | continue: play on from the current position (oscilloscope purple); also sends MIDI Start out |
| SHIFT + 1-3 | mute / unmute track 1-3 |
| F4 or MIDI Stop | leave sync mode |

You can move to a virtual position -1: the next pattern played is then the song start. Follow play is always on.

## Limitations

To make room for the sync code, some of SID-Wizard's limits had to come down:

| | SID-Wizard 1.8 | this version | why |
|---|---|---|---|
| Patterns | 100 | **90** | the sync code (2.4 KB at `$C36B–$CCFE`) lives where patterns 91-100 were |
| SID chips | 1, 2 or 3 | **1** | the 2SID and 3SID editors no longer fit (their code area is 32 / 28 bytes too big) |
| Colour themes | 9 | **6** | four themes made room for the VESSEL theme |
| HerMIDI | yes | no | already off in anarkiwi's Vessel port |
| Instruments, subtunes | 36, 8 | 36, 8 | unchanged |

- **Single-speed tunes only:** sync plays one tick per clock with the single-speed player.
- **Tempo 06** for correct timing ([why](docs/how-it-works.md#why-tempo-06)).
- **Orderlists should line up:** cursor up/down moves all three tracks together.
- **MIDI notes are ignored in sync mode:** Vessel only forwards clock, start and stop.
- **Tested on an original PAL C64.** 2SID/3SID are not built and untested.
- **Select MIDI device VESSEL only with a Vessel connected.** Without one (the menu shows `MIDIDEV! VESSEL`),
  the editor slows down and the sprites in the top border disappear: the MIDI poll reads the empty user port as
  255 bytes every frame. In VICE, [`tools/vice`](tools/vice) takes care of it.
- Hermit's manual still says 100 patterns.

## Download

The programs and disks are on [csdb](https://csdb.dk/release/?id=266755), on
[m64.io](https://m64.io/sw-vessel/), on the [releases page](https://github.com/M64GitHub/sid-wizard-vessel/releases)
(tags `sw-live-X.Y.Z`) and in [`application/`](application):

| file | |
|---|---|
| `SID-Wizard-Vessel-1.8.prg` | the editor |
| `SID-Wizard-Vessel-1.8-KERNALload.prg` | the same with KERNAL load/save, for fastloader cartridges like the Final Cartridge III |
| `SID-Wizard-Vessel-1.8-disk1.d64` | editor, SID-Maker, manual, example tunes |
| `SID-Wizard-Vessel-1.8-disk2.d64` | more example tunes |
| `SID-Wizard-Vessel-instruments.d64` | instruments |

## Building

64tass, c1541 from VICE, and **exomizer 2.0.7 – 2.0.9** (newer ones break the splash; `tools/build-exomizer.sh`
builds 2.0.9). Then:

```sh
cd sources && make
```

The build is byte-identical to the committed binaries, and a GitHub workflow checks that on every push. Details,
including why exactly that exomizer: [docs/building.md](docs/building.md).

## Testing in VICE

VICE has no Vessel emulation, so [`tools/vice/vsync.py`](tools/vice) plays Vessel and a sequencer: a MIDI clock
with Start and Stop, through VICE's remote monitor, in emulator RAM only.

```sh
tools/vice/vsync.py run                       # VICE + SID-Wizard-Vessel; drive 8: the example tunes (or --tune my.swm)
tools/vice/vsync.py setup                     # player, load the tune, MIDI device VESSEL, SYNC MODE
tools/vice/vsync.py start                     # MIDI Start, clock at 125 BPM
```

Then play live with your keyboard in the VICE window. More commands (tempo, stop, snapshots, scripted keys,
screenshots): [docs/testing-in-vice.md](docs/testing-in-vice.md).

## How it works

In sync mode the raster interrupt is off. Vessel pulses CIA2's /FLAG line for every MIDI realtime message, each
pulse is an NMI, and every MIDI clock runs one tick of SID-Wizard's untouched player. The editor keeps running in
a new main loop. Orderlist moves only change the player's position bytes, which it reads at the pattern end; hold
uses SID-Wizard's own self-modifying pattern loop.

The Vessel README lists this fork as a supported app: *"the M64 fork uses Vessel's NMI-on-MIDI-clock for tighter
sync"*; the protocol is documented there in
[test/sidwizard/PROTOCOL.md](https://github.com/anarkiwi/vessel/blob/main/test/sidwizard/PROTOCOL.md).

The whole story, with code: [docs/how-it-works.md](docs/how-it-works.md).

## Credits

- **SID-Wizard** by Hermit (Mihaly Horvath), with much help from Soci of Singular Crew
- **Vessel** interface and the Vessel port of SID-Wizard by anarkiwi
- **Sync engine, live controls, status window, header and splash** by M64 / F4CG

---

<details>
<summary>History</summary>

My work started from anarkiwi's Vessel port of SID-Wizard 1.8.7,
[anarkiwi/sid-wizard@a2f057d](https://github.com/anarkiwi/sid-wizard/commit/a2f057d) (May 2021). The 2021
history is in my earlier fork, [M64GitHub/sid-wizard](https://github.com/M64GitHub/sid-wizard) (branch
`m64/sid-wizard-vessel`).

- **Jul 2021:** fork; VESSEL colour theme; SYNC MODE in the menu; first sync-in by polling
- **Aug 2021:** first fully working NMI sync, with sound
- **Sep 2021:** the status window moves into the editor; 1.0.0 NMI SYNC
- **Oct 2021:** wait for MIDI Start, so all devices begin together
- **Apr 2023:** this repo; the live version: orderlist moves, F3 hold, F1 continue, a "V for Vessel" in the
  logo sprite
- **Dec 2026:** sw-live-1.1.0: reproducible build, 1SID-only build, new header sprites, docs, testing in VICE;
  sw-live-1.1.1: the splash, hand-pixelled by M64

![The first sync display, 2021](manuals/VESSELSYNC-DISPLAY.png)

*The first sync display from 2021, a full screen of status. It later moved into the editor as the status
window.*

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
