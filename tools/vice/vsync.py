#!/usr/bin/env python3
"""vsync.py - SID-Wizard-Vessel in VICE: a fake MIDI clock + transport, virtual keys, snapshots, screenshots.

VICE has no Vessel emulation. Entering SYNC MODE still works (it only writes to the user port), but the
MIDI clock NMIs never come. vsync stands in for Vessel and a sequencer, through VICE's remote monitor and in
emulator RAM only (the release build is never touched):

  * the MIDI clock is CIA2 timer A, running all the time like a sequencer that always sends clock:
    24 per quarter note, so 125 BPM = 50 Hz = one player tick per PAL frame at tempo 06
  * Vessel's NMI switch: MIDIC64.setNMI is hooked (vhelper.asm). When SID-Wizard installs VESSELNMI
    (entering sync mode) the timer NMI is enabled, any other vector disables it: the clock only reaches the
    C64 in sync mode, exactly like Vessel's /FLAG pulses
  * NMIReadMIDI is patched to "LDY #$F8 / RTS": every NMI reads as a MIDI clock byte
  * MIDI Start / Stop set NMI_MIDI_START / NMI_MIDI_STOP, as NMIReadMIDI does for $FA / $FC
  * outside sync mode Vessel is connected and idle: the per-frame poll reads 0 bytes

Virtual keys: SID-Wizard scans the keyboard matrix itself, so VICE's keybuf can't reach it. Its "lda $dc01"
reads become "jsr vkeys", which ANDs the real $dc01 with a virtual matrix. The real keyboard keeps working.

Usage:
  vsync.py run [--tune F.swm ...] start VICE (remote monitor on) + SID-Wizard-Vessel; drive 8 gets a tune disk
                                  made from the given .swm files (default: examples/*.swm, club64 first)
  vsync.py setup [--player P]     scripted: player (default extra), load the first tune on the disk,
                                  MIDI device VESSEL, SYNC MODE; saves the snapshot "armed"
  vsync.py snap save|load NAME    VICE snapshot (tools/vice/work/snapshots/); "snap load armed" = ready
  vsync.py clock [BPM|off]        MIDI clock on (default 125 BPM) or off; it runs until you turn it off
  vsync.py start [BPM]            MIDI Start (sync mode must be armed); turns the clock on if it's off
  vsync.py stop                   MIDI Stop (SID-Wizard leaves sync mode); the clock keeps running
  vsync.py bpm BPM                change the clock tempo
  vsync.py key KEY [KEY ...]      tap keys in order, e.g. key f8 | key down down return | key shift+1
                                  names: a-z 0-9 return space del stop home f1-f8 up down left right
                                  shift cbm ctrl larrow uparrow pound + - . , : ; @ * = /
  vsync.py shot FILE.png          screenshot (native 384x272)
  vsync.py status                 sync mode, transport, clock
  vsync.py labels                 regenerate the label file (done automatically when sources change)
  vsync.py mon "CMD" ["CMD" ...]  raw VICE monitor commands
  vsync.py quit                   close VICE
"""
import argparse
import glob
import os
import shutil
import re
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
PRG = os.path.join(REPO, "application", "SID-Wizard-Vessel-1.8.prg")
WORK = os.path.join(HERE, "work")                   # generated files, gitignored
LABELS = os.path.join(WORK, "labels.vice")
SNAPDIR = os.path.join(WORK, "snapshots")
TUNEDISK = os.path.join(WORK, "tunes.d64")
HOST, PORT = "127.0.0.1", 6510
PAL_CLOCK = 985248

HELPER_BIN = os.path.join(HERE, "vhelper.bin")      # see vhelper.asm
HELPER_ADDR = 0xCF80
HELPER_SIG = [0x8E, 0xAD, 0xCF]                     # vkeys: stx savex
VSETNMI = 0xCFB0
VSETNMI_SIG = [0x8D, 0xFA, 0xFF]                    # vsetnmi: sta $fffa
VNMI = 0xCFE0
VMATRIX = 0xCFF0
CLOCK_PATCH = [0xA0, 0xF8, 0x60]                    # LDY #$F8 / RTS

PROMPT = re.compile(rb"\(C:\$([0-9a-f]{4})\) $")
ANY_PROMPT = re.compile(rb"\(C:\$([0-9a-f]{4})\) ")

