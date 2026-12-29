"""Who uses each of the hero's sound files? Run before replacing any sound.

  shared.py --skin H/S --evt DIR [--stage DIR] [--out map.json]

DIR: game data extracted with
  vpk.py extract --skin H/S --filter soundevents/,scripts/abilities.vdata --out DIR --decompile
The hero's files are the game paths matching sounds.hero_regex in skin.json. For each one the report lists
the events that play it in the hero's own event file (sounds.hero_events) and every OTHER event file that
uses it (other heroes, items, shared). A file with an 'other' entry is shared: do not replace it without
permission. Files no event plays are listed as never played. Also prints the abilities.vdata entries that
use the hero's events (sounds.event_prefix).
"""
import argparse, glob, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import skinlib as L


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--evt', required=True); ap.add_argument('--stage'); ap.add_argument('--out')
    a = ap.parse_args(); skin = L.load(a.skin)
    evt = skin.rel(a.evt); own = skin.get('sounds.hero_events'); prefix = skin.get('sounds.event_prefix')
    ev = {}
    for f in glob.glob(os.path.join(evt, 'soundevents/**/*.vsndevts'), recursive=True):
        cur = None; rel = L.norm(os.path.relpath(f, os.path.join(evt, 'soundevents')))
        for line in open(f, encoding='utf8', errors='replace'):
            m = re.match(r'^\t("?)([\w.\-]+)\1 = *$', line)
            if m: cur = (rel, m.group(2))
            for s in re.findall(r'sounds/[\w/.\-]+?\.vsnd', line): ev.setdefault(s[:-5].lower(), []).append(cur)
    if not ev: L.die(f'no sound events in {evt}/soundevents: extract them first (see --help)')
    idx = {p[:-7] for p in L.vpk_index(skin.game('vpk')) if p.startswith('sounds/') and p.endswith('.vsnd_c')}
    hero = sorted(p for p in idx if re.search(skin.get('sounds.hero_regex'), p))
    stage = skin.rel(a.stage) if a.stage else skin.path('release.stage', None)
    ours = {f[:-7] for f in L.walk(stage) if f.endswith('.vsnd_c')} if stage and os.path.isdir(stage) else set()
    out = {}
    for p in hero:
        u = sorted(set(ev.get(p.lower(), [])))
        out[p] = dict(in_stage=p in ours, events=[x[1] for x in u if x[0] == own], other=[x for x in u if x[0] != own])
    if a.out: L.write_json(skin.rel(a.out), out)
    print(f'hero files {len(hero)}, in stage {len(ours & set(hero))}')
    print('SHARED (used outside the hero event file):')
    for p, d in out.items():
        if d['other']: print('  ', p, 'IN STAGE' if d['in_stage'] else '', d['events'], d['other'])
    print('NEVER PLAYED:')
    for p, d in out.items():
        if not d['events'] and not d['other']: print('  ', p, 'IN STAGE' if d['in_stage'] else '')
    ab = os.path.join(evt, 'scripts/abilities.vdata')
    if os.path.exists(ab):
        cur = None
        for line in open(ab, encoding='utf8', errors='replace'):
            m = re.match(r'^\t(\w+) = *$', line); cur = m.group(1) if m else cur
            for e in re.findall(r'soundevent:"(' + re.escape(prefix) + r'[\w.]+)"', line): print('ability', cur, e)


if __name__ == '__main__':
    main()
