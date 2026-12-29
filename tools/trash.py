"""Move files or folders of the workspace to the trash folder (nothing is ever deleted) and write down why.

  trash.py PATH [PATH ...] --reason "old test build"

The old relative place is kept. A name that is already taken gets .2, .3 and so on. The reason goes into the log of that skin
(TRASH_LOG.md in the skin's trash folder), or into the general log for everything else. The user empties the trash.
Refuses: released VPKs and the stage of the current release, reference/, skin.json, brief.md, SKIN.md, plan.md, progress.md, a whole skin,
and everything of a finished skin.
"""
import argparse, datetime, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L

KEEP = {'skin.json', 'brief.md', 'skin.md', 'plan.md', 'progress.md', 'releases.md'}


def place(p):
    """(absolute path, path inside the workspace, the skin it belongs to or None); dies when it must stay."""
    full = os.path.realpath(p if os.path.isabs(p) else os.path.join(L.ROOT, p)).replace('\\', '/'); root = os.path.realpath(L.ROOT).replace('\\', '/')
    if not full.lower().startswith(root.lower() + '/'): L.die(f'{p} is outside the workspace')
    rel = full[len(root) + 1:]; parts = rel.split('/')
    if not os.path.exists(full): L.die(f'{p} does not exist')
    if parts[0] in ('_trash', '.git') or len(parts) == 1 and parts[0] in ('docs', 'templates', 'tools', '.claude', 'CLAUDE.md'): L.die(f'{rel} stays where it is')
    skins = {s.lower(): s for s in L.skin_dirs()}
    if any(s.startswith(rel.lower() + '/') for s in skins) or rel.lower() in skins: L.die(f'{rel}: a whole skin is not moved with this tool')
    skin = next((s for k, s in skins.items() if rel.lower().startswith(k + '/')), None)
    if skin:
        f = os.path.join(L.ROOT, skin, 'skin.json'); c = L.read_json(f) if os.path.isfile(f) else {}; r = c.get('release') or {}
        inner = '/'.join(parts[2:]).lower()
        if c.get('status') == 'finished': L.die(f'{skin} is finished: the user has to reopen it first')
        if inner in KEEP or inner.split('/')[0] == 'reference': L.die(f'{rel} stays: it is part of the skin')
        rows = os.path.join(L.ROOT, skin, 'releases', 'releases.md'); released = L.read_text(rows).lower() if os.path.isfile(rows) else ''
        for k in ('vpk', 'stage'):
            v = L.load(skin).rel(r[k]).lower() if r.get(k) else None; mine = L.norm(full).lower()
            if v and (mine == v or v.startswith(mine + '/') or mine.startswith(v + '/')): L.die(f'{rel} belongs to the current release')
        if inner == 'releases' or inner.endswith('.vpk') and parts[-1].lower() in released: L.die(f'{rel} is a released file')
    return full, rel, skin


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+'); ap.add_argument('--reason', required=True); a = ap.parse_args()
    if not a.reason.strip(): L.die('--reason is empty')
    todo = [place(p) for p in a.paths]   # everything is checked before the first move
    for full, rel, skin in todo:
        base = os.path.join(L.ROOT, '_trash', *(skin.split('/') if skin else [])); log = os.path.join(base, 'TRASH_LOG.md')
        os.makedirs(base, exist_ok=True); dest = os.path.join(L.ROOT, '_trash', rel); n = 1; free = dest
        while os.path.exists(free): n += 1; free = f'{dest}.{n}'
        os.makedirs(os.path.dirname(free), exist_ok=True)
        try: os.rename(full, free)
        except OSError as e: L.die(f'{rel} can\'t be moved ({e.strerror}): is it open in a program?')
        with L.lock(os.path.join(base, '.log.lock')):
            old = L.read_text(log) if os.path.isfile(log) else '# Moved to the trash\n'
            L.write_text(log, old.rstrip('\n') + f'\n- {datetime.date.today()} `{rel}`: {" ".join(a.reason.split())}\n')
        print('moved to the trash:', rel)


if __name__ == '__main__':
    main()