# keyboard matrix: MATRIX[column][row]; column = $dc00 bit, row = $dc01 bit (as in keyhandler.inc's keyjmp)
MATRIX = [
    ["del", "return", "right", "f7", "f1", "f3", "f5", "down"],
    ["3", "w", "a", "4", "z", "s", "e", "shift"],
    ["5", "r", "d", "6", "c", "f", "t", "x"],
    ["7", "y", "g", "8", "b", "h", "u", "v"],
    ["9", "i", "j", "0", "m", "k", "o", "n"],
    ["+", "p", "l", "-", ".", ":", "@", ","],
    ["pound", "*", ";", "home", "rshift", "=", "uparrow", "/"],
    ["1", "larrow", "ctrl", "2", "space", "cbm", "q", "stop"],
]
KEYPOS = {name: (col, row) for col, names in enumerate(MATRIX) for row, name in enumerate(names)}
ALIASES = {"up": "shift+down", "left": "shift+right", "f2": "shift+f1", "f4": "shift+f3",
           "f6": "shift+f5", "f8": "shift+f7", "ret": "return", "enter": "return", "lshift": "shift",
           "c=": "cbm", "runstop": "stop", "esc": "stop"}

# SID-Wizard's main menu (1SID build), top to bottom
MENU = ["SAVE TUNE", "LOAD TUNE", "SAVE INSTRUMENT", "LOAD INSTRUMENT", "SELECT DRIVE", "SAV.AUT.DIR",
        "FRAMESPEED", "DEF.PATT.LEN", "KILL TUNE&TEMPO", "KILL INST&CHORD", "COLOR", "KEY-LAYOUT",
        "AUTO-INSTR", "AUTOFOLLOW", "CHORD-NOTE", "HIDE RBARS", "MIDIDEV", "MIDICHANNEL", "SYNC MODE"]
PLAYERS = ["normal", "medium", "light", "extra", "bare", "demo"]


def find_tool(name, env):
    """VICE tools: $ENV, then PATH, then the usual install places (macOS app bundles, Linux)."""
    if os.environ.get(env):
        return os.environ[env]
    found = shutil.which(name)
    if found:
        return found
    for pattern in ("/Applications/vice*/bin/" + name, "/Applications/VICE*/bin/" + name,
                    "/Applications/vice*/VICE.app/Contents/Resources/bin/" + name, "/usr/local/bin/" + name):
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[-1]
    sys.exit("vsync: %s not found (put VICE's bin folder on PATH or set %s)" % (name, env))


def make_labels():
    os.makedirs(WORK, exist_ok=True)
    subprocess.run(["64tass", "-C", "-a", "-q", "-D", "SID_AMOUNT=1", "-D", "SWversion='1.8'",
                    "-l", LABELS, "--vice-labels", "-o", os.devnull, "editor.asm"],
                   cwd=os.path.join(REPO, "sources"), check=True, stderr=subprocess.DEVNULL)


def labels_stale():
    if not os.path.exists(LABELS):
        return True
    newest = max(os.path.getmtime(os.path.join(d, f))
                 for d, _, files in os.walk(os.path.join(REPO, "sources")) for f in files)
    return newest > os.path.getmtime(LABELS)


def load_labels():
    if labels_stale():
        make_labels()
    labels = {}
    with open(LABELS) as f:
        for line in f:
            parts = line.split()
            if len(parts) == 3 and parts[0] == "al":
                labels[parts[2].lstrip(".")] = int(parts[1], 16)
    return labels


