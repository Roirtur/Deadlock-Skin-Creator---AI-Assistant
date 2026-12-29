"""Collect the compiled model and its materials into a new stage folder.

  stage_model.py --skin H/S --out work/stage_model_vN

From skin.json model.*: the compiled .vmdl_c comes from the CS2 addon (model.work_vmdl + _c, shipped under
model.ship_as) when cs2.addon is set, otherwise from the CSDK addon; materials and textures are every
compiled file in the CSDK addon whose path matches model.materials_regex. Everything else in the addon is
listed as left out. Then each reference inside the stage is checked against the stage and the game VPK.
Never overwrites --out.
"""
import argparse, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import skinlib as L
from refcheck import REF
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
        S.publish(tmp, out)
    finally:
        if os.path.isdir(tmp): shutil.rmtree(tmp, ignore_errors=True)
    game = L.game_index(skin); have = {f.lower() for f in L.walk(out)}; ext, miss = set(), set()
    for f in L.walk(out):
        if f.endswith('.vtex_c'): continue
        for x in REF.findall(open(os.path.join(out, f), 'rb').read()):
            x = x.decode().lower() + '_c'
            if x not in have: (ext if x in game else miss).add(x)
    print(len(have), 'files in', out, '| left out of the addon:', len(left))
    print('from the game:', *sorted(ext), sep='\n  '); print('MISSING:', *sorted(miss), sep='\n  ')
    print('replaces a game file:', skin.get('model.ship_as').lower() in game)
    sys.exit(1 if miss else 0)


if __name__ == '__main__':
    main()
