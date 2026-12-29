"""VPK tool: index, list, extract, pack and compare. Uses Source2Viewer-CLI from tools/defaults.json.
Relative paths are relative to the skin folder (or start with <hero>/<skin>/), whatever the current folder is.

  vpk.py index   --skin H/S [--vpk FILE] [--filter TEXT] --out FILE     all paths in the game VPK (read directly, fast)
  vpk.py list    --skin H/S  VPK [--out FILE]                           path, CRC, size of each file (Source2Viewer listing)
  vpk.py extract --skin H/S [--vpk FILE] --out DIR [--filter a/,b/] [--decompile]   default VPK: the game's
  vpk.py pack    --skin H/S [--stage DIR] --out FILE.vpk                pack a stage folder (default: the newest build); never overwrites
  vpk.py compare --skin H/S  A  B [--report FILE.json]                  A, B = VPK files or folders; SHA-256 of every inner file
"""
import argparse, json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L
import names


def s2v(skin, *a):
    r = L.run([skin.tool('s2v'), *a])
    if r.returncode:
        L.die(f'Source2Viewer-CLI failed ({r.returncode}): {(r.stdout + r.stderr).decode(errors="replace")[-800:]}')
    return r.stdout.decode(errors='replace')


def listing(skin, vpk):
    rows = {}
    for line in s2v(skin, '-i', vpk, '-l').splitlines():
        if ' CRC:' in line:
            p, rest = line.split(' CRC:'); crc, size = rest.split(' size:')
            rows[p.strip()] = (crc.strip(), int(size))
    return rows


def extract(skin, vpk, out, filt=None, decompile=False):
    a = ['-i', vpk, '-o', out.rstrip('/\\') + '/', '-q', '--threads', str(skin.get('threads'))]
    if filt: a += ['-f', filt]
    if decompile: a += ['-d']
    s2v(skin, *a)


def tree_of(skin, x, tmp):
    """Folder -> itself; VPK -> extracted into tmp."""
    if os.path.isdir(x): return x
    d = tempfile.mkdtemp(dir=tmp); extract(skin, x, d); return d


def find(skin, p):
    """An input path: relative to the skin folder (or <hero>/<skin>/...), else to the current folder."""
    for x in (skin.rel(p), p):
        if os.path.exists(x): return x
    L.die(f'not found: {p}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['index', 'list', 'extract', 'pack', 'compare'])
    ap.add_argument('args', nargs='*')
    ap.add_argument('--skin', required=True)
    ap.add_argument('--vpk'); ap.add_argument('--out'); ap.add_argument('--filter'); ap.add_argument('--stage'); ap.add_argument('--report')
    ap.add_argument('--decompile', action='store_true')
    a = ap.parse_args(); skin = L.load(a.skin)
    if a.cmd == 'index':
        if not a.out: L.die('--out is required')
        rows = L.vpk_index(a.vpk or skin.game('vpk'), a.filter); a.out = skin.rel(a.out); os.makedirs(os.path.dirname(a.out), exist_ok=True)
        open(a.out, 'w', encoding='utf8', newline='\n').write('\n'.join(rows) + '\n'); print(len(rows), 'paths ->', a.out)
    elif a.cmd == 'list':
        rows = listing(skin, find(skin, a.args[0])); a.out = skin.rel(a.out)
        text = '\n'.join(f'{p}\t{c}\t{s}' for p, (c, s) in sorted(rows.items())) + '\n'
        (open(a.out, 'w', encoding='utf8', newline='\n').write(text) if a.out else sys.stdout.write(text)); print(len(rows), 'files', file=sys.stderr)
    elif a.cmd == 'extract':
        if not a.out: L.die('--out is required')
        a.out = skin.rel(a.out)
        extract(skin, a.vpk or skin.game('vpk'), a.out, a.filter, a.decompile); print('extracted ->', a.out)
    elif a.cmd == 'pack':
        stage = skin.rel(a.stage) if a.stage else names.latest_stage(skin)
        if not a.out: L.die('--out is required')
        a.out = skin.rel(a.out); os.makedirs(os.path.dirname(a.out), exist_ok=True)
        if os.path.exists(a.out): L.die(f'{a.out} exists: packing never overwrites a VPK')
        if not stage or not os.path.isdir(stage) or not L.walk(stage): L.die(f'stage folder missing or empty: {stage}')
        s2v(skin, '-i', stage, '--vpk_create', a.out, '-q')
        print('packed', len(L.walk(stage)), 'files from', stage, '->', a.out, L.sha256(a.out))
    elif a.cmd == 'compare':
        if len(a.args) != 2: L.die('compare needs two VPK files or folders')
        A, B = (find(skin, x) for x in a.args)
        tmp = tempfile.mkdtemp(prefix='vpkcmp_')
        try:
            ha, hb = L.hash_tree(tree_of(skin, A, tmp)), L.hash_tree(tree_of(skin, B, tmp))
            la = listing(skin, A) if A.endswith('.vpk') else None; lb = listing(skin, B) if B.endswith('.vpk') else None
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        same = sorted(f for f in ha if hb.get(f) == ha[f])
        res = dict(a=A, b=B, files_a=len(ha), files_b=len(hb), identical=len(same),
                   differ=sorted(f for f in ha if f in hb and hb[f] != ha[f]), only_a=sorted(set(ha) - set(hb)), only_b=sorted(set(hb) - set(ha)))
        if la is not None and lb is not None:
            res['listing_a'] = len(la); res['listing_b'] = len(lb); res['listing_same_crc_size'] = sum(1 for p in la if lb.get(p) == la[p])
        if a.report: json.dump(dict(res, sha256_a=ha, sha256_b=hb), open(skin.rel(a.report), 'w'), indent=0)
        print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in res.items()}))
        sys.exit(0 if res['identical'] == len(ha) == len(hb) else 2)


if __name__ == '__main__':
    main()
