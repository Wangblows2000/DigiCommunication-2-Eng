#!/usr/bin/env python3
"""List visible OAM sprites of a savestate and where their tiles sit raw in a ROM.

  python3 tools/gfx/qa/oam.py STATE.st ROM [--box X0 Y0 X1 Y1] [--png OUT_DIR]
Dumps OAM/OBJ VRAM/palette through gbarun (load STATE), prints per sprite: index, x, y, w x h,
tile, palette bank, and the ROM offset where its first tile's 32 bytes occur raw (1D mapping
assumed: a raw OBJ is w*h/2 contiguous bytes). --png writes each sprite in the box as a PNG.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GBARUN = ROOT / "tools" / "gbarun" / "gbarun"
SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def dump(state, rom):
    d = Path(tempfile.mkdtemp())
    s = (f"load {Path(state).resolve()}\nwait 1\ndump 0x07000000 0x400 oam.bin\n"
         "dump 0x06010000 0x8000 obj.bin\ndump 0x05000200 0x200 pal.bin\n")
    subprocess.run([str(GBARUN), str(Path(rom).resolve()), "-s", str(d / "x.sav")], input=s, text=True,
                   cwd=d, capture_output=True)
    return [(d / n).read_bytes() for n in ("oam.bin", "obj.bin", "pal.bin")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("state")
    ap.add_argument("rom")
    ap.add_argument("--box", type=int, nargs=4, default=[0, 0, 240, 160])
    ap.add_argument("--png")
    a = ap.parse_args()
    oam, obj, pal = dump(a.state, a.rom)
    rom = Path(a.rom).read_bytes()
    x0, y0, x1, y1 = a.box
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 >> 8) & 3 == 2:
            continue
        w, h = SIZES.get(((a0 >> 14) & 3, (a1 >> 14) & 3), (0, 0))
        y, x = a0 & 0xFF, a1 & 0x1FF
        y = y - 256 if y > 160 else y
        x = x - 512 if x > 255 else x
        if x + w <= x0 or x >= x1 or y + h <= y0 or y >= y1:
            continue
        tile, bank = a2 & 0x3FF, a2 >> 12
        n = w * h // 2
        data = obj[tile * 32:tile * 32 + n]
        hit = rom.find(data) if any(data) else -1
        print(f"{i:3d} x={x:4d} y={y:4d} {w}x{h} tile={tile:#05x} bank={bank} rom={hit:#x}" if hit >= 0 else
              f"{i:3d} x={x:4d} y={y:4d} {w}x{h} tile={tile:#05x} bank={bank} rom=-")
        if a.png:
            from PIL import Image
            cols = [tuple(((c >> s) & 31) * 8 for s in (0, 5, 10)) for c in
                    (int.from_bytes(pal[bank * 32 + k * 2:bank * 32 + k * 2 + 2], "little") for k in range(16))]
            im = Image.new("RGB", (w, h))
            for t in range(w * h // 64):
                for p in range(64):
                    b = data[t * 32 + p // 2] if t * 32 + p // 2 < len(data) else 0
                    v = (b >> 4) if p & 1 else (b & 15)
                    im.putpixel(((t % (w // 8)) * 8 + p % 8, (t // (w // 8)) * 8 + p // 8), cols[v])
            Path(a.png).mkdir(parents=True, exist_ok=True)
            im.resize((w * 4, h * 4), Image.NEAREST).save(Path(a.png) / f"{i:03d}_{x}_{y}.png")


if __name__ == "__main__":
    main()
