"""Put a build of the skin into the game, or take it out again. Touches only the file this tool put there itself.

  install.py install --skin H/S --vpk releases/<hero>_<skin>_v1b.vpk     copy it into the game's addons folder
  install.py remove  --skin H/S                                          take it out
  install.py status  --skin H/S                                          what is installed, and which other mods change the same files

The VPK goes into a free pakNN_dir.vpk slot, counted down from 99, so it stays clear of the slots Deadlock Mod Manager hands out.
Installing a newer build replaces the skin's own older one. Other mods, gameinfo.gi and Mod Manager's list are never changed.
Close the game first: it keeps its VPK files open. For daily use, remove the test copy and import the release into Mod Manager.
"""
import argparse, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L

REC = os.path.join(L.TOOLS, '.cache', 'installed.json')


def slots(d):
    return {int(m[1]): f for f in os.listdir(d) for m in [re.fullmatch(r'pak(\d\d)_dir\.vpk', f, re.I)] if m}


def mod_manager_slots(d):
    """Slots Mod Manager has written down, even if the file is away at the moment."""
    f = os.path.join(d, '.dmm.json')
    if not os.path.isfile(f): return set()
    try: return {int(n) for n in re.findall(r'pak(\d\d)_dir\.vpk', json.dumps([m.get('currentVpks') for m in L.read_json(f).get('mods', {}).values()]))}
    except (ValueError, AttributeError): return set()


def ours(d, r):
    """The file we installed, also if Mod Manager renamed it: same size and SHA-256. None if it is gone or was changed."""
    if not r: return None
    for f in sorted(slots(d).values(), key=lambda f: f != r['file']):
        p = os.path.join(d, f)
        if os.path.getsize(p) == r['size'] and L.sha256(p) == r['sha256']: return p
    return None


def clashes(d, mine):
    """Other installed mods that hold some of the same game files (only their slot and the number of files)."""
    want = {x.lower() for x in L.vpk_index(mine)}; out = []
    for _, f in sorted(slots(d).items()):
        p = os.path.join(d, f)
        if os.path.abspath(p) == os.path.abspath(mine): continue
        try: n = sum(x.lower() in want for x in L.vpk_index(p))
        except Exception: continue
        if n: out.append(f'{f} ({n} files)')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['install', 'remove', 'status']); ap.add_argument('--skin', required=True); ap.add_argument('--vpk')
    ap.add_argument('--test-game-closed', action='store_true', help=argparse.SUPPRESS)
    a = ap.parse_args(); skin = L.load(a.skin); me = f"{skin.get('hero')}/{skin.get('skin')}"
    d = L.norm(os.path.join(skin.get('game.root'), skin.get('game.addons'))); game = os.path.dirname(d)
    if a.cmd != 'status' and not a.test_game_closed:
        run = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq deadlock.exe'], capture_output=True, text=True, errors='replace').stdout.lower()
        if 'deadlock.exe' in run: L.die('Deadlock is running: close it, then try again')
    with L.lock(REC + '.lock'):
        rec = L.read_json(REC) if os.path.isfile(REC) else {}; r = rec.get(me)
        old = ours(d, r) if os.path.isdir(d) else None
        if a.cmd == 'status':
            if not old: print(f'{me}: not installed by this tool'); return
            print(f'{me}: {r["from"]} is installed as {os.path.basename(old)}'); c = clashes(d, old)
            if c: print('other mods that change the same files (turn them off in Mod Manager if the skin does not show):', ', '.join(c))
            return
        if a.cmd == 'remove':
            if not old: print(f'{me}: nothing of ours is installed')
            else:
                try: os.remove(old)
                except PermissionError: L.die(f'{old} is in use: close Deadlock and Deadlock Mod Manager, then try again')
                print('removed', os.path.basename(old))
            rec.pop(me, None); L.write_json(REC, rec); return
        if not a.vpk: L.die('--vpk is required')
        src = skin.rel(a.vpk)
        if not os.path.isfile(src): L.die(f'VPK missing: {src}')
        try: empty = not L.vpk_index(src)
        except Exception as e: L.die(f'{src} is not a readable VPK: {e}')
        if empty: L.die(f'{src} is empty')
        if not os.path.isdir(game): L.die(f'game folder missing: {game}')
        os.makedirs(d, exist_ok=True)
        if old: dst = old
        else:
            used = set(slots(d)) | mod_manager_slots(d); n = next((n for n in range(99, 0, -1) if n not in used), None)
            if n is None: L.die('all 99 addon slots are in use: remove a mod in Deadlock Mod Manager first')
            dst = os.path.join(d, f'pak{n:02d}_dir.vpk')
        tmp = os.path.join(d, f'skin_{me.replace("/", "_")}.unfinished'); sha = L.sha256(src)
        try:
            shutil.copyfile(src, tmp)
            if L.sha256(tmp) != sha: L.die('the copy differs from the VPK: disk problem?')
            os.replace(tmp, dst)
        except PermissionError: L.die(f'{dst} is in use: close Deadlock and Deadlock Mod Manager, then try again')
        finally:
            if os.path.exists(tmp): os.remove(tmp)
        rec[me] = {'file': os.path.basename(dst), 'size': os.path.getsize(src), 'sha256': sha, 'from': os.path.basename(src)}
        L.write_json(REC, rec)
        print(f'installed {os.path.basename(src)} as {os.path.basename(dst)}'); c = clashes(d, dst)
        if c: print('other mods change the same files, turn them off in Mod Manager if the skin does not show:', ', '.join(c))
        gi = os.path.join(game, 'gameinfo.gi')
        if os.path.isfile(gi):
            with open(gi, encoding='utf8', errors='replace') as f: text = f.read()
            if not re.search(r'^\s*Game\s+"?citadel/addons', text, re.M):
                print('NOTE: the game does not load addons yet: start Deadlock once from Deadlock Mod Manager, it turns them on')


if __name__ == '__main__':
    main()
