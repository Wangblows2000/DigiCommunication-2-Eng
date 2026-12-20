"""progress.py with --win turned into a loss: the rival (player 1) gets 99,999,999 yen every tick,
so the stage's money goal goes to the rival at the next day end (Defeat banner, loss results).
usage: lose.py story --chapter N --win --then SCRIPT [--out DIR] [--name NAME] (progress.py args)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "qa"))
import progress  # noqa: E402


def lose_tick(e):
    gp = progress.live_player(e, 0x3C)   # stale pointers after a stage corrupt the heap
    if gp:
        e.w32(gp[1] + 0x8C, 99999999)


progress.win_tick = lose_tick

if __name__ == "__main__":
    progress.main()
