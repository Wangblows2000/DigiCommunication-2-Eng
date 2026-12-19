"""Extract any raw 4bpp OBJ sprite (1D tile order) to work/gfx/ja/obj/<OFF>_<w>x<h>.png.
usage: rawobj.py PALSET BANK OFF:WxH [OFF:WxH ..]
PALSET = work/gfx/pal/<PALSET>.pal (1 KiB palette RAM dump at a screen showing the sprite)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm
import objlabels


def main():
    pal = objlabels.pal_rgb(sys.argv[1], int(sys.argv[2]))
    rom = open(mbm.ROM_JA, 'rb').read()
    os.makedirs(objlabels.OUT, exist_ok=True)
    for a in sys.argv[3:]:
        off, wh = a.split(':')
        off = int(off, 16)
        w, h = map(int, wh.split('x'))
        p = os.path.join(objlabels.OUT, '%06X_%dx%d.png' % (off, w, h))
        objlabels.to_png(rom, off, w, h, pal, p)
        print(p)


if __name__ == '__main__':
    main()
