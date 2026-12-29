"""Start a new skin from templates/new_skin/.

  new_skin.py --hero HERO --skin SKIN [--addon ADDON] [--name "Display name"]
  new_skin.py --check --hero HERO --skin SKIN        only check the two names (changes nothing)

HERO: the hero's game id, name or model name, lowercase (haze, paige...). It is looked up in the game's own hero list, which also
gives the real model path (the folder is not the same for every hero). ADDON defaults to HERO_SKIN, one CSDK addon per skin.
Copies the template to <workspace>/HERO/SKIN/, fills in the names, then runs setup_check.py. The user's brief.md and images are kept,
and no existing file is overwritten. skin.json is written last: a run that stopped halfway can simply be started again.
"""
import argparse, difflib, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L

RESERVED = {'con', 'prn', 'aux', 'nul', *(f'{a}{i}' for a in ('com', 'lpt') for i in range(1, 10))} | L.SKIP


def other_addons(me):
    """Addon names the other skins use."""
    out = {}
    for s in L.skin_dirs():
        f = os.path.join(L.ROOT, s, 'skin.json')
        if s == me or not os.path.isfile(f): continue
        try: c = L.read_json(f).get('csdk', {})
        except ValueError: continue
        for a in [c.get('addon'), *(c.get('extra_addons') or [])]:
            if a: out[a] = s
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--hero', required=True); ap.add_argument('--skin', required=True); ap.add_argument('--addon'); ap.add_argument('--name'); ap.add_argument('--check', action='store_true')
    a = ap.parse_args(); addon = a.addon or f'{a.hero}_{a.skin}'; name = ' '.join((a.name or f'{a.hero} - {a.skin}').split())
    # everything that can be wrong is checked before the first file is written
    for v in (a.hero, a.skin, addon):
        if not re.fullmatch(r'[a-z0-9_]+', v): L.die(f'"{v}": use only lowercase letters, digits and underscores')
        if v in RESERVED: L.die(f'"{v}" is a reserved name, choose another')
    dst = os.path.join(L.ROOT, a.hero, a.skin); tpl = os.path.join(L.ROOT, 'templates', 'new_skin')
    if os.path.exists(os.path.join(dst, 'skin.json')) and not a.check: L.die(f'{dst} already has a skin.json')
    if os.path.exists(dst) and not os.path.isdir(dst): L.die(f'{dst} is a file, not a folder')
    for f in ('skin.json', 'SKIN.md', 'progress.md', 'brief.md'):
        if not os.path.isfile(os.path.join(tpl, f)): L.die(f'the template is incomplete: {f} is missing in {tpl}')
    if addon in other_addons(f'{a.hero}/{a.skin}'): L.die(f'the CSDK addon "{addon}" already belongs to another skin: choose another with --addon')
    try: rows = L.heroes()
    except (OSError, RuntimeError, KeyError) as e: L.die(f'cannot read the hero list from the game: {e}')
    hero = L.find_hero(a.hero, rows)
    if not hero:
        known = sorted({h[k] for h in rows if h['playable'] for k in ('id', 'name') if h[k]})
        L.die(f'the game has no playable hero "{a.hero}". Closest: {", ".join(difflib.get_close_matches(a.hero, known, 5, 0.4)) or "none"}. All: {", ".join(known)}')
    if a.check: print(f'ok: {a.hero} is {hero["name"] or hero["id"]}, the skin will be {a.hero}/{a.skin}'); return
    rep = {'{{HERO}}': a.hero, '{{SKIN}}': a.skin, '{{ADDON}}': addon, '{{NAME}}': name}

    def fill(v, r):
        if isinstance(v, dict): return {k: fill(x, r) for k, x in v.items()}
        if isinstance(v, list): return [fill(x, r) for x in v]
        if isinstance(v, str):
            for k, x in r.items(): v = v.replace(k, x)
        return v
    cfg = fill(L.read_json(os.path.join(tpl, 'skin.json')), rep)  # filled as data, so quotes in the name can't break the JSON
    mdir = os.path.dirname(hero['model'])
    cfg['model'].update(dir=mdir, vmdl=hero['model'], work_vmdl=hero['model'][:-5] + '_work.vmdl', ship_as=hero['model'] + '_c',
                        materials_regex=re.escape(mdir) + r'/materials/skin_\w+\.(vmat|vtex)_c')
    kept = []
    for dp, _, fns in os.walk(tpl):
        rel = os.path.relpath(dp, tpl); os.makedirs(os.path.join(dst, rel), exist_ok=True)
        for f in fns:
            out = os.path.join(dst, rel, f)
            if rel == '.' and f == 'skin.json': continue
            if os.path.exists(out): kept.append(L.norm(os.path.relpath(out, dst)))
            elif rel == '.' and f in ('SKIN.md', 'progress.md'): L.write_text(out, fill(L.read_text(os.path.join(dp, f)), rep))
            else: shutil.copy2(os.path.join(dp, f), out)
    L.write_json(os.path.join(dst, 'skin.json'), cfg)
    if kept: print('kept the existing', ', '.join(kept))
    print(f'created {L.norm(dst)}: {hero["name"] or hero["id"]}, model {hero["model"]}, CSDK addon {addon}', flush=True)
    sys.exit(subprocess.run([sys.executable, '-B', os.path.join(L.TOOLS, 'setup_check.py'), '--skin', f'{a.hero}/{a.skin}']).returncode)


if __name__ == '__main__':
    main()
