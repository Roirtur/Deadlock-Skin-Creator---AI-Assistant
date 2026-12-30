"""Shared helpers: load a skin config, resolve its paths, hash files, read the game's VPK index.

Every tool takes a skin with --skin <hero>/<skin> (or a path to a skin.json). Values come from
tools/defaults.json, overridden by the skin's skin.json. Paths in skin.json are relative to the
skin folder unless absolute; paths in defaults.json are relative to the workspace root.
"""
import contextlib, hashlib, json, os, re, struct, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, 'reconfigure'): _s.reconfigure(encoding='utf-8', errors='replace')   # the same text in every terminal
TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)


def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def norm(p):
    return os.path.normpath(p).replace('\\', '/')


def read_text(p):
    """Text of a file, with or without a BOM (PowerShell writes one)."""
    for i in range(20):
        try:
            with open(p, encoding='utf-8-sig') as f: return f.read()
        except PermissionError:  # another process is replacing the file at this moment (Windows)
            if i == 19 or os.path.isdir(p): raise
            time.sleep(0.1)


def read_json(p):
    return json.loads(read_text(p))


def write_text(p, text):
    """Write a file in one go: a crash halfway never leaves it empty or cut."""
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.tmp_', dir=os.path.dirname(os.path.abspath(p)))
    try:
        with os.fdopen(fd, 'w', encoding='utf8', newline='\n') as f: f.write(text)
        for i in range(20):
            try: os.replace(tmp, p); break
            except PermissionError:  # another process has the file open for a moment (Windows)
                if i == 19: raise
                time.sleep(0.1)
    finally:
        if os.path.exists(tmp): os.remove(tmp)


def write_json(p, data):
    write_text(p, json.dumps(data, indent=1, ensure_ascii=False) + '\n')


@contextlib.contextmanager
def lock(path, wait=60, what='another agent'):
    """Only one process at a time holds the lock file `path`. The system frees it if that process dies."""
    import msvcrt
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = open(path, 'a+'); end = time.time() + wait
    try:
        while True:
            try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); break
            except OSError:
                if time.time() > end: die(f'{what} is still using {path} after {wait} s: try again when it is done')
                time.sleep(0.2)
        try: yield
        finally: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    finally:
        f.close()


def defaults():
    """tools/defaults.json (shared, placeholder paths) with this computer's tools/defaults.local.json on top."""
    f = os.path.join(TOOLS, 'defaults.local.json')
    if not os.path.isfile(f): raise FileNotFoundError('tools/defaults.local.json is missing: run /setup first')
    return _merge(read_json(os.path.join(TOOLS, 'defaults.json')), read_json(f))


class Skin:
    """A loaded skin.json. s.cfg is the merged dict; s.path('x') resolves against the skin folder."""

    def __init__(self, ref):
        f = ref if ref.endswith('.json') else os.path.join(ROOT, ref, 'skin.json')
        if not os.path.isabs(f) and not os.path.exists(f):
            f = os.path.join(ROOT, f)
        self.file = norm(os.path.abspath(f))
        self.dir = os.path.dirname(self.file)
        self.defaults = defaults()
        self.own = read_json(self.file)
        self.cfg = _merge(self.defaults, self.own)

    def get(self, dotted, default=KeyError):
        v = self.cfg
        for k in dotted.split('.'):
            if not isinstance(v, dict) or k not in v:
                if default is KeyError:
                    raise KeyError(f'{dotted} missing in {self.file}')
                return default
            v = v[k]
        return v

    def rel(self, p):
        """An absolute path from a path in skin.json or on the command line: absolute, relative to the skin folder, or
        starting with <hero>/<skin>/ (relative to the workspace). Never depends on the current folder."""
        if p is None: return None
        if os.path.isabs(p): return norm(p)
        q = norm(p); me = '/'.join(self.dir.split('/')[-2:]) + '/'
        return norm(os.path.join(os.path.dirname(os.path.dirname(self.dir)) if (q + '/').lower().startswith(me.lower()) else self.dir, q))

    def path(self, dotted, default=KeyError):
        """The value of a skin.json key, resolved as a path."""
        return self.rel(self.get(dotted, default))

    # machine paths -------------------------------------------------------------------------
    def tool(self, key):
        v = self.get(key)
        return norm(v if os.path.isabs(v) else os.path.join(ROOT, v))

    def game(self, key='vpk'):
        return norm(os.path.join(self.get('game.root'), self.get('game.' + key)))

    def csdk(self, key):
        return norm(os.path.join(self.get('csdk.root'), self.get('csdk.' + key)))

    def addon(self, side='content', name=None):
        """CSDK addon folder of this skin: side = content (sources) or game (compiled)."""
        return norm(os.path.join(self.csdk(side + '_addons'), name or self.get('csdk.addon')))

    def cs2_addon(self, side='game'):
        return norm(os.path.join(self.get('cs2.root'), self.get('cs2.' + side + '_addons'), self.get('cs2.addon')))


