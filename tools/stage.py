"""Make a new stage folder: a copy of the base stage plus compiled files from the skin's addon.

  stage.py --skin H/S --out work/stage_v1b [--base work/stage_v1a | --empty] [--add FILES.txt] [--from game|cs2]

Base without --base: the newest test build's stage (work/stage_vNx), else the release stage. A skin with neither needs
--base (e.g. the stage made by model/stage_model.py) or --empty.
FILES.txt: game paths, one per line, copied from the addon's compiled side, or from one of
csdk.extra_addons if it isn't there (or the CS2 addon with --from cs2). Source names work
too (x.wav -> x.vsnd_c). "src -> dest" renames. Empty lines and lines starting with # are skipped.
Everything is checked before anything is written, and the stage appears only when it is complete: an error never leaves
half a stage behind. Never overwrites: stops if --out exists. Prints what differs from the base.
"""
import argparse, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L
import names


def inside(a, b):
    a, b = os.path.normcase(os.path.realpath(a)), os.path.normcase(os.path.realpath(b))
    return a == b or a.startswith(b + os.sep)


def game_path(p, line):
    q = L.norm(p.strip().strip('"\''))
    if not q or q == '.' or os.path.isabs(q) or ':' in q or q.startswith(('/', '../')) or q == '..': L.die(f'not a game path: "{line}"')
    return q


def read_list(f):
    """[(source, dest)] from a list file."""
    out = []
    for line in L.read_text(f).splitlines():
        line = line.strip()
        if not line or line.startswith('#'): continue
        s, _, d = line.partition('->')
        s = L.compiled(game_path(s, line)); d = L.compiled(game_path(d, line)) if '->' in line else s
        out.append((s, d))
    return out


def find_list(skin, f):
    for p in (f, skin.rel(f)):
        if os.path.isfile(p): return p
    L.die(f'list file missing: {f}')


def publish(tmp, out):
    """Rename the finished folder into place."""
    if os.path.exists(out): L.die(f'{out} exists: a stage folder is never overwritten')
    os.rename(tmp, out)


def workdir(out):
    """An empty temporary folder next to out; one left by a killed run is cleared first."""
    tmp = out + '.unfinished'
    if os.path.isdir(tmp): shutil.rmtree(tmp)
    return tmp


def check_out(skin, out):
    work = os.path.join(skin.dir, 'work')
    if not inside(out, work) or inside(work, out): L.die(f'--out must be a folder inside {work}, not {out}')
    if os.path.exists(out): L.die(f'{out} exists: a stage folder is never overwritten (names come from tools/names.py)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--out', required=True); ap.add_argument('--base')
    ap.add_argument('--empty', action='store_true', help='start from nothing')
    ap.add_argument('--add'); ap.add_argument('--from', dest='src', choices=['game', 'cs2'], default='game')
    a = ap.parse_args(); skin = L.load(a.skin); out = skin.rel(a.out)
    if a.base and a.empty: L.die('use --base or --empty, not both')
    check_out(skin, out)
    base = None if a.empty else skin.rel(a.base) if a.base else names.latest_stage(skin)
    if not base and not a.empty: L.die('no test build or release to start from yet: give --base (e.g. the stage made by model/stage_model.py) or --empty')
    if base:
        if not os.path.isdir(base): L.die(f'base stage missing: {base}')
        if inside(out, base) or inside(base, out): L.die(f'--out and --base are inside each other: {out}, {base}')
    items = read_list(find_list(skin, a.add)) if a.add else []
    if a.empty and not items: L.die('--empty needs files in --add')
    if items and a.src == 'cs2' and not skin.get('cs2.addon', None): L.die('--from cs2, but skin.json cs2.addon is not set')
    roots = [skin.addon('game')] + [skin.addon('game', x) for x in skin.get('csdk.extra_addons', None) or []] if a.src == 'game' else [skin.cs2_addon('game')]
    def source(s): return next((p for p in (os.path.join(r, s) for r in roots) if os.path.isfile(p) and os.path.getsize(p)), None)
    dests = {}
    for s, d in items:
        if dests.setdefault(d.lower(), s) != s: L.die(f'two different files go to {d}: {dests[d.lower()]} and {s}')
    bad = [s for s, _ in items if not source(s)]
    if bad: L.die(f'{len(bad)} compiled files missing or empty in {', '.join(roots)}: {bad[:8]} (nothing was written)')
    shared = [d for _, d in items if L.never_edit(skin, d)]
    if shared: L.die(f'files shared with other heroes (effects.never_edit): {shared[:8]} (nothing was written)')
    before = L.hash_tree(base) if base else {}
    long = max((len(out) + len('.unfinished') + 1 + len(f) for f in list(before) + [d for _, d in items]), default=0)
    if long > 259 and not L.long_paths(): L.die(f'a path would be {long} characters long, Windows allows 259: move the workspace to a shorter folder')
    tmp = workdir(out)
    try:
        if base: shutil.copytree(base, tmp)
        else: os.makedirs(tmp)
        for s, d in items:
            t = os.path.join(tmp, d); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(source(s), t)
        after = L.hash_tree(tmp); low = {f.lower() for f in after}
        lost = [f for f in before if f.lower() not in low]
        if lost: L.die(f'{len(lost)} files of the base are missing in the copy: {lost[:5]}')
        publish(tmp, out)
    finally:
        if os.path.isdir(tmp): shutil.rmtree(tmp, ignore_errors=True)
    ch = [f for f in before if after.get(f) != before[f]]; add = [f for f in after if f not in before]
    print(f'stage {out}: {len(after)} files, base {base or "empty"} ({len(before)}), copied {len(items)}, changed {len(ch)}, added {len(add)}')


if __name__ == '__main__':
    main()
