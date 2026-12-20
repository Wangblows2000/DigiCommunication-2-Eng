"""progress.py with --win turned into a loss: the rival (player 1) gets 99,999,999 yen every tick,
so the stage's money goal goes to the rival at the next day end (Defeat banner, loss results).
usage: lose.py story --chapter N --win --then SCRIPT [--out DIR] [--name NAME] (progress.py args)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "qa"))
import progress  # noqa: E402


def lose_tick(e):
    g = e.r32(0x03001150)
    if 0x02000000 <= g < 0x02040000:
        p = e.r32(g + 0x3C)
        if 0x02000000 <= p < 0x02040000:
            e.w32(p + 0x8C, 99999999)


progress.win_tick = lose_tick

if __name__ == "__main__":
    progress.main()