class Monitor:
    """One remote-monitor session: the emulation pauses while connected, close() resumes it."""

    def __init__(self):
        try:
            self.s = socket.create_connection((HOST, PORT), timeout=5)
        except OSError:
            sys.exit("vsync: no VICE remote monitor on %s:%d (start VICE with `vsync.py run`)" % (HOST, PORT))
        self.cmd("bank ram")    # enters the monitor (VICE prints an extra prompt on entry)
        m = re.search(r"\.;([0-9a-f]{4})", self.cmd("r"))
        self.pc = int(m.group(1), 16) if m else None   # the prompt shows the monitor's address, not the PC

    def cmd(self, line, quiet=0.08):
        """Send one command; read until a prompt ends the output and the line has been quiet for `quiet` s."""
        self.s.sendall((line + "\n").encode())
        buf = b""
        deadline = time.time() + 10
        while time.time() < deadline:
            have_prompt = PROMPT.search(buf) is not None
            self.s.settimeout(quiet if have_prompt else max(0.05, deadline - time.time()))
            try:
                chunk = self.s.recv(65536)
            except socket.timeout:
                if have_prompt:
                    break
                continue
            if not chunk:
                break
            buf += chunk
        if not ANY_PROMPT.search(buf):
            raise RuntimeError("no monitor prompt after %r" % line)
        return ANY_PROMPT.sub(b"", buf).decode(errors="replace")

    def read(self, addr, n, bank="ram"):
        self.cmd("bank %s" % bank)
        out = self.cmd("m %04x %04x" % (addr, addr + n - 1))
        data = []
        for line in out.splitlines():
            m = re.match(r">C:([0-9a-f]{4})\s+((?:[0-9a-f]{2}\s+)+)", line.strip())
            if m:
                data += [int(b, 16) for b in m.group(2).split()]
        return data[:n]

    def write(self, addr, data, bank="ram"):
        self.cmd("bank %s" % bank)
        self.cmd("> %04x %s" % (addr, " ".join("%02x" % b for b in data)))

    def close(self):
        self.cmd("bank ram")     # leave the monitor's bank as we found it
        self.s.sendall(b"x\n")   # resume the emulation
        time.sleep(0.1)
        self.s.close()


def monitor_up():
    with socket.socket() as so:
        return so.connect_ex((HOST, PORT)) == 0


# ------------------------------------------------------------------------------------------- helpers in RAM
def key_sites(mon):
    """Addresses of SID-Wizard's "lda $dc01" keyboard reads that should go through vkeys."""
    sites = []
    for lo, hi in ((0xA000, 0xBFFF), (0xE000, 0xFFFF)):
        out = mon.cmd("hunt %04x %04x ad 01 dc" % (lo, hi))
        sites += [int(a, 16) for a in re.findall(r"^([0-9a-f]{4})", out, re.M)]
    # the startup menu lives in the pattern area and is overwritten once the editor starts: patch its two
    # reads only while the CPU is actually in there
    if mon.pc is not None and 0x2C64 <= mon.pc < 0x6500:
        out = mon.cmd("hunt 2c64 3000 ad 01 dc")
        sites += [int(a, 16) for a in re.findall(r"^([0-9a-f]{4})", out, re.M)]
    return sites


def install(mon, labels):
    """Load vhelper and patch SID-Wizard in RAM (idempotent): virtual keys, Vessel NMI switch, clock read."""
    if mon.read(HELPER_ADDR, 3) != HELPER_SIG or mon.read(VSETNMI, 3) != VSETNMI_SIG:
        mon.cmd("bank ram")
        mon.cmd('bload "%s" 0 %04x' % (HELPER_BIN, HELPER_ADDR))
    vnmi = labels["VESSELNMI"]
    mon.write(VNMI, [vnmi & 0xFF, vnmi >> 8])
    jsr = [0x20, HELPER_ADDR & 0xFF, HELPER_ADDR >> 8]
    mon.cmd("bank ram")
    for addr in key_sites(mon):
        mon.write(addr, jsr)
    setnmi = labels["MIDIC64:setNMI"]
    if mon.read(setnmi, 3) != [0x4C, VSETNMI & 0xFF, VSETNMI >> 8]:
        mon.write(setnmi, [0x4C, VSETNMI & 0xFF, VSETNMI >> 8])           # jmp vsetnmi
        # sync mode may already be on (VESSELNMI installed before the hook): switch the clock NMI to match
        lo, hi = mon.read(0xFFFA, 2)
        mon.write(0xDD0D, [0x81 if (hi << 8 | lo) == vnmi else 0x01], bank="io")
    mon.write(labels["NMIReadMIDI"], CLOCK_PATCH)
    # an idle Vessel: VICE has nothing on the user port, so the per-frame poll in normal mode (MIDIC64.GetData)
    # reads a byte count of $FF and copies 255 bytes every frame: the editor crawls and the header sprites miss
    # the top border. A connected Vessel with nothing to send answers 0: "ldy $dd01" -> "ldy #0 / nop".
    out = mon.cmd("hunt %04x %04x ac 01 dd" % (labels["MIDIC64:GetData"], labels["MIDIC64:GetData:VesselEmpty"]))
    for addr in re.findall(r"^([0-9a-f]{4})", out, re.M):
        mon.write(int(addr, 16), [0xA0, 0x00, 0xEA])


def latch_for(bpm):
    return round(PAL_CLOCK * 60.0 / (24.0 * bpm)) - 1


