"""Install and connect everything the workflow needs. Start it with /setup, or tools/setup.ps1 (which makes the Python environment first).

  setup.ps1 --check        only look: what is there, what is missing (changes nothing)
  setup.ps1 --have nothing                        install what is missing, find all paths, build the style reference, test the tools
  setup.ps1 --have "blender=D:/Apps/Blender" csdk steam       the same, with what the user already has: NAME=PATH, or NAME if they don't know where
  setup.ps1 --only blender,csdk     some parts only (with --have): programs, game, s2v, csdk, blender, mcp, skills, paths, style, test

Names for --have: steam, deadlock, modmanager, blender, csdk, or nothing. --have is required to install: a program the user says they have
is never installed a second time; if it can't be found, setup asks where it is. The paths go to tools/defaults.local.json.
Can be run again at any time: what is already there is left alone. Every line starts with ok, installed, MISSING, NEEDS YOU or ERROR.
Sources: winget (Blender, Deadlock Mod Manager, Steam, ffmpeg, Git), GitHub releases, projects.blender.org, extensions.blender.org,
and for the CSDK the community page deadlockmodding.pages.dev. Exit code 0 when everything needed is there.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile, urllib.request, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L

PROGRAMS = [('Git', 'Git.Git', 'git'), ('ffmpeg', 'Gyan.FFmpeg', 'ffmpeg')]
BLENDER_MIN = (5, 1)
# add-ons the agents use: module name -> (label, where it comes from)
EXTENSIONS = {'mio3_uv': 'Mio3 UV', 'mesh_data_transfer': 'MeshDataTransfer', 'ftw3dforge_image_projector': 'FTW3DForge Image Projector'}
# downloaded in exactly the version that was tried, and refused if the file differs. A new version: change address and SHA-256 together.
PINNED = {'io_scene_valvesource2': ('Blender Source 2 Tools', 'https://github.com/FellOffFuji/BlenderSource2Tools/releases/download/3.3.1_2f/io_scene_valvesource2-331-2f.zip', '55e5b3a5b00c6c65669fa716253cdc0a00e08292a0598d22fbb23b2eb708faa1'),
          'robust_weight_transfer': ('Robust Weight Transfer', 'https://github.com/sentfromspacevr/robust-weight-transfer/releases/download/v1.2.0/robust-weight-transfer-v1.2.0.zip', 'e11a037c54ffd0701fb2080c4cdacb4d25f8fce1f9a1df9f3fdb5ed1653fe4bc'),
          'mcp': ('Blender MCP add-on', 'https://projects.blender.org/lab/blender_mcp/releases/download/v1.0.3/mcp-1.0.3.zip', 'a7a9da816192502e5a0a202a396444e266b47d8fc4f74ad4698048bd43040707')}
SKILLS = ['blender-asset-qa', 'blender-character-rigging', 'blender-clothing', 'blender-core', 'blender-game-optimization', 'blender-hardsurface-modeling', 'blender-retopology-uv',
          'blender-sculpting', 'blender-texture-baking', 'orthographic-registration', 'source-part-segmentation', 'sound-effects']   # part of this repository
MCP_REPO = 'https://projects.blender.org/lab/blender_mcp'; MCP_TAG = 'v1.0.3'
CSDK_PAGE = 'https://deadlockmodding.pages.dev/modding-tools/csdk-13'
CSDK_DRIVE = '1bAM-S06aLAzX6mUOVdkhCoznj7SvwMZC'   # used only if the page can't be read
CSDK_EXE = 'game/bin/win64/resourcecompiler.exe'
DEFAULTS = os.path.join(L.TOOLS, 'defaults.local.json')
HAVE = {}   # what the user says they have: name -> path, '' = they don't know where
report = []


def say(state, what, note=''):
    report.append((state, what)); print(f'{state:<10}{what}{": " + note if note else ""}', flush=True)


def refresh_path():
    """Programs installed a moment ago are found without a new terminal."""
    import winreg
    ps = []
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'), (winreg.HKEY_CURRENT_USER, 'Environment')):
        try:
            with winreg.OpenKey(root, key) as k: ps.append(os.path.expandvars(winreg.QueryValueEx(k, 'Path')[0]))
        except OSError: pass
    os.environ['PATH'] = ';'.join(ps + [os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\WinGet\Links'), os.path.expanduser(r'~\.local\bin'), os.environ['PATH']])


def run(*a, timeout=1800, **kw):
    """(exit code, output). .cmd programs such as npx are found too."""
    exe = shutil.which(a[0]) or a[0]
    try: r = subprocess.run([exe, *map(str, a[1:])], capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout, **kw)
    except (OSError, subprocess.TimeoutExpired) as e: return 1, str(e)
    return r.returncode, (r.stdout + r.stderr).decode('utf8', 'replace')


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60)


def download(url, out, sha=None):
    os.makedirs(os.path.dirname(out), exist_ok=True); part = out + '.part'
    with fetch(url) as r, open(part, 'wb') as f:
        if 'text/html' in r.headers.get('Content-Type', ''): raise RuntimeError(f'{url} gave a web page, not a file')
        size = int(r.headers.get('Content-Length') or 0); done = 0; tick = 0
        while b := r.read(1 << 20):
            f.write(b); done += len(b)
            if size > 2e8 and done * 10 // size > tick: tick = done * 10 // size; print(f'          {tick * 10} % of {size / 1e9:.1f} GB', flush=True)
    if size and done != size: raise RuntimeError(f'{url}: got {done} of {size} bytes')
    if sha and L.sha256(part) != sha: os.remove(part); raise RuntimeError(f'{url} is not the file this workflow was tried with (SHA-256 differs): not used')
    os.replace(part, out); return out


def asset(repo, rx):
    """Download address of the newest release file whose name matches rx (read from the release page: no API limit)."""
    with fetch(f'https://github.com/{repo}/releases/latest') as r: tag = r.url.rsplit('/', 1)[1]
    with fetch(f'https://github.com/{repo}/releases/expanded_assets/{tag}') as r: html = r.read().decode('utf8', 'replace')
    for h in re.findall(r'href="(/[^"]+/releases/download/[^"]+)"', html):
        if re.fullmatch(rx, h.rsplit('/', 1)[1], re.I): return 'https://github.com' + h
    raise RuntimeError(f'no file {rx} in the newest release of {repo}')


def winget(pid):
    code, out = run('winget', 'install', '--id', pid, '-e', '--silent', '--accept-package-agreements', '--accept-source-agreements', '--disable-interactivity')
    refresh_path(); return code == 0, out.strip()[-300:]


# where things are -------------------------------------------------------------------------------
def known():
    try: return L.read_json(DEFAULTS)
    except (OSError, ValueError): return {}


def declared(name, inside):
    """The path the user gave for a program, as a folder that holds `inside` (they may name the .exe, the folder, the one above it or the Steam library)."""
    p = HAVE.get(name)
    if not p: return None
    p = L.norm(p).rstrip('/'); up = [p]
    for _ in range(4): up.append(os.path.dirname(up[-1]))
    return next((L.norm(d) for d in up + sorted(glob.glob(glob.escape(p) + '/*')) + sorted(glob.glob(glob.escape(p) + '/steamapps/common/*')) + sorted(glob.glob(glob.escape(p) + '/common/*')) if d and os.path.isfile(os.path.join(d, inside))), None)


def asked(name, label):
    """The user said they have it and it isn't there: ask, never install a second one. True if that is the case."""
    if name not in HAVE: return False
    say('NEEDS YOU', label, f'you said it is at {HAVE[name]}, but it is not there: give the right path' if HAVE[name] else 'you said you have it, but it is not in the usual places: give its path')
    return True


