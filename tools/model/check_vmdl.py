"""Compare the skin's work .vmdl with the hero's original .vmdl, block by block, and check file references.

  check_vmdl.py --skin H/S

model.work_vmdl is read from the CSDK addon (content side), the original model.vmdl from there or from reference/game_original/vmdl/.
Prints each top-level node class as identical / changed / REMOVED, the render meshes, body groups and LODs,
and every .dmx/.png/.tga referenced by the work .vmdl and the materials next to it that is missing from
the addon and from the CSDK core content. Skeleton, hitboxes, attachments must stay identical: they may only show
'identical (within 0.001 ...)', which is what a ModelDoc re-save in a newer format leaves.
Exit code 1 if one of them changed or is gone, or if a file the work .vmdl names is missing.
"""
import argparse, glob, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import skinlib as L


def parse(s):
    """KV3 text (ModelDoc) -> nested dict/list; numbers as floats (rounded to 1e-4) so a re-save's number format is not a change."""
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    tok = re.findall(r'"(?:[^"\\]|\\.)*"|[{}\[\]=,]|[^\s{}\[\]=,"]+(?:"[^"]*")?', s); p = 0

    def val():
        nonlocal p
        t = tok[p]; p += 1
        if t == '{':
            d = {}
            while tok[p] != '}':
                k = tok[p]; assert tok[p + 1] == '=', tok[p:p + 3]; p += 2; d[k] = val()
            p += 1; return d
        if t == '[':
            a = []
            while tok[p] != ']':
                a.append(val())
                if tok[p] == ',': p += 1
            p += 1; return a
        try: return round(float(t), 4)
        except ValueError: return t
    r = val(); assert p == len(tok); return r


RESAVE_KEYS = {'background_color', 'preview_scale', 'primary_root_bone'}   # preview-only keys a newer ModelDoc format adds


def same(a, b, tol=1e-3):
    """Equal within tol for numbers; keys only a re-save adds (RESAVE_KEYS) and empty child lists are ignored."""
    if isinstance(a, float) and isinstance(b, float): return abs(a - b) <= tol
    if isinstance(a, dict) and isinstance(b, dict):
        ka = {k for k in a if k.strip('"') not in RESAVE_KEYS and a[k] != []}; kb = {k for k in b if k.strip('"') not in RESAVE_KEYS and b[k] != []}
        return ka == kb and all(same(a[k], b[k], tol) for k in ka)
    if isinstance(a, list) and isinstance(b, list): return len(a) == len(b) and all(same(x, y, tol) for x, y in zip(a, b))
    return a == b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True)
    a = ap.parse_args(); skin = L.load(a.skin); C = skin.addon('content')
    v = skin.get('model.vmdl'); src = next((p for p in (os.path.join(C, v), skin.rel('reference/game_original/vmdl/' + v)) if os.path.isfile(p)), None) or L.die(f'original {v} not found: neither in {C} nor in reference/game_original/vmdl/')
    if not os.path.isfile(os.path.join(C, skin.get('model.work_vmdl'))): L.die(f"{skin.get('model.work_vmdl')} is not in {C} yet")
    o = parse(open(src).read())['rootNode']['children']
    w = parse(open(os.path.join(C, skin.get('model.work_vmdl'))).read())['rootNode']['children']
    od = {x['_class']: x for x in o}; wd = {x['_class']: x for x in w}
    bad = []
    for k in od:
        s = 'REMOVED' if k not in wd else 'identical' if od[k] == wd[k] else 'identical (within 0.001, re-save keys ignored)' if same(od[k], wd[k]) else 'changed'; print(k.ljust(26), s)
        if re.search('skeleton|hitbox|attachment', k, re.I) and not s.startswith('identical'): bad.append(f'{k} {s}')
    bad += [f'{k} added' for k in wd if k not in od and re.search('skeleton|hitbox|attachment', k, re.I)]
    for k in ('"RenderMeshList"', '"BodyGroupList"', '"LODGroupList"'):
        if k in wd: print(k, [(x.get('name'), x.get('filename')) for x in wd[k].get('children', [])])
    core = os.path.join(skin.get('csdk.root'), 'content/core')
    for f in [os.path.join(C, skin.get('model.work_vmdl'))] + glob.glob(os.path.join(C, skin.get('model.dir'), 'materials/*.vmat')):
        refs = set(re.findall(r'"([^"\s]+\.(?:dmx|png|tga))"', open(f).read()))
        miss = [x for x in refs if not os.path.exists(os.path.join(C, x)) and not os.path.exists(os.path.join(core, x))]
        print(os.path.basename(f), len(refs), 'refs, missing:', miss)
        if miss and f.endswith('.vmdl'): bad.append(f'{len(miss)} files missing')
    if bad: L.die('must be fixed: ' + '; '.join(bad))


if __name__ == '__main__':
    main()
