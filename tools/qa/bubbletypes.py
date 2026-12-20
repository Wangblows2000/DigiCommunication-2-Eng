#!/usr/bin/env python3
"""Story bubble size by op 1 argument: for every TEXT, the preceding op 1 (speaker, bubble, face)
and the widest hand-broken Japanese line (half-width cells). Shows which bubble value goes with
which line width, and lists the message ids per bubble value.

  python3 -X utf8 tools/qa/bubbletypes.py [--ids BUBBLE]
"""
import collections
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import codec    # noqa: E402
import script   # noqa: E402

ROM = next((ROOT / "rom").glob("*.gba"))


def cells(line: str) -> int:
    return sum(1 if ord(c) < 0x80 else 2 for c in line)


def messages(rom):
    """Yield (msg id, speaker, bubble, face, japanese) for every TEXT after an op 1."""
    for mcm, (_d, offs) in sorted(script.find_dsc(rom).items()):
        try:
            blob = codec.Record(rom, mcm).payload()
        except Exception:
            continue
        for a, b in zip(offs, offs[1:]):
            try:
                ins = script.parse(blob[a:b])
            except script.ScriptError:
                continue
            last = None
            for pos, op, args, text in ins:
                if op == 1:
                    last = args
                elif op == script.OP_TEXT and last is not None:
                    try:
                        ja = text.rstrip(b"\0").decode("cp932")
                    except UnicodeDecodeError:
                        continue
                    yield f"{mcm:#x}:{a + pos}", last[0], last[1], last[2], ja


def main():
    rom = (ROM).read_bytes()
    want = None
    if "--ids" in sys.argv:
        want = int(sys.argv[sys.argv.index("--ids") + 1])
    stats = collections.defaultdict(collections.Counter)
    for mid, spk, bub, face, ja in messages(rom):
        if want is not None:
            if bub == want:
                print(mid, spk, face, repr(ja))
            continue
        if "\n" in ja:
            stats[bub][max(cells(x) for x in ja.split("\n"))] += 1
    for bub in sorted(stats):
        c = stats[bub]
        print(f"bubble {bub}: n={sum(c.values())} widths {sorted(c.items())}")


if __name__ == "__main__":
    main()
