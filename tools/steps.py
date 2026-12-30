"""The step list of a skin (skin.json "steps"): what is done, what can run now, in which lane. The only tool that changes it.

  steps.py list                                        every skin of the workspace: name, state (nothing about its design)
  steps.py init    --skin H/S --areas model,effects,sounds,voice    write the step list of a new skin (only the areas it needs), or add areas later
  steps.py status  --skin H/S                          the list by wave, and what happens next
  steps.py ready   --skin H/S                          JSON: the steps to start now, one per free lane, with agent and prompt
  steps.py start   --skin H/S ID                       todo -> running
  steps.py finish  --skin H/S ID                       running -> waiting for user
  steps.py approve --skin H/S                          every "waiting for user" step of the current wave -> done
  steps.py reopen  --skin H/S ID                       a fix: the step and all finished steps built on it -> todo (--dry: only show them)
  steps.py reopen  --skin H/S ID --small               a small 3D fix on the finished model (same vertices): one 3D step instead of up to five
  steps.py regions --skin H/S "head and helmet=model_a" "legs and feet=model_b" ...   the body regions and who builds them
                                                       (again = a new split, only while nothing of the regions is built)
  steps.py set     --skin H/S KEY VALUE                one other value of skin.json, e.g. voice.preset source/voice/a.json (JSON or text)
  steps.py close   --skin H/S                          the skin is finished: nothing of it changes any more (also approves the release)
  steps.py unclose --skin H/S                          open a finished skin again
  steps.py add     --skin H/S KEY VALUE [VALUE ...]    add to a list of skin.json, e.g. effects.never_edit particles/x/shared.vpcf

Steps run in waves (templates/steps/steps.json). Inside a wave every lane works at the same time, one step per lane; the next wave
starts when the user has approved the one before. Safe when several agents call it at once.
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L

CAT = L.read_json(os.path.join(L.ROOT, 'templates', 'steps', 'steps.json'))
BY = {s['id']: s for s in CAT['steps']}
AREA_LANE = dict(model='model_a', effects='effects', sounds='sound', voice='sound', game='build', release='build')


def kind(s):
    """The catalog id of a step: itself, or model_04_regions for a region step."""
    return s['id'] if s['id'] in BY else 'model_04_regions' if s.get('prompt') == 'model_04_region' else None


def lane(steps, s):
    k = kind(s); return s.get('lane') or (BY[k]['lane'] if k else AREA_LANE.get(s['id'].split('_')[0], 'model_a'))


def wave(steps, s):
    """Its wave; a step that is not in the catalog (added by hand) belongs to the wave of the step listed before it."""
    for x in reversed(steps[:steps.index(s) + 1]):
        if kind(x): return BY[kind(x)]['wave']
    return 1


def needs(steps, s):
    """Steps of this skin that must be finished before s. A step added by hand needs the one listed before it."""
    i = steps.index(s); k = kind(s)
    if not k: return steps[i - 1:i] if i else []
    want = set(BY[k]['needs'])
    # a step this skin doesn't have is replaced by what that step would have needed
    while True:
        gone = {w for w in want if not any(kind(x) == w for x in steps)}
        if not gone: break
        want = (want - gone) | {n for g in gone for n in BY[g]['needs']}
    out = [x for x in steps if kind(x) in want]
    for x in steps:  # steps added by hand sit between the step before them and everything that needs that step
        if not kind(x) and x is not s and needs(steps, x) and needs(steps, x)[0] in out: out.append(x)
    return out


def finished(s): return s.get('status') in ('done', 'waiting for user')


def current(steps):
    return min((wave(steps, s) for s in steps if s.get('status') != 'done'), default=None)


def ready(steps):
    w = current(steps); busy = {lane(steps, s) for s in steps if s.get('status') == 'running'}; out = []
    for s in steps:
        if s.get('status') != 'todo' or wave(steps, s) != w or lane(steps, s) in busy or not all(finished(n) for n in needs(steps, s)): continue
        busy.add(lane(steps, s)); out.append(s)
    return out


def full(s):
    """The step is done the normal way again, not as a small fix."""
    if s.pop('small', None): s.pop('prompt', None)


def redo(steps, first):
    """Set every started step that is built on one of `first` back to todo; returns them."""
    again = list(first)
    for s in steps * 2:
        if s not in again and s.get('status') != 'todo' and any(any(n is x for x in again) for n in needs(steps, s)): again.append(s)
    out = again[len(first):]
    for s in out: s['status'] = 'todo'; full(s)
    return out


def value(skin, x):
    """JSON or text; a full path inside the skin folder is stored relative to it."""
    try: x = json.loads(x)
    except ValueError: pass
    if isinstance(x, str) and L.norm(x).lower().startswith(skin.dir.lower() + '/'): x = L.norm(x)[len(skin.dir) + 1:]
    return x


def row(steps, s):
    p = f"templates/steps/{s.get('prompt') or s['id']}.md"
    m = BY.get(s['id'], {}).get('model')   # a cheaper model than the agent's own, for mechanical steps
    return dict(id=s['id'], lane=lane(steps, s), agent=CAT['lanes'][lane(steps, s)], prompt=p, **{k: s[k] for k in ('region', 'small') if s.get(k)}, **({'model': m} if m and not s.get('small') else {}))


def describe(steps):
    w = current(steps)
    if w is None: return 'NEXT: every step is done'
    run = [s['id'] for s in steps if s.get('status') == 'running']; rd = [s['id'] for s in ready(steps)]; wt = [s['id'] for s in steps if s.get('status') == 'waiting for user' and wave(steps, s) == w]
    if rd or run: return f'NEXT: wave {w}: ' + '; '.join(x for x in (f'start {", ".join(rd)}' if rd else '', f'running {", ".join(run)}' if run else '') if x)
    if wt: return f'NEXT: CHECKPOINT {w} ({CAT["waves"][str(w)]}): the user looks at {", ".join(wt)}'
    return f'NEXT: nothing can start in wave {w}: check the statuses'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['list', 'init', 'status', 'ready', 'start', 'finish', 'approve', 'reopen', 'regions', 'set', 'add', 'close', 'unclose'])
    ap.add_argument('args', nargs='*'); ap.add_argument('--skin'); ap.add_argument('--areas', default=''); ap.add_argument('--dry', action='store_true'); ap.add_argument('--small', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'list':
        for d in L.skin_dirs():
            f = os.path.join(L.ROOT, d, 'skin.json')
            c = L.read_json(f) if os.path.isfile(f) else {}
            st = c.get('steps') or []
            print(d, '·', 'finished' if c.get('status') == 'finished' else f"{sum(s.get('status') == 'done' for s in st)} of {len(st)} steps done" if st else 'brief only')
        return
    if not a.skin: L.die('--skin <hero>/<skin> is required')
    d = a.skin if os.path.isabs(a.skin) else os.path.join(L.ROOT, a.skin)
    if not os.path.isdir(d) and not a.skin.endswith('.json'): L.die(f'there is no skin {a.skin}. The skins: {", ".join(L.skin_dirs()) or "none yet"}')
    if os.path.isdir(d) and not os.path.isfile(os.path.join(d, 'skin.json')):
        if a.cmd == 'ready': print('[]'); return
        if a.cmd == 'status': print('only a brief so far: fill it in, then /skin-new'); return
        L.die(f'{a.skin} has no skin.json yet: run /skin-new first')
    skin = L.load(a.skin); need = dict(start=1, finish=1, reopen=1, set=2).get(a.cmd)
    if need and len(a.args) != need: L.die(f'{a.cmd} needs {need} argument(s)')
    if a.cmd in ('status', 'ready', 'approve', 'init', 'close', 'unclose') and a.args: L.die(f'{a.cmd} takes nothing more ("{" ".join(a.args)}"): a choice of the user goes into progress.md')
    if a.cmd == 'add' and len(a.args) < 2: L.die('add needs a key and at least one value')
    if a.cmd in ('status', 'ready'):
        steps = skin.own.get('steps') or []
        if a.cmd == 'ready': print(json.dumps([row(steps, s) for s in ready(steps)], indent=1)); return
        if not steps: print('no steps yet: /skin-new'); return
        for w in sorted({wave(steps, s) for s in steps}):
            print(f'wave {w}: ' + ' · '.join(f"{s['id']} [{lane(steps, s)}] {s.get('status')}" for s in steps if wave(steps, s) == w))
        print(describe(steps)); return
    with L.lock(os.path.join(skin.dir, 'work', '.steps.lock')):
        cfg = L.read_json(skin.file); steps = cfg.setdefault('steps', [])  # read again inside the lock: another agent may have written
        if a.cmd == 'unclose':
            if cfg.pop('status', None) != 'finished': L.die('this skin is not finished')
            L.write_json(skin.file, cfg); print('open again'); return
        if cfg.get('status') == 'finished': L.die('this skin is finished: the user has to open it again first (/skin-finish <hero>/<skin> undo)')
        if a.cmd == 'close':
            for s in steps:   # closing the skin approves the release the user was just shown
                if s['id'] == 'release_01_final' and s.get('status') == 'waiting for user': s['status'] = 'done'
            left = [s['id'] for s in steps if s.get('status') != 'done']
            if left: L.die(f'not done yet: {", ".join(left)}')
            cfg['status'] = 'finished'; L.write_json(skin.file, cfg); print('finished: nothing of this skin changes any more'); return
        one = next((s for s in steps if a.args and s['id'] == a.args[0]), None)
        if a.cmd in ('start', 'finish', 'reopen') and not one: L.die(f'no step "{a.args[0]}" in {skin.file}')
        if a.cmd == 'init':
            areas = {x.strip() for x in a.areas.split(',') if x.strip()}
            if areas - {'model', 'effects', 'sounds', 'voice'}: L.die('--areas: model, effects, sounds and voice only')
            if not steps and not areas: L.die('--areas: name what the skin changes: model, effects, sounds, voice')
            order = [s['id'] for s in CAT['steps']]; new = []
            for s in CAT['steps']:
                if s['area'] not in (areas if len(steps) > len(new) else areas | {'always'}) or any(kind(x) == s['id'] for x in steps): continue
                i = next((i for i, x in enumerate(steps) if kind(x) and order.index(kind(x)) > order.index(s['id'])), len(steps))
                new.append(dict(id=s['id'], status='todo')); steps.insert(i, new[-1])
            again = redo(steps, new); print('added:', ', '.join(s['id'] for s in new) or 'nothing, it is all there')
            if again: print('to do again:', ', '.join(s['id'] for s in again))
        elif a.cmd == 'start':
            if one['status'] == 'running': print('already running: carry on with it')
            elif one not in ready(steps): L.die(f"{one['id']} ({one['status']}) can't start now. {describe(steps)}")
            one['status'] = 'running'
        elif a.cmd == 'finish':
            if one['status'] != 'running': L.die(f"{one['id']} is {one['status']}, not running")
            if one['id'] == 'model_03_plan' and any(s['id'] == 'model_04_regions' for s in steps): L.die('the plan has no body regions yet: steps.py regions "<region>=model_a" "<region>=model_b" ... first')
            one['status'] = 'waiting for user'
            if one['id'] == 'game_01_extract': cfg['game_version'] = L.game_version(skin)   # setup_check says when Deadlock was updated since
        elif a.cmd == 'approve':
            run = [s['id'] for s in steps if s.get('status') == 'running']
            if run: L.die(f'still running: {", ".join(run)}: finish these first')
            if ready(steps): L.die(f'the wave is not complete yet. {describe(steps)}')
            w = current(steps)
            for s in steps:
                if s.get('status') == 'waiting for user' and wave(steps, s) == w: s['status'] = 'done'
        elif a.cmd == 'reopen':
            if a.small:
                ex = next((s for s in steps if s['id'] == 'model_11_final_export'), None)
                if kind(one) not in ('model_04_regions', 'model_07_gun', 'model_08_fit_pass', 'model_09_weights', 'model_10_uvs_textures'): L.die(f"--small is only for body regions, gun, fit, weights and textures, not {one['id']}")
                if not ex or not finished(ex): L.die('--small needs a finished model (model_11_final_export): reopen the step the normal way')
                what = one['id']; one = ex
            again = [one] + redo(steps, [one]); one['status'] = 'todo'; full(one)
            if not a.small and kind(one).startswith('model') and kind(one) < 'model_11':   # a small fix that was waiting is part of the normal redo now
                for s in steps:
                    if s['id'] == 'model_11_final_export' and s.get('status') == 'todo': full(s)
            if a.small: one.update(small=what, prompt='model_small_fix')
            big = sum(lane(steps, s).startswith('model') for s in again)
            print(f"{'would be ' if a.dry else ''}to do again:", ', '.join(s['id'] for s in steps if s in again), f'({len(again)} steps, {big} of them 3D work, the expensive kind)')
            if a.dry: return
        elif a.cmd == 'regions':
            old = [s for s in steps if kind(s) == 'model_04_regions']
            if not old: L.die('this skin has no region steps')
            made = [s['id'] for s in old if s['status'] != 'todo']
            if made: L.die(f'already started: {", ".join(made)}. Reopen model_03_plan first (/skin-fix)')
            i = steps.index(old[0])
            new = []
            for n, x in enumerate(a.args, 1):
                r, _, ln = x.partition('='); r = r.strip(); ln = ln.strip() or 'model_a'
                if ln not in ('model_a', 'model_b') or not re.match(r'[A-Za-z]', r): L.die(f'"{x}": write "<region>=model_a" or "<region>=model_b"')
                new.append(dict(id=f"model_04_{n}_{re.match(r'[A-Za-z]+', r)[0].lower()}", prompt='model_04_region', region=r, lane=ln, status='todo'))
            if not new: L.die('name at least one region')
            steps[:] = [s for s in steps if s not in old]; steps[i:i] = new
        elif a.cmd in ('set', 'add'):
            ks = a.args[0].split('.')
            if ks[0] in ('steps', 'schema', 'hero', 'skin', 'status'): L.die(f'{ks[0]} is not changed with set')
            vs = [value(skin, x) for x in a.args[1:]]; v = vs[0]; d = cfg
            for k in ks[:-1]:
                d = d.setdefault(k, {})
                if not isinstance(d, dict): L.die(f'{a.args[0]}: {k} is not a group')
            if isinstance(d.get(ks[-1]), dict) and not isinstance(v, dict): L.die(f'{a.args[0]} is a group, not a value')
            old = d.get(ks[-1])
            if a.cmd == 'add':
                if not isinstance(old, (list, type(None))): L.die(f'{a.args[0]} is not a list')
                v = list(old or []); v += [x for y in vs for x in (y if isinstance(y, list) else [y]) if x not in v]
            elif isinstance(old, list) and not isinstance(v, list): L.die(f'{a.args[0]} is a list: use "add {a.args[0]} VALUE [VALUE ...]", or set it to [] first')
            d[ks[-1]] = v
        L.write_json(skin.file, cfg)
    print(describe(steps) if a.cmd not in ('set', 'add') else f'{a.args[0]} = {json.dumps(v)[:300]}')


if __name__ == '__main__':
    main()
