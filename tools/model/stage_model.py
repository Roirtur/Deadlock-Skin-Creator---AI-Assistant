"""Collect the compiled model and its materials into a new stage folder.

  stage_model.py --skin H/S --out work/stage_model_vN

From skin.json model.*: the compiled .vmdl_c comes from the CS2 addon (model.work_vmdl + _c, shipped under
model.ship_as) when cs2.addon is set, otherwise from the CSDK addon; materials and textures are every
compiled file in the CSDK addon whose path matches model.materials_regex. Everything else in the addon is
listed as left out. Each reference is checked first: one that is nowhere stops it and nothing is written.
Never overwrites --out.
"""
import argparse, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import skinlib as L
import refcheck as R
import stage as S


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args(); skin = L.load(a.skin); out = skin.rel(a.out)
    S.check_out(skin, out)
    g = skin.addon('game'); rx = re.compile(skin.get('model.materials_regex')); left = []
    src_root = skin.cs2_addon('game') if skin.get('cs2.addon', None) else g
    src = os.path.join(src_root, skin.get('model.work_vmdl') + '_c')
    if not os.path.isfile(src): L.die(f'compiled model missing: {src} (nothing was written)')
    keep = []
    for rel in L.walk(g): (keep if rx.fullmatch(rel) else left).append(rel)
    if not keep: L.die(f'no compiled material in {g} matches model.materials_regex (nothing was written)')
    tmp = S.workdir(out)
    try:
        for s, d in [(os.path.join(g, r), r) for r in keep] + [(src, skin.get('model.ship_as'))]:
            os.makedirs(os.path.dirname(os.path.join(tmp, d)), exist_ok=True); shutil.copy2(s, os.path.join(tmp, d))
        game = L.game_index(skin); ext, old, miss = R.check(skin, tmp, game)
        if miss: L.die('these files are named but are nowhere (nothing was written; fix the material or the model and run it again):\n  ' + '\n  '.join(sorted(miss)))
        have = {f.lower() for f in L.walk(tmp)}; used = {y for f in L.walk(tmp) if not f.endswith('.vtex_c') for x in R.refs(os.path.join(tmp, f)) for y in (x, 'materials/' + x)}
        S.publish(tmp, out)
    finally:
        if os.path.isdir(tmp): shutil.rmtree(tmp, ignore_errors=True)
    print(len(have), 'files in', out, '| left out of the addon:', len(left))
    print(len(ext), 'references are in the game;', len(old), 'dead links of the game itself (fine)')
    left_over = sorted(have - used - {skin.get('model.ship_as').lower()})
    if left_over: print('named by no file here (old textures? they go into the build too and only make it bigger):', *left_over, sep='\n  ')
    print('replaces a game file:', skin.get('model.ship_as').lower() in game)


if __name__ == '__main__':
    main()
