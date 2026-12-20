; vhelper.asm - emulator-side helpers for driving SID-Wizard-Vessel in VICE (never part of the release build).
; vsync.py loads this into free RAM at $cf80 (the gap between the Vessel code and $d000) and patches SID-Wizard
; in emulator RAM only:
;
;  * vkeys:   a virtual keyboard. SID-Wizard's "lda $dc01" keyboard reads become "jsr vkeys" (same 3 bytes).
;             vkeys returns the real $dc01 ANDed with a virtual key matrix (vmatrix), so a script can press keys
;             and the real keyboard keeps working alongside. Rows are wired-AND over all selected columns.
;
;  * vsetnmi: a stand-in for a real Vessel's NMI switch. MIDIC64.setNMI is patched to "jmp vsetnmi". When
;             SID-Wizard installs VESSELNMI (entering sync mode, where it sends Vessel "FD 04 09"), vsetnmi
;             enables the CIA2 timer A NMI: the free-running fake MIDI clock now reaches the C64, like Vessel's
;             /FLAG pulses. Any other vector (leaving sync mode, "FD 04 00") disables it again. The clock itself
;             keeps running all the time, like a sequencer that always sends MIDI clock.
;
; Assemble: 64tass -C -a -b -o vhelper.bin vhelper.asm

        * = $cf80

;------------------------------------------------------------------------------ virtual keyboard
vkeys   stx savex               ; preserve X and Y (shcbget loops with X); flags don't matter,
        lda $dc00               ; every patched site re-tests with cmp/and
        sta colsel              ; selected keyboard columns (0 bit = selected)
        lda #$ff
        sta rows
        ldx #0
-       lsr colsel
        bcs +                   ; column not selected
        lda rows
        and vmatrix,x
        sta rows
+       inx
        cpx #8
        bne -
        lda $dc01               ; the real keyboard
        and rows
        ldx savex
        rts

savex   .byte 0
colsel  .byte 0
rows    .byte 0

;------------------------------------------------------------------------------ Vessel NMI switch
vsetnmi sta $fffa               ; what the original setNMI does
        sty $fffb
        sta $0318
        sty $0319
        cpy vnmi+1              ; VESSELNMI being installed?
        bne voff
        cmp vnmi
        bne voff
        pha
        lda #$81                ; Vessel NMI on: clock pulses (timer A) reach the C64
        sta $dd0d
        pla
        rts
voff    pha
        lda #$01                ; Vessel NMI off: no clock NMIs
        sta $dd0d
        pla
        rts

        * = $cfe0
vnmi    .word 0                 ; address of VESSELNMI, written by vsync.py from the label file

        * = $cff0
vmatrix .fill 8, $ff            ; column 0..7 = $dc00 bit 0..7, a 0 bit = key held; written by vsync.py
