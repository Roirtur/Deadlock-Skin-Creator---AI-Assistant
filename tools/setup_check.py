"""Check a skin folder and its skin.json before working on it. Read-only.

  setup_check.py --skin H/S [--all]          (or a path to a skin.json)   exit code 1 if there is any ERROR; --all also lists what is fine

ERROR: skin.json invalid or missing required keys; hero/skin names don't match the folder; a skin folder or
SKIN.md / progress.md missing; a machine tool missing (Source2Viewer-CLI, Python venv, resourcecompiler,
game VPK); a path set in skin.json that does not exist; the current release VPK missing or with another
SHA-256; the release stage with another file count; a never_edit name inside the release stage;
if skin.json has a "steps" list: a step with no prompt in templates/steps/, an unknown status, two running steps in one lane.
WARN: things a new skin creates later (CSDK addon folder, model/voice sections not filled in yet).
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L
import steps as ST

REQUIRED = ['schema', 'hero', 'skin', 'display_name', 'csdk.addon', 'release']
PATH_KEYS = ['model.blend', 'model.base_blend', 'model.anim_test_blend', 'model.export', 'model.game_original',
             'voice.files', 'voice.preset', 'voice.ceiling', 'voice.masters', 'voice.originals', 'effects.dir']

MADE_LATER = ('voice.masters', 'voice.ceiling')   # named before the voice step fills them


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--all', action='store_true'); a = ap.parse_args()
    err, warn, ok, later = [], [], [], []
    try:
        skin = L.load(a.skin)
    except Exception as e:
        print('ERROR: cannot read skin.json:', e); sys.exit(1)
    for k in REQUIRED:
        if skin.get(k, None) is None: err.append(f'skin.json: {k} missing')
    hero, name = skin.get('hero', ''), skin.get('skin', '')
    for v in (hero, name, skin.get('csdk.addon', '') or ''):
        if not re.fullmatch(r'[a-z0-9_]+', v or ''): err.append(f'name "{v}" must use only lowercase letters, digits and underscores')
    if L.norm(skin.dir).split('/')[-2:] != [hero, name]: err.append(f'folder {skin.dir} is not <workspace>/{hero}/{name}')
    for d in skin.get('skin_folders'):
        (ok if os.path.isdir(os.path.join(skin.dir, d)) else err).append(f'folder {d}/')
    for f in ('SKIN.md', 'progress.md'):
        (ok if os.path.isfile(os.path.join(skin.dir, f)) else err).append(f'file {f}')
    for label, p in (('Source2Viewer-CLI', skin.tool('s2v')), ('Python venv', skin.tool('python')), ('resourcecompiler', skin.csdk('compiler')), ('game VPK', skin.game('vpk'))):
        (ok if os.path.isfile(p) else err).append(f'{label}: {p}')
    for k in PATH_KEYS:
        v = skin.get(k, None)
        if v in (None, ''): later.append(k); continue
        if os.path.exists(skin.rel(v)): ok.append(f'{k}: {v}')
        elif k in MADE_LATER and not (skin.get('release', {}) or {}).get('current'): later.append(k)
        else: err.append(f'{k}: {v}')
    ad = skin.addon('content') if skin.get('csdk.addon', None) else None
    if ad: (ok if os.path.isdir(ad) else later).append(f'CSDK addon {ad}')
    r = skin.get('release', {}) or {}
    if r.get('current'):
        vpk = skin.rel(r.get('vpk'))
        if not vpk or not os.path.isfile(vpk): err.append(f'release VPK missing: {vpk}')
        elif r.get('sha256') and L.sha256(vpk) != r['sha256']: err.append(f'release VPK SHA-256 differs from skin.json: {vpk}')
        else: ok.append(f'release {r["current"]} VPK + SHA-256')
        st = skin.rel(r.get('stage')) if r.get('stage') else None
        if st:
            if not os.path.isdir(st): err.append(f'release stage missing: {st}')
            else:
                n = len(L.walk(st)); (ok if n == r.get('files', n) else err).append(f'release stage {n} files (skin.json: {r.get("files")})')
                bad = [f for f in L.walk(st) if L.never_edit(skin, f)]
                if bad: err.append(f'never_edit names in the stage: {bad[:5]}')
    v, now = skin.get('game_version', None), L.game_version(skin)
    if v and now and v != now: warn.append(f'Deadlock was updated ({v} -> {now}) since the game files were taken out: tell the user. Mostly nothing changes for the skin; check it in the game, and only if the hero looks or sounds wrong take the files out again')
    steps = skin.own.get('steps')
    if steps:
        tdir = os.path.join(L.ROOT, 'templates', 'steps')
        sts = skin.get('step_statuses')
        ids = [s.get('id') for s in steps]
        if len(set(ids)) != len(ids): err.append(f'steps: duplicate ids {ids}')
        for s in steps:
            sid = s.get('id', '?')
            pr = s.get('prompt') or sid
            if sid == 'model_04_regions':   # holds the place until the plan names the body regions
                if any(x.get('id') == 'model_03_plan' and ST.finished(x) for x in steps): err.append('the plan is finished but names no body regions: tools/steps.py regions ...')
            elif not os.path.isfile(os.path.join(tdir, f'{pr}.md')): err.append(f'step {sid}: no prompt templates/steps/{pr}.md')
            if s.get('status') not in sts: err.append(f'step {sid}: status "{s.get("status")}" not in {sts}')
        run = [ST.lane(steps, s) for s in steps if s.get('status') == 'running']
        (ok if len(set(run)) == len(run) else err).append(f'steps: {len(steps)} listed, running lanes: {run or "none"} (one step per lane)')
    for x in ok if a.all else []: print('ok   ', x)
    if a.all and later: print('later', ', '.join(later))
    for x in warn: print('WARN ', x)
    for x in err: print('ERROR', x)
    print(f'{len(err)} errors, {len(warn)} warnings, {len(ok)} ok  ({skin.file})')
    sys.exit(1 if err else 0)


if __name__ == '__main__':
    main()