def bpm_for(latch):
    return PAL_CLOCK * 60.0 / (24.0 * (latch + 1))


def clock_on(mon, bpm):
    latch = latch_for(bpm)
    mon.write(0xDD04, [latch & 0xFF, latch >> 8], bank="io")
    mon.write(0xDD0E, [0x11], bank="io")       # timer A: start, force load, continuous
    return latch


def clock_running(mon):
    return bool(mon.read(0xDD0E, 1, bank="io")[0] & 1)


# ------------------------------------------------------------------------------------------- commands
def cmd_clock(args):
    labels = load_labels()
    mon = Monitor()
    install(mon, labels)
    if args.bpm == "off":
        mon.write(0xDD0E, [0x00], bank="io")
        mon.close()
        print("MIDI clock off")
        return
    bpm = float(args.bpm)
    latch = clock_on(mon, bpm)
    mon.close()
    print("MIDI clock %.1f BPM (%.2f Hz, CIA2 latch %d)" % (bpm, bpm * 24 / 60, latch))


def cmd_start(args):
    labels = load_labels()
    mon = Monitor()
    install(mon, labels)
    if mon.read(labels["VESSELMODE"], 1)[0] == 0:
        mon.close()
        sys.exit("vsync: SID-Wizard is not in sync mode, it would not see MIDI Start (F8 -> SYNC MODE first)")
    msg = "MIDI Start"
    if not clock_running(mon):
        clock_on(mon, args.bpm)
        msg += ", clock on at %.1f BPM" % args.bpm
    mon.write(labels["NMI_MIDI_START"], [1])
    mon.close()
    print(msg)


def cmd_stop(args):
    labels = load_labels()
    mon = Monitor()
    if mon.read(labels["VESSELMODE"], 1)[0] == 0:
        mon.close()
        sys.exit("vsync: SID-Wizard is not in sync mode, MIDI Stop would not reach it")
    mon.write(labels["NMI_MIDI_STOP"], [1])
    mon.close()
    print("MIDI Stop (clock keeps running)")


def cmd_bpm(args):
    labels = load_labels()
    mon = Monitor()
    install(mon, labels)
    latch = latch_for(args.bpm)
    mon.write(0xDD04, [latch & 0xFF, latch >> 8], bank="io")
    running = clock_running(mon)
    mon.close()
    print("clock %.1f BPM (latch %d)%s" % (args.bpm, latch, "" if running else ", clock is off"))


def cmd_status(args):
    labels = load_labels()
    mon = Monitor()
    mode, = mon.read(labels["VESSELMODE"], 1)
    stop, start = mon.read(labels["NMI_MIDI_STOP"], 2)
    lo, hi = mon.read(0xDD04, 2, bank="io")          # reads the counter, not the latch: close enough
    running = clock_running(mon)
    mask_hint = mon.read(0xFFFA, 2) == [labels["VESSELNMI"] & 0xFF, labels["VESSELNMI"] >> 8]
    helpers = mon.read(VSETNMI, 3) == VSETNMI_SIG
    pc = mon.pc
    mon.close()
    clock = ("on" if running else "off")
    state = ("off" if not mode else "playing (started)" if start else "armed, waiting for MIDI Start")
    print("sync mode: %s | clock %s | NMI vector %s | helpers %s | PC $%04x"
          % (state, clock, "VESSELNMI" if mask_hint else "editor", "installed" if helpers else "not yet", pc))


def tap(*keys, hold=200, gap=200):
    cmd_key(argparse.Namespace(keys=list(keys), hold=hold, gap=gap))


def parse_key(spec):
    spec = ALIASES.get(spec.lower(), spec.lower())
    combo = []
    for part in spec.split("+") if spec != "+" else ["+"]:
        part = ALIASES.get(part, part)
        if "+" in part and part != "+":
            combo += parse_key(part)
        elif part in KEYPOS:
            combo.append(KEYPOS[part])
        else:
            sys.exit("vsync: unknown key %r" % part)
    return combo


def matrix_for(combo):
    m = [0xFF] * 8
    for col, row in combo:
        m[col] &= ~(1 << row) & 0xFF
    return m


def cmd_key(args):
    labels = load_labels()
    for i, spec in enumerate(args.keys):
        mon = Monitor()
        install(mon, labels)
        mon.write(VMATRIX, matrix_for(parse_key(spec)))
        mon.close()
        time.sleep(args.hold / 1000.0)
        mon = Monitor()
        mon.write(VMATRIX, [0xFF] * 8)
        mon.close()
        if i + 1 < len(args.keys):
            time.sleep(args.gap / 1000.0)


