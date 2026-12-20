SID-Wizard-Vessel Live @VERSION@
================================

SID-Wizard 1.8.7 on a stock C64, locked to external MIDI clock, for playing live.

Press play on your drum machine, sequencer or DAW, and the C64 comes in on the one and stays in time. While it
plays you can jump around the orderlist, hold a pattern, pick the next place while it loops, and continue: the
jump lands on the pattern end. Mute channels, and keep editing.

Needs a Vessel MIDI interface on the user port (https://github.com/anarkiwi/vessel).

Files
-----
  SID-Wizard-Vessel-1.8.prg              the editor
  SID-Wizard-Vessel-1.8-KERNALload.prg   the same with KERNAL load/save (for cartridges like the FC3)
  SID-Wizard-Vessel-1.8-disk1.d64        editor, SID-Maker, manual, example tunes
  SID-Wizard-Vessel-1.8-disk2.d64        more example tunes
  SID-Wizard-Vessel-instruments.d64      instruments

  LOAD"SW-VESSEL-LIVE",8 and RUN

Playing live
------------
  1. Vessel on the user port, your MIDI gear on Vessel's MIDI in.
  2. Load your tune. It must be single-speed, tempo 06, at most 90 patterns.
  3. F8 menu: MIDIDEV -> VESSEL.
  4. F8 menu: SYNC MODE. SID-Wizard returns to the editor, armed.
  5. Press play on your MIDI gear: SID-Wizard starts with the first clock after MIDI Start.

Keys in sync mode
-----------------
  CRSR down/up   move the playback position in the orderlist; the jump happens at the end of the playing pattern
  F3             hold: loop the playing pattern (oscilloscope green); again to release
  F1             continue: play on from the current position (oscilloscope purple); sends MIDI Start out
  SHIFT 1-3      mute/unmute track 1-3
  F4, MIDI Stop  leave sync mode

Limitations
-----------
  90 patterns (stock: 100), 1SID only, 6 colour themes (stock: 9), no HerMIDI, single-speed tunes only,
  tempo 06 for correct timing, orderlists should line up (all three tracks move together).
  Tested on an original PAL C64.

Credits
-------
  SID-Wizard by Hermit (Mihaly Horvath), with much help from Soci of Singular Crew
  Vessel and the Vessel port of SID-Wizard by anarkiwi
  Sync engine, live controls, status window, graphics by M64 / F4CG

Source, docs, walkthrough and how it works: https://github.com/M64GitHub/sid-wizard-vessel
csdb: https://csdb.dk/release/?id=266755    Homepage: https://m64.io/sw-vessel/
