"""Write a gbarun --then script: N x (tap KEY GAP; shot DIR/sNN.png) with absolute shot paths
(gbarun runs in another cwd, relative shot paths are lost).
usage: taps.py DIR N [--key A] [--gap 90] [--pre "cmd;cmd"]  -> DIR/then.txt"""
import argparse
import os

ap = argparse.ArgumentParser()
ap.add_argument('dir')
ap.add_argument('n', type=int)
ap.add_argument('--key', default='A')
ap.add_argument('--gap', type=int, default=90)
ap.add_argument('--pre', default='')
a = ap.parse_args()
d = os.path.abspath(a.dir)
os.makedirs(d, exist_ok=True)
lines = [c.strip() for c in a.pre.split(';') if c.strip()]
for i in range(1, a.n + 1):
    lines += ['tap %s %d' % (a.key, a.gap), 'shot %s/s%02d.png' % (d, i)]
open(os.path.join(d, 'then.txt'), 'w').write('\n'.join(lines) + '\n')
print(os.path.join(d, 'then.txt'))