def cmd_shot(args):
    path = os.path.abspath(args.file)
    mon = Monitor()
    mon.cmd('screenshot "%s" 2' % path)
    mon.close()
    print(path)


def cmd_mon(args):
    mon = Monitor()
    for c in args.commands:
        print(mon.cmd(c), end="")
    mon.close()


def snap(action, name):
    os.makedirs(SNAPDIR, exist_ok=True)
    path = os.path.join(SNAPDIR, name + ".vsf")
    if action == "load" and not os.path.exists(path):
        sys.exit("vsync: no snapshot %s" % path)
    mon = Monitor()
    mon.cmd('%s "%s"' % ("dump" if action == "save" else "undump", path))
    mon.close()
    return path


def cmd_snap(args):
    print(snap(args.action, args.name))


def cmd_labels(args):
    make_labels()
    print(LABELS)


# ------------------------------------------------------------------------------------------- scripted setup
def peek(addr, n=1):
    mon = Monitor()
    data = mon.read(addr, n)
    mon.close()
    return data if n > 1 else data[0]


def cpu_pc():
    mon = Monitor()
    pc = mon.pc
    mon.close()
    return pc


def in_startup_menu():
    """The startup menu's code is $2c64..$6500 (in the pattern area, where no editor code ever runs).
    Not up to $8700: the splash code (~$7178..) and the decruncher would look like the startup menu."""
    return 0x2C64 <= (cpu_pc() or 0) < 0x6500


def wait_until(what, test, timeout=30.0, step=0.5):
    end = time.time() + timeout
    while time.time() < end:
        if test():
            return
        time.sleep(step)
    sys.exit("vsync setup: timed out waiting for %s" % what)


def warp(on):
    mon = Monitor()
    mon.cmd("warp %s" % ("on" if on else "off"))
    mon.close()


def menu_goto(labels, base, item):
    """Move the open menu's cursor to MENU[item] with cursor keys, checking menucurpos."""
    for _ in range(40):
        cur = peek(labels["menu:menucurpos"]) - base
        if cur == item:
            return
        tap("down" if cur < item else "up")
    sys.exit("vsync setup: menu cursor didn't reach %s" % MENU[item])


def open_menu(labels):
    for _ in range(4):
        tap("f8")
        time.sleep(0.6)
        if peek(labels["menumode"]) != 0:
            return
    sys.exit("vsync setup: the menu didn't open")


def cmd_setup(args):
    """Startup menu -> player -> load tune -> MIDI device VESSEL -> SYNC MODE, then snapshot 'armed'."""
    labels = load_labels()
    sel = labels["STARTUPMENU:selection"]

    def shot(name):
        if args.shots:
            os.makedirs(args.shots, exist_ok=True)
            cmd_shot(argparse.Namespace(file=os.path.join(args.shots, name + ".png")))

    wait_until("VICE", monitor_up, 20)
    wait_until("the startup menu", in_startup_menu, 60)
    target = PLAYERS.index(args.player)
    for _ in range(8):
        cur = peek(sel)
        if cur == target:
            break
        tap("down" if cur < target else "up")
    if peek(sel) != target:
        sys.exit("vsync setup: couldn't select the %s player" % args.player)
    time.sleep(1.5)                   # let the selection colour fade settle
    shot("setup-1-startup-menu")
    tap("return")
    wait_until("the editor", lambda: not in_startup_menu(), 20)
    time.sleep(2)
    open_menu(labels)                 # the cursor is on SAVE TUNE when the menu opens for the first time
    base = peek(labels["menu:menucurpos"])
    menu_goto(labels, base, MENU.index("LOAD TUNE"))
    tap("return")
    warp(True); time.sleep(1.5); warp(False)            # directory read
    tap("return")                                        # the first file on the tune disk
    warp(True); time.sleep(3); warp(False)              # load
    wait_until("the tune to load", lambda: peek(labels["menumode"]) == 0, 20)
    time.sleep(1)
    shot("setup-2-tune-loaded")
    open_menu(labels)
    menu_goto(labels, base, MENU.index("MIDIDEV"))
    for _ in range(8):
        if peek(labels["Config:MIDIdev"]) == 1:
            break
        tap("return")
    if peek(labels["Config:MIDIdev"]) != 1:
        sys.exit("vsync setup: couldn't select MIDI device VESSEL")
    shot("setup-3-mididev-vessel")
    menu_goto(labels, base, MENU.index("SYNC MODE"))
    time.sleep(0.5)
    shot("setup-4-menu-sync-mode")
    tap("return")
    wait_until("SYNC MODE", lambda: peek(labels["VESSELMODE"]) == 1, 10)
    time.sleep(1)
    shot("setup-5-armed")
    snap("save", "armed")
    print("armed: tune loaded, MIDI device VESSEL, SYNC MODE on; snapshot 'armed' saved")


