"""Check a translation batch: python3 tools/tlcheck.py NN [--all]
Reads work/tl/batchNN.json and work/tl/out/batchNN*.tsv; exit 1 on any error."""
import json, re, sys, glob, os

TOK = re.compile(r'\$\d|%-?\d*[ds]')
TICS = [('にょ', 'nyo'), ('にゅ', 'nyu'), ('ぴょ', 'pyo'), ('ゲマ', 'gema'), ('によ', 'nyoh'), ('ゲバ', 'geba'), ('ぴよ', 'piyo')]
# ids whose Japanese ending only looks like a tic (reviewed): work/tl/tic_exempt.tsv, id<TAB>reason
EXEMPT = {l.split('\t')[0] for l in open('work/tl/tic_exempt.tsv', encoding='utf-8').read().split('\n')
          if l.strip()} if os.path.exists('work/tl/tic_exempt.tsv') else set()
EXTRA = set('♪♥☆×←→↑↓')
TAIL = '！？!?…・～ー。、♪☆♥）)」』 　\n'


def load_en(nn):
    return load_named(f'batch{nn}')


def load_named(name):
    """Part files in name order; *.zfix.tsv (review fixes) override earlier lines."""
    files = sorted(glob.glob(f'work/tl/out/{name}*.tsv'))
    out, order = {}, []
    for f in files:
        fix = f.endswith('fix.tsv')  # .zfix (review), .zzfix (consistency pass)
        for ln in open(f, encoding='utf-8').read().split('\n'):
            if not ln.strip():
                continue
            if '\t' not in ln:
                order.append(('BAD', ln))
                continue
            k, v = ln.split('\t', 1)
            if not fix:
                order.append((k, v))
            out[k] = v.replace('\\n', '\n')
    return out, order


NOT_TIC = ('なによ', 'ごにょごにょ', 'ごにょ', 'クセによ')


def ends_tic(ja):
    s = ja.rstrip(TAIL)
    if s.endswith(NOT_TIC):
        return None
    for j, e in TICS:
        if s.endswith(j):
            return e
    return None


def load_src(nn):
    if nn.isdigit():
        return json.load(open(f'work/tl/batch{nn}.json', encoding='utf-8'))
    lines = []
    srcs = [f'work/tl/{nn}.ja.tsv'] + (['work/tl/uix.ja.tsv'] if nn == 'ui' and os.path.exists('work/tl/uix.ja.tsv') else [])
    for ln in '\n'.join(open(s, encoding='utf-8').read() for s in srcs).split('\n'):
        if ln and not ln.startswith('#'):
            p = ln.split('\t')
            lines.append({'id': p[0], 'ja': p[-1].replace('\\n', '\n')})
    return [{'lines': lines}]


def check(nn):
    src = load_src(nn)
    en, order = load_en(nn) if nn.isdigit() else load_named(nn)
    errs = []
    ids = []
    for r in src:
        for l in r['lines']:
            ids.append(l['id'])
            i, ja = l['id'], l['ja']
            if i not in en:
                errs.append(f'{i}: missing')
                continue
            t = en[i]
            if t == 'KEEP':
                continue
            if not t.strip():
                errs.append(f'{i}: empty')
            if sorted(TOK.findall(ja)) != sorted(TOK.findall(t)):
                errs.append(f'{i}: tokens {TOK.findall(ja)} != {TOK.findall(t)}')
            bad = [c for c in t if not (c == '\n' or ' ' <= c <= '~' or c in EXTRA)]
            if bad:
                errs.append(f'{i}: bad chars {"".join(sorted(set(bad)))}')
            # per utterance tic check: every JP segment ending in a tic needs the tic in EN
            need = {}
            # the name ぴよこ split by a box-fitting break is not the ぴよ tic
            for seg in re.split(r'[！？!?。\n]+', ja.replace('ぴよ\nこ', 'ぴよこ')):
                e = ends_tic(seg)
                if e:
                    need[e] = need.get(e, 0) + 1
            low = t.lower()
            if i in EXEMPT:
                need = {}
            for e, n in need.items():
                have = len(re.findall(r'\b' + e + r'\b', low))
                if have < n:
                    errs.append(f'{i}: tic "{e}" x{n} in JP, x{have} in EN')
    for k, v in order:
        if k == 'BAD':
            errs.append(f'line without tab: {v[:40]}')
        elif k not in set(ids):
            errs.append(f'{k}: unknown id')
    if len(order) != len({k for k, _ in order}):
        errs.append('duplicate ids in output')
    return errs, len(ids), len(en)


if __name__ == '__main__':
    nns = [os.path.basename(f)[5:7] for f in sorted(glob.glob('work/tl/batch??.json'))] if '--all' in sys.argv else [sys.argv[1].zfill(2) if sys.argv[1].isdigit() else sys.argv[1]]
    rc = 0
    for nn in nns:
        errs, n, have = check(nn)
        print(f'batch{nn}: {have}/{n} translated, {len(errs)} errors')
        for e in errs[:200]:
            print('  ' + e)
        rc |= bool(errs)
    sys.exit(rc)
