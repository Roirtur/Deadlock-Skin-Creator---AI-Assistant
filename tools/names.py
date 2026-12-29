"""The next free name for a work file, a test build or a release. The only place that decides version numbers.

  names.py blend   --skin H/S --step fit [--series effects]   source/blend/<hero>_v12_fit.blend
  names.py latest  --skin H/S [--step fit] [--series effects]  the newest existing work file (of that step)
  names.py build   --skin H/S                                  work/stage_v1c and releases/<hero>_<skin>_v1c.vpk
  names.py release --skin H/S                                  work/stage_v1 and releases/<hero>_<skin>_v1.vpk

blend, build and release print full paths and reserve the name, so two agents asking at the same time never get the same one.
Blend numbers: one series per skin, always one above the highest number used so far, whatever the step (a fix is a new number too).
Test builds: v1a, v1b ... v1z, v1aa for the coming version (v2a ... after release v1). A release that was started but never written
down in skin.json keeps its name until it is finished. Names used by files now in _trash/ count as used.
"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L


def letters(n):
    s = ''
    while n: n, r = divmod(n - 1, 26); s = chr(97 + r) + s
    return s


def number(s):
    n = 0
    for c in s: n = n * 26 + ord(c) - 96
    return n


def ls(*p):
    d = os.path.join(*p); return os.listdir(d) if os.path.isdir(d) else []


def ledger(skin): return os.path.join(skin.dir, 'work', '.names.json')


def reserved(skin):
    return L.read_json(ledger(skin)) if os.path.isfile(ledger(skin)) else []


def trash(skin): return os.path.join(L.ROOT, '_trash', *skin.dir.split('/')[-2:])


def blend_rx(skin, series):
    return re.compile(re.escape(skin.get('hero')) + (f'_{re.escape(series)}' if series else '') + r'_v(\d+)(?:_(\w+))?\.blend', re.I)


def blends(skin, series, names):
    rx = blend_rx(skin, series)
    return sorted((int(m[1]), (m[2] or '').lower(), m[0]) for m in map(rx.fullmatch, names) if m)


def version(skin):
    """The version test builds are for: one above the highest release."""
    rx = re.compile(re.escape(f"{skin.get('hero')}_{skin.get('skin')}") + r'_v(\d+)\.vpk', re.I)
    ns = [int(m[1]) for m in map(rx.fullmatch, ls(skin.dir, 'releases')) if m]
    m = re.fullmatch(r'v(\d+)', str(skin.get('release.current', None) or ''))
    return max(ns + ([int(m[1])] if m else []), default=0) + 1


def builds(skin, names):
    """{(version, letter number)} of the test builds named in `names` (stage folders and VPKs)."""
    out = set()
    for n in names:
        m = re.match(r'(?:stage|' + re.escape(f"{skin.get('hero')}_{skin.get('skin')}") + r')_v(\d+)([a-z]{1,2})(?![a-z0-9])', n)
        if m: out.add((int(m[1]), number(m[2])))
    return out


def latest_stage(skin):
    """Newest finished test build stage of the coming version, else the release stage, else None."""
    ds = [(k, d) for d in ls(skin.dir, 'work') if re.fullmatch(r'stage_v\d+[a-z]{1,2}', d) and os.path.isdir(os.path.join(skin.dir, 'work', d))
          for k in builds(skin, [d]) if k[0] == version(skin)]
    if ds: return L.norm(os.path.join(skin.dir, 'work', max(ds)[1]))
    r = skin.get('release.stage', None); return skin.rel(r) if r else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['blend', 'latest', 'build', 'release']); ap.add_argument('--skin', required=True)
    ap.add_argument('--step'); ap.add_argument('--series', default='')
    a = ap.parse_args(); skin = L.load(a.skin); step = re.sub(r'\W+', '_', (a.step or '').lower()).strip('_')
    pre = f"{skin.get('hero')}_{skin.get('skin')}"
    if a.series and not re.fullmatch(r'[a-z]+', a.series): L.die('--series: lowercase letters only')
    if a.cmd == 'latest':
        rows = [r for r in blends(skin, a.series, ls(skin.dir, 'source', 'blend')) if not step or r[1] == step or r[1].startswith(step + '_')]
        if not rows: L.die('no work file yet' + (f' for step {step}' if step else ''))
        print(L.norm(os.path.join(skin.dir, 'source', 'blend', rows[-1][2]))); return
    with L.lock(os.path.join(skin.dir, 'work', '.names.lock')):
        used = reserved(skin)
        if a.cmd == 'blend':
            if not step: L.die('--step is required (a short word: head, gun, fit...)')
            rows = blends(skin, a.series, ls(skin.dir, 'source', 'blend') + ls(trash(skin), 'source', 'blend') + used)
            n = max((r[0] for r in rows), default=0) + 1
            name = f"{skin.get('hero')}{'_' + a.series if a.series else ''}_v{n:02d}_{step}.blend"
            new, out = [name], [f'{skin.dir}/source/blend/{name}']
        else:
            v = version(skin)
            if a.cmd == 'build':
                every = ls(skin.dir, 'work') + ls(skin.dir, 'releases') + ls(trash(skin), 'work') + ls(trash(skin), 'releases') + used
                v = f'v{v}' + letters(max((l for n, l in builds(skin, every) if n == v), default=0) + 1)
            else:
                cur = re.fullmatch(r'v(\d+)', str(skin.get('release.current', None) or '')); last = v - 1
                if last > (int(cur[1]) if cur else 0) and (cur or not skin.get('release.current', None)): v = last   # packed but never written down
                v = f'v{v}'
                if any(x in (f'stage_{v}', f'{pre}_{v}.vpk') for x in ls(skin.dir, 'work') + ls(skin.dir, 'releases')): print('an unfinished release: go on with what is there, make only what is missing', file=sys.stderr)
            new, out = [f'stage_{v}'], [f'{skin.dir}/work/stage_{v}', f'{skin.dir}/releases/{pre}_{v}.vpk']
        L.write_json(ledger(skin), used + [n for n in new if n not in used])
    print('\n'.join(out))


if __name__ == '__main__':
    main()
