#!/usr/bin/env python3
"""One-command screen tour: cold boots, visits a representative list of screens and saves
numbered PNG shots (NN_label.png) to OUTDIR.

  python3 tools/qa/tour_all.py OUTDIR [--rom ROM] [--jobs 4] [--only seg,seg] [--list]

Every segment starts from its own cold boot (fresh save; progress.py writes for warps) and runs
in parallel. Waits that depend on text length (opening, story chapters, stage start, results)
poll RAM instead of counting taps:
  name entry  heap scene object 0x02006268 holds the name-entry update fn 0x080478D9
  in a stage  game object [0x03001150] -> player [game+0x38] is an EWRAM pointer
Then OUTDIR/sheet*.png (sheet.py, if the skill is found) for a quick look.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
from argparse import Namespace
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import progress  # noqa: E402

ROOT = progress.ROOT
D = "hold DOWN 8\nwait 40\n"
R = "hold RIGHT 8\nwait 40\n"
NAME_SCENE = (0x02006268, 0x080478D9)


def in_stage(e) -> bool:
    g = e.r32(0x03001150)
    if not 0x02000000 <= g < 0x02040000:
        return False
    p = e.r32(g + 0x38)
    return 0x02000000 <= p < 0x02040000


# Segment = (name, progress dest or None for a fresh-save opening, progress options, steps).
# Steps: gbarun lines; ("shot", label); ("until", test, keys, gap, max); ("win",) applies --win.
SEGMENTS = [
    ("opening", None, {}, [
        "wait 300", ("shot", "first_dialogue"),
        ("until", "name", "A", 40, 200), "wait 60",
        "tap B 20", "tap B 20", "tap B 20", "tap B 20", "tap B 20", "tap B 20",
        D + D + "tap A 30",                         # K
        "hold UP 8\nwait 30\nhold UP 8\nwait 30\n" + R * 5 + "tap A 30",  # a
        D + R * 3 + "tap A 30",                     # i
        ("shot", "name_entry_kai"),
        "tap START 40", "tap A 60", "mash A 4 50", ("shot", "name_in_dialogue"),
    ]),
    ("title", "title", {}, [
        ("shot", "title"), "tap START 90", ("shot", "main_menu"), "tap A 120", ("shot", "play_games_menu"),
    ]),
    ("board", "story", {"chapter": 6}, [
        ("until", "stage", "A", 90, 160), "wait 240", ("shot", "board_hud"),
        "tap SEL 60", ("shot", "goal_banner"), "tap A 30", "wait 30", ("shot", "detail_window"),
        "tap RIGHT 30", ("shot", "detail_window_p2"), "tap B 30", "tap B 30",
        "tap A 120", ("shot", "board_after_a"),
    ]),
    ("results", "story", {"chapter": 6, "win": True}, [
        ("until", "stage", "A", 90, 160), "wait 120",
        ("until", "nostage", "A", 90, 200), ("shot", "stage_end"),
        "tap A 90", ("shot", "victory"), "tap A 90", "tap A 90", ("shot", "results_1"),
        "tap A 90", "tap A 90", ("shot", "results_2"), "tap A 90", "tap A 90", ("shot", "results_3"),
    ]),
    ("deck", "deck", {"cards": 5, "deckrow": ""}, [
        ("shot", "deck_editor"), "tap R 60", ("shot", "card_window"), "tap RIGHT 40",
        ("shot", "card_window_p2"), "tap B 60",
        "tap DOWN 30\ntap DOWN 30\ntap DOWN 30\ntap DOWN 30\ntap RIGHT 30", "tap R 60",
        ("shot", "card_window_helper"),
    ]),
    ("profile", "profile", {"friend": True}, [
        ("shot", "profile_menu"), D + "tap A 150", ("shot", "view_cards"), "tap A 150",
        ("shot", "profile_card"),
    ]),
    ("ranking", "profile", {}, [
        D + D + "tap A 150", ("shot", "manager_ranking"), D, ("shot", "manager_ranking_2"),
    ]),
    ("cards", "cards", {}, [
        "wait 240", ("shot", "cards_shop_menu"),
    ]),
    ("mini", "mini", {}, [
        ("shot", "minigames_menu"), "tap A 150", ("shot", "petit_games_menu"),
    ]),
    ("game0", "mini", {}, [
        "tap A 150", "tap A 200", ("shot", "petit0_start"), "tap A 120", "tap A 120", "tap A 120",
        ("shot", "petit0_play"), "wait 3600", ("shot", "petit0_later"), "wait 3600",
        ("shot", "petit0_end"), "tap A 120", ("shot", "petit0_after"),
    ]),
    ("game1", "mini", {}, [
        "tap A 150", D + "tap A 200", ("shot", "petit1_start"), "tap A 120", "tap A 120",
        "tap A 120", ("shot", "petit1_play"), "wait 3600", ("shot", "petit1_later"), "wait 3600",
        ("shot", "petit1_end"), "tap A 120", ("shot", "petit1_after"),
    ]),
    ("game2", "mini", {}, [
        "tap A 150", D + D + "tap A 200", ("shot", "petit2_start"), "tap A 120", "tap A 120",
        "tap A 120", ("shot", "petit2_play"), "wait 3600", ("shot", "petit2_later"), "wait 3600",
        ("shot", "petit2_end"), "tap A 120", ("shot", "petit2_after"),
    ]),
    ("fukuwarai", "mini", {}, [
        D + "tap A 150", ("shot", "party_games_menu"), "tap A 150", ("shot", "fukuwarai_menu"),
        "tap A 150", ("shot", "fukuwarai_1"), "tap A 150", ("shot", "fukuwarai_2"),
    ]),
    ("album", "memories", {"cg": True}, [
        ("shot", "memories_menu"), D + "tap A 150", ("shot", "album"), "tap A 150", ("shot", "album_cg"),
    ]),
    ("sound", "memories", {}, [
        D + D + "tap A 150", ("shot", "sound_test"), "tap A 90", ("shot", "sound_test_play"),
    ]),
    ("stage", "stage", {"stages": True}, [
        ("shot", "stage_select"), "tap RIGHT 60", ("shot", "stage_select_2"),
        "tap DOWN 60", ("shot", "stage_select_3"),
    ]),
    ("credits", "story", {"chapter": 35, "win": True}, [
        ("until", "stage", "A", 90, 200), "wait 120",
        ("until", "nostage", "A", 90, 200),
        "mash A 60 90", ("shot", "ending_1"), "wait 1800", ("shot", "credits_1"),
        "wait 1800", ("shot", "credits_2"), "wait 1800", ("shot", "credits_3"),
    ]),
]


def numbered():
    """(segment, label) -> NN, in SEGMENTS order."""
    out, n = {}, 0
    for name, _, _, steps in SEGMENTS:
        for s in steps:
            if isinstance(s, tuple) and s[0] == "shot":
                n += 1
                out[(name, s[1])] = n
    return out


def run_segment(seg, rom, outdir: Path, nums, log):
    name, dest, opts, steps = seg
    work = outdir / "_seg" / name
    work.mkdir(parents=True, exist_ok=True)
    sav = work / "t.sav"
    sav.unlink(missing_ok=True)
    e = progress.Emu(rom, sav, outdir)
    a = Namespace(dest=dest or "title", stages=False, chapter=None, cards=None, cardrow=None,
                  deckrow=None, cg=False, friend=False, win=False)
    for k, v in opts.items():
        setattr(a, k, v)
    if dest:
        e.cmd(progress.BOOT)
        e.sync()
        progress.writes(e, a)
        for line in progress.ROUTES[dest].splitlines():
            e.cmd(line)
            if a.win:
                e.sync()
                progress.win_tick(e)
        e.sync()
    msgs = []
    for s in steps:
        if isinstance(s, str):
            for line in s.splitlines():
                e.cmd(line)
                if a.win:
                    e.sync()
                    progress.win_tick(e)
            continue
        if s[0] == "shot":
            e.cmd(f"shot {nums[(name, s[1])]:02d}_{s[1]}.png")
            e.sync()
        elif s[0] == "until":
            _, test, keys, gap, mx = s
            for i in range(mx):
                e.sync()
                if a.win:
                    progress.win_tick(e)
                if test == "name" and e.r32(NAME_SCENE[0]) == NAME_SCENE[1]:
                    break
                if test == "stage" and in_stage(e):
                    break
                if test == "nostage" and not in_stage(e):
                    break
                e.cmd(f"tap {keys} {gap}")
            else:
                msgs.append(f"{name}: until {test} not met after {mx} taps")
    e.cmd(f"save _seg/{name}/end.st")
    e.sync()
    rc = e.close()
    log.append((name, rc, msgs))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("outdir", nargs="?", default=str(ROOT / "work" / "qa" / "tour"))
    ap.add_argument("--rom", default=str(ROOT / "build" / "nyo_en.gba"))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", help="comma list of segment names")
    ap.add_argument("--list", action="store_true", help="print the numbered shot list")
    a = ap.parse_args()
    nums = numbered()
    if a.list:
        for (seg, label), n in sorted(nums.items(), key=lambda kv: kv[1]):
            print(f"{n:02d} {seg:10s} {label}")
        return 0
    outdir = Path(a.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    segs = [s for s in SEGMENTS if not a.only or s[0] in a.only.split(",")]
    log, sem = [], threading.Semaphore(a.jobs)

    def job(s):
        with sem:
            try:
                run_segment(s, a.rom, outdir, nums, log)
            except SystemExit as ex:
                log.append((s[0], 1, [f"{s[0]}: {ex}"]))

    ts = [threading.Thread(target=job, args=(s,)) for s in segs]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    bad = 0
    for name, rc, msgs in sorted(log):
        print(f"{name}: rc={rc}" + "".join("\n  " + m for m in msgs))
        bad += rc != 0 or bool(msgs)
    missing = [f"{n:02d}_{l}.png" for (seg, l), n in nums.items()
               if (not a.only or seg in a.only.split(",")) and not (outdir / f"{n:02d}_{l}.png").exists()]
    for m in missing:
        print("missing", m)
    skill = os.environ.get("TRANSLATE_SKILL") or next(
        (str(p) for p in Path.home().glob(".claude/plugins/*/*/translate-retro-game/skills/translate-retro-game")), "")
    sheet = Path(skill) / "scripts" / "sheet.py"
    shots = sorted(str(p) for p in outdir.glob("[0-9][0-9]_*.png"))
    if sheet.exists() and shots:
        subprocess.run([sys.executable, str(sheet), *shots, "--cols", "4", "--max", "16", "--div", "1",
                        "--out", str(outdir / "sheet.png")])
    return 1 if bad or missing else 0


if __name__ == "__main__":
    sys.exit(main())