def steam_apps(app):
    """Folder of an installed Steam game, or None."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam') as k: steam = winreg.QueryValueEx(k, 'SteamPath')[0]
    except OSError: return None
    libs = [steam]; f = os.path.join(steam, 'steamapps', 'libraryfolders.vdf')
    if os.path.isfile(f): libs += [p.replace('\\\\', '\\') for p in re.findall(r'"path"\s+"([^"]+)"', open(f, encoding='utf8', errors='replace').read())]
    for d in libs:
        m = os.path.join(d, 'steamapps', f'appmanifest_{app}.acf')
        if os.path.isfile(m):
            g = re.search(r'"installdir"\s+"([^"]+)"', open(m, encoding='utf8', errors='replace').read())
            if g: return L.norm(os.path.join(d, 'steamapps', 'common', g[1]))
    return None


def find_steam():
    import winreg
    if declared('steam', 'steam.exe'): return True
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam') as k: return os.path.isdir(winreg.QueryValueEx(k, 'SteamPath')[0])
    except OSError: return False


def find_game():
    if declared('deadlock', 'game/citadel/pak01_dir.vpk'): return declared('deadlock', 'game/citadel/pak01_dir.vpk')
    for p in (known().get('game', {}).get('root'), steam_apps(1422450)):
        if p and os.path.isfile(os.path.join(p, 'game/citadel/pak01_dir.vpk')): return L.norm(p)
    return None


def find_blender():
    def ver(p): m = re.search(r'Blender (\d+)\.(\d+)', p); return (int(m[1]), int(m[2])) if m else (0, 0)
    if HAVE.get('blender'): return next((d + '/blender.exe' for d in [declared('blender', 'blender.exe')] if d), None)
    c = [known().get('blender') or '', (steam_apps(365670) or '') + '/blender.exe'] + sorted(glob.glob(os.path.expandvars(r'%ProgramFiles%\Blender Foundation\Blender *\blender.exe')), key=ver, reverse=True)
    return next((L.norm(p) for p in c if os.path.isfile(p) and (ver(p) >= BLENDER_MIN or ver(p) == (0, 0))), None)


def find_csdk():
    if HAVE.get('csdk'): return declared('csdk', CSDK_EXE)
    c = [known().get('csdk', {}).get('root') or ''] + [f'{d}:/{n}' for d in 'CDEFGH' for n in ('Reduced_CSDK_13', 'CSDK13', 'Reduced_CSDK_13/Reduced_CSDK_13')]
    return next((L.norm(p) for p in c if p and os.path.isfile(os.path.join(p, CSDK_EXE))), None)


def find_mod_manager():
    return bool(HAVE.get('modmanager') and os.path.exists(HAVE['modmanager'])) or any(os.path.isfile(os.path.expandvars(p)) for p in (r'%LOCALAPPDATA%\Deadlock Mod Manager\deadlock-mod-manager.exe', r'%ProgramFiles%\Deadlock Mod Manager\deadlock-mod-manager.exe'))


def blender_info(*a):
    b = find_blender()
    if not b: return None
    code, out = run(b, '--background', '--python-exit-code', '1', '--python', os.path.join(L.TOOLS, 'blender_setup.py'), '--', *(a or ('list',)), timeout=300)
    m = re.search(r'^SETUP (.*)$', out, re.M); return json.loads(m[1]) if m else None


# the parts --------------------------------------------------------------------------------------
def do_programs(check):
    for name, pid, exe in PROGRAMS:
        if shutil.which(exe): say('ok', name); continue
        if check: say('MISSING', name, 'winget ' + pid); continue
        good, out = winget(pid); say('installed' if shutil.which(exe) else 'ERROR', name, '' if shutil.which(exe) else out)
    for name, pid, there in (('Steam', 'Valve.Steam', find_steam), ('Deadlock Mod Manager', 'Stormix.DeadlockModManager', find_mod_manager)):
        if there(): say('ok', name); continue
        if check: say('MISSING', name, 'winget ' + pid); continue
        if asked('steam' if name == 'Steam' else 'modmanager', name): continue
        good, out = winget(pid); say('installed' if good or there() else 'ERROR', name, '' if good or there() else out)


def do_game(check):
    g = find_game()
    if g: say('ok', 'Deadlock', g + (f' (not at {HAVE["deadlock"]} as you said, found here)' if HAVE.get('deadlock') and not declared('deadlock', 'game/citadel/pak01_dir.vpk') else '')); return
    if not check and asked('deadlock', 'Deadlock'): return
    say('NEEDS YOU', 'Deadlock', 'install it in Steam (your Steam account must have access to the game), then run /setup again')
    if not check and find_steam(): os.startfile('steam://install/1422450')


def do_s2v(check):
    d = os.path.join(L.TOOLS, 'bin', 's2v'); exe = os.path.join(d, 'Source2Viewer-CLI.exe')
    if os.path.isfile(exe): say('ok', 'Source2Viewer-CLI'); return
    if check: say('MISSING', 'Source2Viewer-CLI', 'github.com/ValveResourceFormat'); return
    with tempfile.TemporaryDirectory() as t:
        z = download(asset('ValveResourceFormat/ValveResourceFormat', r'cli-windows-x64\.zip'), t + '/s2v.zip')
        with zipfile.ZipFile(z) as f: f.extractall(d)
    code, out = run(exe, '--version'); say('installed' if code == 0 else 'ERROR', 'Source2Viewer-CLI', out.splitlines()[0] if out else '')


def do_csdk(check):
    r = find_csdk()
    if r: say('ok', 'Reduced CSDK 13', r); return
    if check: say('MISSING', 'Reduced CSDK 13', f'1.7 GB from {CSDK_PAGE}'); return
    if asked('csdk', 'Reduced CSDK 13'): return
    try:
        with fetch(CSDK_PAGE) as p: ids = re.findall(r'drive\.google\.com/file/d/([\w-]+)', p.read().decode('utf8', 'replace'))
    except OSError: ids = []
    drive = next((d for d in 'CDEFGH' if os.path.isdir(f'{d}:/') and shutil.disk_usage(f'{d}:/').free > 20e9), None)
    if not drive: say('NEEDS YOU', 'Reduced CSDK 13', 'no disk has 20 GB free: make room, then run /setup again'); return
    dst = f'{drive}:/Reduced_CSDK_13'
    if os.path.exists(dst): say('NEEDS YOU', 'Reduced CSDK 13', f'{dst} exists but has no {CSDK_EXE}: rename or remove that folder, then run /setup again'); return
    # unpacked next to its final place, so the last step is only a rename
    tmp = f'{drive}:/Reduced_CSDK_13.setup'; z = os.path.join(L.TOOLS, 'bin', 'Reduced_CSDK_13.7z')
    try:
        if not os.path.isfile(z):
            print('          downloading the CSDK (1.7 GB)', flush=True)
            download(f'https://drive.usercontent.google.com/download?id={ids[0] if ids else CSDK_DRIVE}&export=download&confirm=t', z)
        shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
        code, out = run(os.path.expandvars(r'%SystemRoot%\System32\tar.exe'), '-xf', z, '-C', tmp)
        exe = next(iter(glob.glob(glob.escape(tmp) + '/**/' + CSDK_EXE, recursive=True)), None)
        if code or not exe: raise RuntimeError('the archive could not be unpacked: ' + out[-200:])
        root = L.norm(exe)[:-len(CSDK_EXE) - 1]
        if root == L.norm(tmp): os.rename(tmp, dst)
        else: os.rename(root, dst); shutil.rmtree(tmp, ignore_errors=True)
        os.remove(z); say('installed', 'Reduced CSDK 13', dst)
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        say('NEEDS YOU', 'Reduced CSDK 13', f'the automatic download failed ({e}). The page is open: download it and unpack it to {dst}, then run /setup again')
        os.startfile(CSDK_PAGE)


def do_blender(check):
    b = find_blender()
    if not b and not check and asked('blender', 'Blender'): return
    if not b and not check: winget('BlenderFoundation.Blender'); b = find_blender(); say('installed' if b else 'ERROR', 'Blender', b or 'winget could not install it (did you answer the Windows admin question?)')
    elif b: say('ok', 'Blender', b)
    else: say('MISSING', 'Blender', 'winget BlenderFoundation.Blender')
    if not b: return
    info = blender_info()
    if not info: say('ERROR', 'Blender add-ons', 'Blender did not start in the background'); return
    if tuple(info['version'][:2]) < BLENDER_MIN: say('NEEDS YOU', 'Blender', f"version {info['version'][0]}.{info['version'][1]} is too old, {BLENDER_MIN[0]}.{BLENDER_MIN[1]} or newer is needed: update it, or run setup without naming Blender and a new one is installed next to it"); return
    want = {**{k: v for k, v in EXTENSIONS.items()}, **{k: v[0] for k, v in PINNED.items()}}; miss = [k for k in want if k not in info['addons']]
    for k in want:
        if k not in miss: say('ok', 'add-on ' + want[k])
        elif check: say('MISSING', 'add-on ' + want[k])
    if check:
        if not info['online']: say('MISSING', 'Blender online access', 'the MCP add-on starts by itself only with it')
        return
    if miss:
        if 'blender.exe' in run('tasklist', '/FI', 'IMAGENAME eq blender.exe')[1].lower():
            say('NEEDS YOU', 'Blender add-ons', 'save your work and close Blender (it would overwrite the new settings), then run /setup again'); return
        with tempfile.TemporaryDirectory() as t:
            zips = []
            for k in miss:
                try:
                    if k in EXTENSIONS: run(b, '--background', '--online-mode', '--command', 'extension', 'install', '--sync', '--enable', k, timeout=300)
                    elif k == 'mcp':
                        run(b, '--background', '--command', 'extension', 'install-file', '--repo', 'user_default', '--enable', download(PINNED[k][1], t + '/mcp.zip', PINNED[k][2]), timeout=300)
                    else: zips.append(download(PINNED[k][1], f'{t}/{k}.zip', PINNED[k][2]))
                except Exception as e: print('          ', want[k], e, flush=True)
            if zips: blender_info('install', *zips)
        info = blender_info() or info
        for k in miss: say('installed' if k in info['addons'] else 'ERROR', 'add-on ' + want[k])
    if not info['online']: info = blender_info('online') or info; say('installed' if info['online'] else 'ERROR', 'Blender online access')


def right_mcp(text):
    """Is it Blender's own server (run from its folder with uv)? Another project's server has the same name, but other tools."""
    return bool(re.search(r'--directory\b.*\bblender-mcp\b', text, re.S))


def do_mcp(check):
    """The server that lets Claude drive the open Blender window."""
    claude = shutil.which('claude'); own = os.path.join(L.ROOT, '.mcp.json')
    code, out = run('claude', 'mcp', 'get', 'blender', timeout=60, cwd=L.ROOT) if claude else (1, '')
    if code and os.path.isfile(own) and '"blender"' in L.read_text(own): code, out = 0, L.read_text(own)
    if not code and right_mcp(out): say('ok', 'Blender MCP server'); return
    if not code: say('NEEDS YOU', 'Blender MCP server', 'another server is called "blender", and the workflow needs the one from projects.blender.org. If you don\'t need the other one, remove it (claude mcp remove blender -s user) and run /setup again'); return
    if check: say('MISSING', 'Blender MCP server', MCP_REPO); return
    d = L.norm(os.path.join(L.TOOLS, 'bin', 'blender_mcp'))
    if not os.path.isfile(d + '/mcp/pyproject.toml'):
        code, out = run('git', 'clone', '--depth', '1', '--branch', MCP_TAG, MCP_REPO + '.git', d)
        if code: say('ERROR', 'Blender MCP server', out[-200:]); return
    if not shutil.which('uv'): winget('astral-sh.uv')
    code, out = run('uv', '--directory', d + '/mcp', 'sync', '--quiet')
    if code: say('ERROR', 'Blender MCP server', out[-200:]); return
    cmd = ['--directory', d + '/mcp', 'run', 'blender-mcp']
    if claude: code, out = run('claude', 'mcp', 'add', 'blender', '-s', 'user', '--', 'uv', *cmd, timeout=60)
    else: L.write_json(own, {'mcpServers': {'blender': {'command': 'uv', 'args': cmd}}}); code = 0
    say('installed' if not code else 'ERROR', 'Blender MCP server', 'restart Claude Code to use it' if not code else out[-200:])


def do_skills(check):
    miss = [n for n in SKILLS if not os.path.isfile(os.path.join(L.ROOT, '.claude', 'skills', n, 'SKILL.md'))]
    say('ERROR' if miss else 'ok', 'skills', 'missing in .claude/skills: ' + ', '.join(miss) + ' (download the workflow again)' if miss else '')
    if not L.elevenlabs_key():
        say('optional', 'ElevenLabs account', 'only for skins with generated sounds: make a key at elevenlabs.io (Developers > API keys) and write ELEVENLABS_API_KEY=<key> into the file .env in this folder yourself. Your own sound files work without it')


def do_paths(check):
    """tools/defaults.local.json from what was found. Values that already work are kept."""
    shared = L.read_json(os.path.join(L.TOOLS, 'defaults.json')); old = known(); cfg = json.loads(json.dumps(old)); cfg['_comment'] = 'Written by /setup: the paths of this computer. Private, ignored by git.'
    cs2 = steam_apps(730)
    for (a, b), v in {('game', 'root'): find_game(), ('csdk', 'root'): find_csdk(), ('cs2', 'root'): next((x for x in (old.get('cs2', {}).get('root'), cs2) if x and os.path.isdir(x)), None)}.items():
        if v: cfg.setdefault(a, {})[b] = v
    if find_blender(): cfg['blender'] = find_blender()
    full = L._merge(shared, cfg)
    left = [k for k, v in (('Deadlock', full['game']['root']), ('CSDK', full['csdk']['root']), ('Blender', full['blender'])) if not os.path.exists(v)]
    if check: say('MISSING' if left or not old else 'ok', 'paths (tools/defaults.local.json)', 'no path yet for ' + ', '.join(left) if left else ''); return
    if cfg != old: L.write_json(DEFAULTS, cfg)
    say('NEEDS YOU' if left else 'ok', 'paths (tools/defaults.local.json)', 'no path yet for ' + ', '.join(left) + ' (see above)' if left else '')
    if not os.path.isdir(full['cs2']['root']): say('optional', 'Counter-Strike 2 Workshop Tools', 'only if the CSDK ever fails to compile a model (docs/model.md)')


def do_style(check):
    code, out = run(sys.executable, '-B', os.path.join(L.TOOLS, 'style_reference.py'), 'check')
    if code == 0: say('ok', 'style reference'); return
    if check: say('MISSING', 'style reference', 'built from your game files, about 5 minutes'); return
    if not (find_game() and find_blender()): say('NEEDS YOU', 'style reference', 'needs Deadlock and Blender first'); return
    print('          building the style reference (about 5 minutes)', flush=True)
    code, out = run(sys.executable, '-B', os.path.join(L.TOOLS, 'style_reference.py'), 'build'); say('ERROR' if code else 'installed', 'style reference', out.strip().splitlines()[-1] if out.strip() else '')


def do_test(check):
    if check: return
    if not (find_game() and find_csdk()): say('NEEDS YOU', 'self-test', 'needs Deadlock and the CSDK first'); return
    code, out = run(sys.executable, '-B', os.path.join(L.TOOLS, 'selftest.py'), timeout=300); say('ERROR' if code else 'ok', 'self-test', out.strip().splitlines()[-1] if out.strip() else '')


PARTS = dict(programs=do_programs, game=do_game, s2v=do_s2v, csdk=do_csdk, blender=do_blender, mcp=do_mcp, skills=do_skills, paths=do_paths, style=do_style, test=do_test)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true'); ap.add_argument('--only', default=''); ap.add_argument('--have', nargs='+')
    a = ap.parse_args()
    if not a.check and not a.have: L.die('say first what the user already has: --have nothing, or --have "blender=D:/Apps/Blender" steam ... (names: steam, deadlock, modmanager, blender, csdk)')
    for x in a.have or []:
        n, _, p = x.partition('='); n = n.strip().lower()
        if n == 'nothing': continue
        if n not in ('steam', 'deadlock', 'modmanager', 'blender', 'csdk'): L.die(f'--have: "{n}" is not one of steam, deadlock, modmanager, blender, csdk, nothing')
        if '"' in p.strip().strip('"') or ' --' in p: L.die(f'--have {n}: the path ran into the next option. Write paths with / and without a slash at the end: "{n}=D:/Folder"')
        HAVE[n] = p.strip().strip('"').rstrip('/\\')
    only = [x.strip() for x in a.only.split(',') if x.strip()] or list(PARTS)
    if set(only) - set(PARTS): L.die(f'--only: {", ".join(PARTS)}')
    if {'game', 'csdk', 'blender'} & set(only): only.append('paths')   # what was found or installed is always written down
    refresh_path()
    for k in PARTS:
        if k not in only: continue
        try: PARTS[k](a.check)
        except Exception as e: say('ERROR', k, repr(e))   # one part that fails never stops the others
    bad = [f'{s} {w}' for s, w in report if s in ('MISSING', 'NEEDS YOU', 'ERROR')]
    print('\nready: everything is there' if not bad else f'\n{len(bad)} open: ' + '; '.join(bad)); sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
