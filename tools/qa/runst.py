#!/usr/bin/env python3
"""Run a gbarun script from a savestate: shots and states land in OUTDIR.

  python3 tools/qa/runst.py ROM STATE OUTDIR SCRIPT|-   (script lines; '-' = stdin)

Script lines are gbarun commands (tap/mash/hold/wait/shot/save/w8/w16/w32/r32) plus
  win           progress.py --win tick (money goal met)
  bgm           print the current BGM id (u8 [0x03000248], the scene proxy of tour_all.py)
  until T K G M until-test T of tour_all.py (stage/nostage/scene=N/notscene=N), tapping K
                (or waiting, K = -) every G frames, at most M times
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import progress  # noqa: E402
import tour_all  # noqa: E402


def main():
    rom, st, out, script = sys.argv[1:5]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lines = (sys.stdin.read() if script == "-" else Path(script).read_text()).splitlines()
    e = progress.Emu(rom, out / "runst.sav", out)
    e.cmd(f"load {Path(st).resolve()}")
    e.sync()
    for ln in lines:
        w = ln.split()
        if not w:
            continue
        if w[0] == "win":
            e.sync()
            progress.win_tick(e)
        elif w[0] == "bgm":
            e.sync()
            print(f"bgm {tour_all.scene(e):02x}")
        elif w[0] == "until":
            t, k, g, m = w[1], w[2], int(w[3]), int(w[4])
            for i in range(m):
                e.sync()
                if tour_all.met(e, t):
                    break
                e.cmd(f"tap {k} {g}" if k != "-" else f"wait {g}")
            print(f"until {t}: {i} steps, bgm {tour_all.scene(e):02x}")
        elif w[0] == "r32":
            e.sync()
            print(f"{w[1]}: {e.r32(int(w[1], 0)):08x}")
        else:
            e.cmd(ln)
    e.sync()
    sys.exit(e.close())


if __name__ == "__main__":
    main()