# ------------------------------------------------------------------------------------------- VICE
def cmd_quit(args):
    if not monitor_up():
        sys.exit("vsync: no VICE remote monitor running")
    with socket.create_connection((HOST, PORT), timeout=5) as so:
        so.sendall(b"quit\n")
        time.sleep(0.5)
    print("VICE quit")


def make_tunedisk(tunes):
    c1541 = find_tool("c1541", "C1541")
    if os.path.exists(TUNEDISK):
        os.remove(TUNEDISK)
    cmd = [c1541, "-format", "vessel tunes,vs", "d64", TUNEDISK]
    for t in tunes:
        cmd += ["-write", t, os.path.basename(t).lower()]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def cmd_run(args):
    if monitor_up():
        sys.exit("vsync: a VICE with the remote monitor is already running (vsync.py quit first)")
    os.makedirs(WORK, exist_ok=True)
    if args.tune:
        tunes = args.tune
    else:                                  # club64 first: setup loads the first tune (the docs' screenshots)
        tunes = sorted(glob.glob(os.path.join(REPO, "examples", "*.swm")),
                       key=lambda t: (os.path.basename(t) != "club64.swm", t))
    make_tunedisk(tunes)
    cfg = os.path.join(WORK, "vice.rc")
    open(cfg, "a").close()                 # own config: your vicerc stays untouched
    cmd = [find_tool("x64sc", "X64SC"), "-config", cfg, "-remotemonitor", "-autostartprgmode", "1",
           "-8", TUNEDISK, "-autostart", args.prg]
    log = open(os.path.join(WORK, "vice.log"), "w")
    subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    wait_until("VICE's remote monitor", monitor_up, 20, 0.3)
    print("VICE running (remote monitor %s:%d), drive 8: %s" % (HOST, PORT, ", ".join(os.path.basename(t) for t in tunes)))
    print("next: vsync.py setup (or vsync.py snap load armed, if you saved it before)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run"); p.add_argument("--prg", default=PRG)
    p.add_argument("--tune", action="append", help=".swm file for the tune disk (repeat; the first is loaded by setup)")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("setup"); p.add_argument("--player", default="extra", choices=PLAYERS)
    p.add_argument("--shots", help="folder: take a screenshot at each step")
    p.set_defaults(fn=cmd_setup)
    p = sub.add_parser("snap"); p.add_argument("action", choices=["save", "load"]); p.add_argument("name")
    p.set_defaults(fn=cmd_snap)
    p = sub.add_parser("clock"); p.add_argument("bpm", nargs="?", default="125"); p.set_defaults(fn=cmd_clock)
    p = sub.add_parser("start"); p.add_argument("bpm", nargs="?", type=float, default=125.0)
    p.set_defaults(fn=cmd_start)
    p = sub.add_parser("stop"); p.set_defaults(fn=cmd_stop)
    p = sub.add_parser("bpm"); p.add_argument("bpm", type=float); p.set_defaults(fn=cmd_bpm)
    p = sub.add_parser("key"); p.add_argument("keys", nargs="+")
    p.add_argument("--hold", type=int, default=200, help="ms each key is held (default 200; SID-Wizard repeats after 260)")
    p.add_argument("--gap", type=int, default=200, help="ms between keys (default 200)")
    p.set_defaults(fn=cmd_key)
    p = sub.add_parser("shot"); p.add_argument("file"); p.set_defaults(fn=cmd_shot)
    p = sub.add_parser("status"); p.set_defaults(fn=cmd_status)
    p = sub.add_parser("labels"); p.set_defaults(fn=cmd_labels)
    p = sub.add_parser("mon"); p.add_argument("commands", nargs="+"); p.set_defaults(fn=cmd_mon)
    p = sub.add_parser("quit"); p.set_defaults(fn=cmd_quit)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
