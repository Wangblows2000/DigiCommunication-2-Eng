#!/usr/bin/env python3
"""Debug warp / save-progress tool: reach any story chapter, stage result, deck edit, friend card or
CG from a cold boot (empty save, no playthrough), by writing the save mirror in EWRAM.

  python3 tools/qa/progress.py DEST [options] [--then SCRIPT] [--out DIR] [--rom ROM]

DEST (route after the writes; every route ends with DIR/<name>.png + DIR/<name>.st):
  title      title screen with the writes done (state to build your own route from)
  menu       main menu                          game    Play Games menu (cursor on Continue)
  story      Continue -> story chapter --chapter N (1..40, see CHAPTERS)
  stage      Stage Select
  coll       Collection menu                    cards   Collection > Cards & Shop
  deck       Cards & Shop > Build Battle Deck > Deck A > Edit (card list, needs --cards)
  profile    Collection > Profile Cards          memories  Collection > Memories (CG gallery)
  mini       Collection > Minigames
Options:
  --chapter N   story position (save +0x0C); also clears the tutorial flag (+0x7E7 bit 16)
  --stages      all stage bits seen/cleared/EX (+0x776/+0x77E/+0x786) and every menu item
  --cards N     one more of each card of CARD_SETS[N] (0: ids 0-25, 1: 26-31, 2: 32-38, 3: 39-45,
                4: 46-52, 5: all) in the card box (save +0xB3, a nibble per card id; ids 0-52,
                37 and 43 unused)
  --deckrow HEX deck A counts (27 bytes, nibble per card; "" = empty deck)
  --friend      friend card in slot 0 ("Mika", Gamers, 12W 3L) next to your own ("Kai")
  --cg          every Memories/CG bit (+0x78E, 64 bits)
  --win         in a story stage: set your money to 99,999,999 every 30 frames so the stage's
                money goal is met at the next day end (natural win: victory bonus list, results)
  --then FILE   gbarun commands after the route (tap/mash/shot/save/w8...); `win` lines in it
                re-apply --win

Save mirror (EEPROM 8 KiB, 2 slots; mirror object [0x030011A4], data base [obj+4] = 0x02002198):
  +0x00C u8 story position (Continue plays the story from here; 1..40, table 0x0809572C)
  +0x00D u8 prologue step (when +0x7E7 bit 16 is set: Continue runs the prologue/tutorial)
  +0x00E u8 deck in use (0..4)
  +0x011 + 27*i  card counts, 54 nibbles: rows 0-4 = decks A-E, row 5 = ?, row 6 = card box
                 (owned cards; new cards are added here by 0x0800CAxx with a "new" bit +0x7A1)
  +0x0CF + 17*i  deck names (empty = default)      +0x180 + 17*i  shop names
  +0x776/+0x77E/+0x786  stage bitsets seen/cleared/EX; +0x78E CG bitset; +0x7A1 new-card bits
  +0x7E7 bitset: bit 1 Friends/Collection/Continue, 2 Stage Select, 9 ?, 16 prologue mode
  +0x844 own profile card (0x4C bytes: u32 id, name[17], +0x15/+0x16 store), +0x890 + 0x4C*i
         friend cards 0..9 (valid when name[0] != 0)
In a stage: game object [0x03001150]; player i = [game+0x38+4i], money = [player+0x8C] (yen);
day = s16 [game+0x4C]; mission = [game+0x48] (+4 decided, +6 draw, +8 winner, +0x14 goal).
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GBARUN = ROOT / "tools" / "gbarun" / "gbarun"
BASE = 0x02002198

# story position -> arc (table 0x0809572C: entry[0]-2 indexes the arc titles at 0x95F80)
CHAPTERS = {1: "Prologue", 6: "PKO's Challenge", 11: "The BGG Gang Plot", 16: "Maneki Neko Street",
            21: "Dejiko vs. Fake Dejiko", 26: "Leave It to Piyoko!", 31: "Final Episode",
            32: "Final Episode", 33: "Dejiko in Wonderland", 34: "Final Episode",
            35: "Final Episode", 36: "PKO's Challenge"}

# card box of a new game (= the starter deck, the same in decks A-E)
STARTER = bytes.fromhex("707717000000000400000211200000000000000000000000000000")
# --cards N adds one of each card in set N (5: every card). Ids 37 and 43 are not cards (card
# record table 0xAB1E4C has empty slots 37/43): owning one leaves the deck editor black (Japanese
# ROM too), so the sets skip them. A single extra card does not open the editor (it backs out);
# five or more do. Id 34 (manager card "TV Ad"): R on it in the editor freezes the game, Japanese
# ROM too (forged save; never seen in play), so set 5 leaves it out.
VALID = [i for i in range(53) if i not in (34, 37, 43)]
CARD_SETS = [range(0, 26), range(26, 32), [32, 33, 34, 35, 36, 38], [39, 40, 41, 42, 44, 45],
             range(46, 53), VALID]

BOOT = """wait 200
mash A 40 20
mash B 12 10
mash A 3 10
tap START 60
mash A 9 50
wait 600
"""
D = "hold DOWN 8\nwait 40\n"
MENU = "tap START 90\n"
COLL = MENU + D + D + "tap A 150\nwait 60\n"
ROUTES = {
    "title": "",
    "menu": MENU,
    "game": MENU + "tap A 120\n",
    "story": MENU + "tap A 120\ntap A 200\n",
    "stage": MENU + "tap A 120\n" + D + "tap A 150\n",
    "coll": COLL,
    "profile": COLL + "tap A 150\n",
    "cards": COLL + D + "tap A 150\n",
    # Deck A, cell Edit (RIGHT, DOWN); the cells are Name/Copy over Use/Edit. Wait for the Cards &
    # Shop bubble first: an A while it types was sometimes eaten, and the old DOWN then hit "Use
    # This Deck" (save + back out to the title).
    "deck": COLL + D + "tap A 150\nwait 240\ntap A 150\nwait 60\ntap A 120\nwait 60\ntap RIGHT 40\n"
            "wait 30\ntap DOWN 40\nwait 30\ntap A 20\nwait 400\n",
    "mini": COLL + D + D + "tap A 150\n",
    "memories": COLL + D + D + D + "tap A 150\n",
}


class Emu:
    def __init__(self, rom, sav, cwd):
        self.p = subprocess.Popen([str(GBARUN), str(Path(rom).resolve()), "-s", str(Path(sav).resolve())],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=cwd)
        self.n = 0

    def cmd(self, s):
        for line in s.splitlines():
            if line.strip():
                self.p.stdin.write(line.strip() + "\n")
        self.p.stdin.flush()

    def sync(self):
        self.n += 1
        self.cmd(f"echo SYNC {self.n}")
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise SystemExit("gbarun exited")
            if line.startswith(f"SYNC {self.n}"):
                return

    def r32(self, a):
        self.cmd(f"r32 {a:#x}")
        line = self.p.stdout.readline()
        return int(line.split(":")[1], 16)

    def w8(self, a, v):
        self.cmd(f"w8 {a:#x} {v & 0xFF:#x}")

    def w32(self, a, v):
        self.cmd(f"w32 {a:#x} {v & 0xFFFFFFFF:#x}")

    def wbytes(self, a, b):
        for i, v in enumerate(b):
            self.w8(a + i, v)

    def close(self):
        self.p.stdin.close()
        return self.p.wait()


PLAYER_CHUNK = 0x1C0   # heap chunk size of a live player object (header [p-4] & ~3)


def live_chunk(e, a, size=None) -> bool:
    """a is the data pointer of an allocated heap chunk (game allocator, dlmalloc-like: header
    [a-8] prev size, [a-4] size | prev-in-use; in-use = next chunk's bit 0), of `size` if given."""
    if not 0x02000008 <= a < 0x02040000:
        return False
    sz = e.r32(a - 4) & ~3
    if sz < 16 or sz > 0x20000 or (size is not None and sz != size):
        return False
    nx = a - 8 + sz
    return 0x02000000 <= nx < 0x02040000 and e.r32(nx + 4) & 1 == 1


def live_player(e, off):
    """(game, player) for player slot off (0x38 you, 0x3C rival), or None when stale.
    [0x03001150] and [game+off] stay set after a stage ends (shop, next chapter's story), and the
    player chunk gets freed and reused: writing money there corrupted the heap (engine12: the
    "chapter 24 crash" after `win` ticks in the story was this, not the build)."""
    g = e.r32(0x03001150)
    if not live_chunk(e, g):
        return None
    p = e.r32(g + off)
    if not live_chunk(e, p, PLAYER_CHUNK):
        return None
    return g, p


def win_tick(e):
    """Money goal met: player 0 money = 99,999,999 (only with a live player object, else no-op)."""
    gp = live_player(e, 0x38)
    if not gp:
        return
    g, p = gp
    e.w32(p + 0x8C, 99999999)
    # "earn more than the rival in N days" (goal vtable 0x08FBC094, final episode):
    # decided only once day [game+0x4C] (s16) reaches N = [mission+0x14]
    m = e.r32(g + 0x48)
    if live_chunk(e, m) and e.r32(m + 0x10) == 0x08FBC094:
        n = e.r32(m + 0x14)
        if 0 < n < 100 and (e.r32(g + 0x4C) & 0xFFFF) < n:
            e.cmd(f"w16 {g + 0x4C:#x} {n}")


def writes(e, a):
    if a.stages or a.dest in ("stage", "coll", "profile", "cards", "deck", "mini", "memories", "story", "game"):
        # every menu flag (as tools/gfx/qa/unlock.py) except bit 16, the prologue mode
        e.wbytes(BASE + 0x7E7, b"\xff\xff\xfe\xff\xff")
    if a.stages:
        for off in (0x776, 0x77E, 0x786):
            e.wbytes(BASE + off, b"\xff" * 8)
    if a.chapter is not None:
        e.w8(BASE + 0x0C, a.chapter)
        e.w8(BASE + 0x0D, 0)
    if a.cards is not None:
        row = bytearray(STARTER)
        for i in CARD_SETS[a.cards]:
            sh = 4 * (i & 1)
            old = (row[i >> 1] >> sh) & 15
            row[i >> 1] = (row[i >> 1] & ~(15 << sh) & 0xFF) | (min(15, old + 1) << sh)
        e.wbytes(BASE + 0x11 + 27 * 6, bytes(row))
    if a.cardrow:
        e.wbytes(BASE + 0x11 + 27 * 6, bytes.fromhex(a.cardrow))
    if a.deckrow is not None:
        e.wbytes(BASE + 0x11, bytes.fromhex(a.deckrow.ljust(54, "0")))
    if a.cg:
        e.wbytes(BASE + 0x78E, b"\xff" * 8)
    if a.friend:
        own = BASE + 0x844
        card = bytearray(0x4C)
        card[0:4] = (0x1234ABCD).to_bytes(4, "little")
        card[4:8] = b"Mika"
        for i in range(0x15, 0x4C):     # copy store/stat fields of the own card
            card[i] = 0
        e.wbytes(BASE + 0x890, bytes(card))
        e.sync()
        # store bytes from the own card so the friend card has a valid store name
        own15 = e.r32(own + 0x14)
        e.w8(BASE + 0x890 + 0x15, (own15 >> 8) & 0xFF)
        e.w8(BASE + 0x890 + 0x16, (own15 >> 16) & 0xFF)
    e.sync()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dest", choices=sorted(ROUTES))
    ap.add_argument("--rom", default=str(ROOT / "build" / "nyo_en.gba"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "progress"))
    ap.add_argument("--name", help="output base name (default DEST)")
    ap.add_argument("--chapter", type=int)
    ap.add_argument("--stages", action="store_true")
    ap.add_argument("--cards", type=int)
    ap.add_argument("--cardrow", help="card box row as 27 hex bytes (nibble per card)")
    ap.add_argument("--deckrow", help="deck A as 27 hex bytes (\"\" = empty deck: the editor's "
                    "cursor then reaches every owned card; with a full deck it skips the grey ones)")
    ap.add_argument("--friend", action="store_true")
    ap.add_argument("--cg", action="store_true")
    ap.add_argument("--win", action="store_true")
    ap.add_argument("--then", help="gbarun script appended after the route")
    a = ap.parse_args()
    if a.dest == "story" and a.chapter is None:
        a.chapter = 1
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = a.name or a.dest
    sav = out / f"{name}.sav"
    sav.unlink(missing_ok=True)
    e = Emu(a.rom, sav, out)
    e.cmd(BOOT)
    e.sync()
    writes(e, a)
    for line in ROUTES[a.dest].splitlines():
        e.cmd(line)
        if a.win:
            e.sync()
            win_tick(e)
    e.sync()
    if a.then:
        for line in Path(a.then).read_text().splitlines():
            if line.strip() == "win":
                e.sync()
                win_tick(e)
                continue
            e.cmd(line)
            if a.win:
                e.sync()
                win_tick(e)
    e.cmd(f"shot {name}.png\nsave {name}.st\n")
    e.sync()
    rc = e.close()
    print(f"{name}: {out / (name + '.png')} ({out / (name + '.st')}) rc={rc}")
    sys.exit(rc)


if __name__ == "__main__":
    main()
