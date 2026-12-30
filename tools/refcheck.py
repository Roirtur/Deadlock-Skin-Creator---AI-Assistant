"""Check a stage folder before packing.

  refcheck.py --skin H/S [--stage DIR]

- every resource path referenced inside a compiled file (models/, materials/, particles/ ...) must be in the
  stage, the game VPK or the engine core VPK;
- lists which stage files replace a game file and which are new;
- flags any stage file listed in effects.never_edit (full game paths of files shared with other heroes).
A missing file that the game's own version of the same file names too is a dead link of the game: listed, but no error.
Exit code 1 if a reference is missing or a never_edit name is found.
"""
import argparse, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L
import names, vpk

REF = re.compile(rb'(?:models|materials|animgraphs|particles|scripts|sounds|panorama)/[\w/+.\-]+\.(?:vtex|vmat|vnmskel|vpcf|vdata|vmdl|vsnd|vnmgraph(?:\+[\w.]+)?)(?![\w+])')


def refs(p): return {x.decode().lower() + '_c' for x in REF.findall(open(p, 'rb').read())}


def check(skin, stage, game=None):
    """(found in the game, dead links the game's own version of the same file has too, missing)."""
    game = game or L.game_index(skin); files = L.walk(stage); have = {f.lower() for f in files}; miss, from_game, old = {}, set(), set()
    for f in files:
        if f.endswith('.vtex_c'): continue
        for x in refs(os.path.join(stage, f)):
            if x in have or 'materials/' + x in have: continue  # compressed blocks can cut the leading 'materials/' off a path
            if x in game: from_game.add(x)
            else: miss.setdefault(f, set()).add(x)
    with tempfile.TemporaryDirectory() as t:   # what the original of the same file misses, too
        for f in [f for f in miss if f.lower() in game]:
            vpk.extract(skin, skin.game('vpk'), t, f); o = os.path.join(t, f)
            if os.path.isfile(o): dead = miss[f] & refs(o); old |= dead; miss[f] -= dead
    miss = set().union(*miss.values()); return from_game, old - miss, miss


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--stage')
    a = ap.parse_args(); skin = L.load(a.skin)
    stage = skin.rel(a.stage) if a.stage else names.latest_stage(skin)
    if not stage or not os.path.isdir(stage): L.die(f'stage folder missing: {stage}')
    game = L.game_index(skin)
    files = L.walk(stage); have = {f.lower() for f in files}
    from_game, old, miss = check(skin, stage, game)
    bad = [f for f in files if L.never_edit(skin, f)]
    repl = sum(1 for f in have if f in game)
    print(f'{len(files)} files: {repl} replace a game file, {len(files) - repl} are new; {len(from_game)} references resolved in the game VPK')
    for x in sorted(old): print('  dead link of the game itself, fine:', x)
    for x in sorted(miss): print('  MISSING', x)
    for f in bad: print('  NEVER_EDIT', f)
    sys.exit(1 if miss or bad else 0)


if __name__ == '__main__':
    main()
