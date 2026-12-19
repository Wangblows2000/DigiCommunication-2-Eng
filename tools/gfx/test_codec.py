"""Tests: every MBM in the Japanese ROM decodes; encoders round-trip on real blocks.
usage: python3 tools/gfx/test_codec.py [--full]"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm


def main():
    d = open(mbm.ROM_JA, 'rb').read()
    offs = mbm.all_mbm(d)
    assert len(offs) == 1258, len(offs)
    imgs = [mbm.read_mbm(d, o) for o in offs]
    full = '--full' in sys.argv
    sample = imgs if full else random.Random(1).sample(imgs, 40)
    worse = 0
    for im in sample:
        m = im['mcm']
        for k, p in enumerate(m['ptrs']):
            raw = m['data'][k * m['chunk']:(k + 1) * m['chunk']]
            s = mbm.encode_section(raw, m['outer'], m['inner'], d[p:p + m['used'][k]] if m['outer'] == 3 else None)
            if len(s) > m['used'][k]:
                worse += 1
        px = mbm.to_indices(im)
        data, tm = mbm.from_indices(im, px)
        assert data == m['data'] and (tm is None or tm == im['tilemap']), hex(im['off'])
    print('ok: %d MBM decode; %d sampled re-encoded; %d sections larger than original' % (len(imgs), len(sample), worse))


if __name__ == '__main__':
    main()
