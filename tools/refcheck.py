"""Check a stage folder before packing.

  refcheck.py --skin H/S [--stage DIR]

- every resource path referenced inside a compiled file (models/, materials/, particles/ ...) must be in the
  stage, the game VPK or the engine core VPK;
- lists which stage files replace a game file and which are new;
- flags any stage file listed in effects.never_edit (full game paths of files shared with other heroes).
Exit code 1 if a reference is missing or a never_edit name is found.
"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L
import names

REF = re.compile(rb'(?:models|materials|animgraphs|particles|scripts|sounds|panorama)/[\w/+.\-]+\.(?:vtex|vmat|vnmskel|vpcf|vdata|vmdl|vsnd|vnmgraph(?:\+[\w.]+)?)(?![\w+])')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--stage')
    a = ap.parse_args(); skin = L.load(a.skin)
    stage = skin.rel(a.stage) if a.stage else names.latest_stage(skin)
    if not stage or not os.path.isdir(stage): L.die(f'stage folder missing: {stage}')
    game = L.game_index(skin)
    files = L.walk(stage); have = {f.lower() for f in files}
    miss, from_game = set(), set()
    for f in files:
        if f.endswith('.vtex_c'): continue
        for x in REF.findall(open(os.path.join(stage, f), 'rb').read()):
            x = x.decode().lower() + '_c'
            if x in have or 'materials/' + x in have: continue  # compressed blocks can cut the leading 'materials/' off a path
            (from_game if x in game else miss).add(x)
    bad = [f for f in files if L.never_edit(skin, f)]
    repl = sum(1 for f in have if f in game)
    print(f'{len(files)} files: {repl} replace a game file, {len(files) - repl} are new; {len(from_game)} references resolved in the game VPK')
    for x in sorted(miss): print('  MISSING', x)
    for f in bad: print('  NEVER_EDIT', f)
    sys.exit(1 if miss or bad else 0)


if __name__ == '__main__':
    main()