def load(argv_skin):
    return Skin(argv_skin)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def walk(d):
    """Relative paths ('/' separated) of all files under d."""
    return sorted(norm(os.path.relpath(os.path.join(a, x), d)) for a, _, fs in os.walk(d) for x in fs)


def hash_tree(d, threads=8):
    fs = walk(d)
    with ThreadPoolExecutor(threads) as e:
        return dict(zip(fs, e.map(lambda f: sha256(os.path.join(d, f)), fs)))


def run(args, **kw):
    return subprocess.run([str(a) for a in args], capture_output=True, **kw)


def vpk_index(vpk_path, filt=None):
    """All file paths in a VPK directory file (v1 or v2), read directly. filt: substring filter."""
    with open(vpk_path, 'rb') as f:  # only the file list, not the data behind it
        h = f.read(12); sig, ver, size = struct.unpack('<3I', h)
        if sig != 0x55aa1234: raise ValueError(f'not a VPK: {vpk_path}')
        b = h + f.read((16 if ver == 2 else 0) + size)
    p = 28 if ver == 2 else 12
    out = []

    def s():
        nonlocal p
        e = b.index(0, p); r = b[p:e].decode('utf8', 'replace'); p = e + 1; return r
    while (ext := s()):
        while (d := s()):
            while (n := s()):
                p += 18 + struct.unpack('<H', b[p + 4:p + 6])[0]
                f = (f'{d}/' if d != ' ' else '') + f'{n}.{ext}'
                if not filt or filt in f:
                    out.append(f)
    return out


def heroes(skin=None):
    """Heroes from the game's own heroes.vdata: [{id, name, model, card, vertical, playable}]. Cached until the game updates."""
    d = skin.cfg if skin else defaults()
    vpk = norm(os.path.join(d['game']['root'], d['game']['vpk'])); st = os.stat(vpk)
    cache = os.path.join(TOOLS, '.cache', 'heroes.json'); key = f'{st.st_size}-{int(st.st_mtime)}'
    if os.path.isfile(cache):
        c = read_json(cache)
        if c.get('key') == key: return c['heroes']
    exe = d['s2v'] if os.path.isabs(d['s2v']) else os.path.join(ROOT, d['s2v'])
    with tempfile.TemporaryDirectory(prefix='heroes_') as tmp:
        r = run([exe, '-i', vpk, '-f', 'scripts/heroes.vdata', '-o', tmp.replace('\\', '/') + '/', '-d', '-q'])
        f = [os.path.join(a, x) for a, _, fs in os.walk(tmp) for x in fs if x.startswith('heroes.vdata')]
        if r.returncode or not f: raise RuntimeError('Source2Viewer-CLI could not read scripts/heroes.vdata: ' + (r.stdout + r.stderr).decode(errors='replace')[-300:])
        t = read_text(f[0])
    parts = re.split(r'\n\t(hero_\w+) = *\n', t); out = []
    for hid, body in zip(parts[1::2], parts[2::2]):
        def g(k):
            m = re.search(r'\n\t\t' + k + r' = (?:\w+:)?"?([^"\n]*)', body); return m[1] if m else ''
        img = lambda k: g(k).replace('file://{images}/', 'panorama/images/').replace('.psd', '_psd.vtex_c')
        if not g('m_strModelName'): continue
        out.append(dict(id=hid[5:], name=os.path.basename(g('m_strLogoImageEnglish')).split('.')[0], model=g('m_strModelName'),
                        card=img('m_strIconHeroCard'), vertical=img('m_strTopBarVertical'),
                        playable=g('m_eHeroDevelopmentState') == 'EHeroDevState_Release' and g('m_bDisabled') != 'true' and g('m_bInDevelopment') != 'true'))
    if not any(h['playable'] for h in out): raise RuntimeError('heroes.vdata was read, but no playable hero was found: its format changed')
    write_json(cache, dict(key=key, heroes=out)); return out


