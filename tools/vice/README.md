# tools/vice

`vsync.py`: run SID-Wizard-Vessel in VICE with a fake MIDI clock (VICE has no Vessel emulation), plus virtual keys,
snapshots and screenshots. `vhelper.asm` / `vhelper.bin`: the 6502 helpers it loads into emulator RAM.

```sh
tools/vice/vsync.py run --tune my-tune.swm
tools/vice/vsync.py setup
tools/vice/vsync.py start
```

Documentation: [docs/testing-in-vice.md](../../docs/testing-in-vice.md). Rebuild the helper after changing it:
`64tass -C -a -b -o vhelper.bin vhelper.asm`.
