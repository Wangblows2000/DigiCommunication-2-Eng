"""Run a gbarun script from a savestate: load STATE, then the script lines (';' separates lines;
`shotN` shorthand = shot OUT/<prefix>_<n>.png). Shots and saves are relative to --out.
usage: st.py STATE "tap RIGHT 30; shot a.png; save a.st" [--rom R] [--out DIR]"""
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GBARUN = ROOT / "tools" / "gbarun" / "gbarun"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("state")
    ap.add_argument("script")
    ap.add_argument("--rom", default=str(ROOT / "build" / "nyo_en.gba"))
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sav = out / "_st.sav"
    lines = [f"load {Path(a.state).resolve()}"]
    for s in a.script.replace(";", "\n").splitlines():
        s = s.strip()
        if s:
            lines.append(s)
    p = subprocess.run([str(GBARUN), str(Path(a.rom).resolve()), "-s", str(sav.resolve())],
                       input="\n".join(lines) + "\n", text=True, cwd=out, capture_output=True)
    print(p.stdout[-2000:], p.stderr[-2000:], "rc", p.returncode)


if __name__ == "__main__":
    main()