def find_hero(name, rows):
    """The hero called `name`: its game id, display name or model name (haze, bookworm = paige, dynamo...)."""
    for k in (lambda h: h['id'], lambda h: h['name'], lambda h: os.path.basename(h['model'])[:-5]):
        hit = [h for h in rows if h['playable'] and k(h) == name]
        if hit: return hit[0]
    return None


SKIP = {'_trash', 'docs', 'templates', 'tools', 'style_reference'}


def skin_dirs():
    """Every <hero>/<skin> folder of the workspace that has a skin.json or a brief.md."""
    out = []
    for h in sorted(os.listdir(ROOT)):
        if h in SKIP or h.startswith('.') or not os.path.isdir(os.path.join(ROOT, h)): continue
        for s in sorted(os.listdir(os.path.join(ROOT, h))):
            if any(os.path.isfile(os.path.join(ROOT, h, s, f)) for f in ('skin.json', 'brief.md')): out.append(f'{h}/{s}')
    return out


def long_paths():
    """True if Windows is set up for paths over 259 characters."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\FileSystem') as k:
            return bool(winreg.QueryValueEx(k, 'LongPathsEnabled')[0])
    except OSError: return False


def compiled(p):
    """The compiled name of a source name: x.wav -> x.vsnd_c, x.vpcf -> x.vpcf_c; a compiled name stays."""
    stem, ext = os.path.splitext(p)
    if p.startswith('panorama/images/') and ext in ('.png', '.psd'): return f'{stem}_{ext[1:]}.vtex_c'
    return p if ext.endswith('_c') else stem + '.vsnd_c' if ext in ('.wav', '.mp3') else p + '_c' if ext else p


def game_index(skin):
    """Lowercased paths of the game VPK and the engine core VPK (references may resolve from either)."""
    return {p.lower() for k in ('vpk', 'core_vpk') if skin.get('game.' + k, None) for p in vpk_index(skin.game(k))}


def game_version(skin):
    """Version of the installed Deadlock, or None."""
    f = os.path.join(os.path.dirname(skin.game('vpk')), 'steam.inf'); m = re.search(r'ClientVersion=(\d+)', read_text(f)) if os.path.isfile(f) else None
    return m[1] if m else None


def loops(skin, stems):
    """{game path without extension: True, False, or None when the game has no such sound}: does the game's own file loop? Its name doesn't tell."""
    def one(s):
        r = run([skin.tool('s2v'), '-i', skin.game('vpk'), '-f', s + '.vsnd_c', '-b', 'DATA'], timeout=60)
        m = re.search(r'Loop\s*Start[^\d-]+(-?\d+)', r.stdout.decode('utf8', 'replace'), re.I); return int(m[1]) >= 0 if m else None
    with ThreadPoolExecutor(4) as e: return dict(zip(stems, e.map(one, stems)))


def elevenlabs_key():
    """The user's own key: the variable ELEVENLABS_API_KEY, or that line in the file .env of the workspace. Never print it."""
    k = os.environ.get('ELEVENLABS_API_KEY')
    f = os.path.join(ROOT, '.env')
    if not k and os.path.isfile(f):
        m = re.search(r'^\s*(?:export\s+)?ELEVENLABS_API_KEY\s*=\s*["\']?([^"\'\s#]+)', read_text(f), re.M); k = m and m[1]
    return k or None


def never_edit(skin, path):
    """True if a game path is one of effects.never_edit (full game paths without extension, matched as a prefix)."""
    names = skin.get('effects.never_edit', None) or []
    return any(path.lower().startswith(n.lower()) for n in ([names] if isinstance(names, str) else names) if n)


def die(msg):
    print('ERROR:', msg, file=sys.stderr); sys.exit(1)
