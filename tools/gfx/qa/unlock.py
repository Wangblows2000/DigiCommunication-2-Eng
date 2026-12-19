#!/usr/bin/env python3
"""Debug unlock: reach later screens from a cold boot (no save needed) with RAM flag writes.

  python3 tools/gfx/qa/unlock.py DEST [--rom ROM] [--out DIR] [--then FILE] [--print]
DEST: title menu game stage coll card mini puchi party friends shop board
Runs tools/gbarun/gbarun on ROM (default build/nyo_en.gba) from a cold boot with an empty save
in DIR (default work/gfx/unlock/run), writes DIR/DEST.st and DIR/DEST.png. --then appends a gbarun
script (taps, shots) after the route. --print only prints the script.

Save layout (EEPROM 8 KiB; mirror in EWRAM, object ptr [0x030011A4] = 0x02002180, data base
[obj+4] = 0x02002198; getters 0x08055B38/74/B0, 0x08055CA4 = bit n of byte base+OFF+(n>>3)):
  base+0x776 / +0x77E / +0x786  three 64-bit stage bitsets (stage select: seen/cleared/EX)
  base+0x7E7..                  menu flags: bit1 Play with Friends + Collection + Continue,
                                bit2 Stage Select (main-menu code 0x08002DDC)
Writes go in at the title screen (before the main menu is built), so a fresh save shows every
menu item and every stage (PKO1.., 商店街1..). Proof: work/gfx/proof/unlock_*.png.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GBARUN = ROOT / "tools" / "gbarun" / "gbarun"

BOOT = """wait 200
mash A 40 20
mash B 12 10
mash A 3 10
tap START 60
mash A 9 50
wait 600
"""
UNLOCK = """w32 0x200290c 0xffff0000
w32 0x2002910 0xffffffff
w32 0x2002914 0xffffffff
w32 0x2002918 0xffffffff
w32 0x200291c 0xffffffff
w32 0x2002920 0xffffffff
w32 0x2002924 0x0000ffff
w32 0x200297c 0xff000000
w32 0x2002980 0xffffffff
"""
D = "hold DOWN 8\nwait 40\n"
MENU = "tap START 90\n"
ROUTES = {
    "title": "",
    "menu": MENU,
    "game": MENU + "tap A 120\n",
    "stage": MENU + "tap A 120\n" + D + "tap A 150\n",
    "friends": MENU + D + "tap A 150\n",
    "coll": MENU + D + D + "tap A 150\n",
    "card": MENU + D + D + "tap A 150\n" + "tap A 150\n",
    "shopcoll": MENU + D + D + "tap A 150\n" + D + "tap A 150\n",
    "mini": MENU + D + D + "tap A 150\n" + D + D + "tap A 150\n",
    "puchi": MENU + D + D + "tap A 150\n" + D + D + "tap A 150\ntap A 150\n",
    "party": MENU + D + D + "tap A 150\n" + D + D + "tap A 150\n" + D + "tap A 150\n",
    # New Game -> opening -> first shop day. A taps (40 frames apart) through the opening; the
    # count differs per build because English lines take more pages (TAPS below).
    "shop": MENU + "tap A 120\n" + "hold UP 8\nwait 40\ntap A 200\n",
    "board": MENU + "tap A 120\n" + "hold UP 8\nwait 40\ntap A 200\n",
}
# Opening A taps: (Japanese ROM, English build). shop = shop floor with name/money HUD;
# board = day-1 card board (1日目 HUD, status labels, card bar). Re-measure if the opening text
# changes (2026-12-19: the "blank shop" on the EN build was this count landing on a fade).
TAPS = {"shop": (101, 108), "board": (112, 120)}


def is_ja(rom):
    """Japanese script = opening text unchanged: compare the ROM's script area (0xD00000..) with
    the original's, so poisoned/test copies of either build get the right tap count."""
    ja = next((ROOT / "rom").glob("*.gba")).read_bytes()[0xD00000:0xD80000]
    return Path(rom).read_bytes()[0xD00000:0xD80000] == ja


def script(dest, then="", rom=""):
    s = BOOT + UNLOCK + ROUTES[dest]
    if dest in TAPS:
        s += f"mash A {TAPS[dest][0 if is_ja(rom) else 1]} 40\nwait 60\n"
    return s + then


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dest", choices=sorted(ROUTES))
    ap.add_argument("--rom", default=str(ROOT / "build" / "nyo_en.gba"))
    ap.add_argument("--out", default=str(ROOT / "work" / "gfx" / "unlock" / "run"))
    ap.add_argument("--then", help="gbarun script appended after the route")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args()
    then = Path(a.then).read_text() if a.then else ""
    s = script(a.dest, then, a.rom)
    out = Path(a.out)
    s += f"shot {a.dest}.png\nsave {a.dest}.st\n"
    if a.print:
        print(s, end="")
        return
    out.mkdir(parents=True, exist_ok=True)
    sav = out / f"{a.dest}.sav"
    sav.unlink(missing_ok=True)
    r = subprocess.run([str(GBARUN), str(Path(a.rom).resolve()), "-s", str(sav.resolve())], input=s,
                       text=True, cwd=out)
    print(f"{a.dest}: {out / (a.dest + '.png')} ({out / (a.dest + '.st')}) rc={r.returncode}")
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
