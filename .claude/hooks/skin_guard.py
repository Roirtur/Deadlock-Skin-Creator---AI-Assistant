"""Keeps an agent that works on one skin away from every other custom skin, so its work is never a copy of an older one.

Runs as a hook (.claude/settings.json), for the main session and all its subagents:
- UserPromptSubmit: the user's own /skin-new, /skin-next, /skin-fix, /skin-status, /skin-finish or /skin-open command sets this session's skin.
  /skin-unlock (typed by the user) turns the guard off for this session, for work on the workflow itself. Claude can't do either.
- PreToolUse: refuses a tool call that reads, lists or searches another skin's folder, its CSDK addon, _trash/, the mods
  installed in the game or Deadlock Mod Manager's store. Without a skin set, all custom skins are closed.

It reads paths, wildcards and recursive searches in the tool call. It is a strict fence for an agent that works normally, not a
sandbox: a path that a program builds while it runs can't be seen here.
"""
import fnmatch, glob, json, os, re, shlex, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace('\\', '/')
STATE = ROOT + '/.claude/state/skin_guard'
SKIP = {'_trash', 'docs', 'templates', 'tools', 'style_reference'}
OPEN = ('docs', 'templates', 'tools', 'style_reference', '.claude')   # always free to search
SEARCH = {'grep', 'egrep', 'fgrep', 'rg', 'ag', 'select-string', 'sls', 'findstr'}
DEEP = {'find', 'tree', 'du', 'rg', 'ag', 'fd'}
LISTS = {'ls', 'dir', 'gci', 'get-childitem', 'cp', 'copy', 'copy-item', 'mv', 'move', 'move-item', 'robocopy', 'xcopy', 'tar', 'zip', 'rsync', 'compress-archive',
         'cat', 'type', 'gc', 'get-content', 'cd', 'pushd', 'set-location', 'sl', 'head', 'tail', 'less', 'more', 'bat', 'explorer', 'start', 'ii', 'invoke-item', 'wc', 'stat'}
COMMAND = re.compile(r'^\s*/(skin-(?:new|next|fix|status|open|finish|unlock))\b(.*)', re.S)
NO_TRASH = re.compile(r'''(?:--exclude(?:-dir)?[= ]|(?:-not|!) -path |:!|:\(exclude\)|(?:-g|--i?glob)[= ]!)['"]?(?:\./|\*/|\*\*/)?_trash(?:/\*{1,2})?(?![\w/])''')   # a search that leaves it out
NAME = re.compile(r'(?<![\w/\\.-])([a-z0-9_]+)/([a-z0-9_]+)(?![\w/\\.-])')


def skins():
    """{hero/skin: its addon names} for every custom skin of the workspace."""
    out = {}
    for h in os.listdir(ROOT):
        if h in SKIP or h.startswith('.') or not os.path.isdir(f'{ROOT}/{h}'): continue
        for s in os.listdir(f'{ROOT}/{h}'):
            d = f'{ROOT}/{h}/{s}'
            if not (os.path.isfile(d + '/skin.json') or os.path.isfile(d + '/brief.md')): continue   # any other folder is not a skin
            names = set()
            try:
                with open(d + '/skin.json', encoding='utf-8-sig') as f: c = json.load(f)
                names = {c.get('csdk', {}).get('addon'), c.get('cs2', {}).get('addon'), *(c.get('csdk', {}).get('extra_addons') or [])}
            except (OSError, ValueError, AttributeError): pass
            out[f'{h}/{s}'.lower()] = {n.lower() for n in names if n}
    return out


def state_file(sid): return f"{STATE}/{re.sub(r'[^A-Za-z0-9_-]', '_', sid or 'none')}.json"


def get(sid):
    try:
        with open(state_file(sid), encoding='utf8') as f: return json.load(f)
    except (OSError, ValueError): return {}


def put(sid, st):
    os.makedirs(STATE, exist_ok=True)
    for f in glob.glob(STATE + '/*.json'):
        if time.time() - os.path.getmtime(f) > 60 * 86400: os.remove(f)
    with open(state_file(sid), 'w', encoding='utf8') as f: json.dump(st, f)


def open_skins():
    """Skins that have steps left (what /skin-next without a name can mean)."""
    out = []
    for s in skins():
        try:
            with open(f'{ROOT}/{s}/skin.json', encoding='utf-8-sig') as f: c = json.load(f)
        except (OSError, ValueError): continue
        if c.get('status') != 'finished' and any(x.get('status') != 'done' for x in c.get('steps') or []): out.append(s)
    return out


def on_prompt(ev):
    text = ev.get('prompt') or ''
    m = COMMAND.match(text) or re.search(r'<command-name>\s*/?(skin-(?:new|next|fix|status|open|finish|unlock))\s*</command-name>(?:.*?<command-args>(.*?)</command-args>)?', text, re.S)
    if not m: return
    sid = ev.get('session_id'); st = get(sid)
    if m[1] == 'skin-unlock': put(sid, dict(st, unlocked=True)); print('Skin guard: off for this session (the user unlocked it).'); return
    if st.pop('unlocked', None): put(sid, st); print('Skin guard: on again.')   # skin commands never run unlocked
    args = m[2] or ''
    if m[1] == 'skin-fix': args = re.sub(r'"[^"]*"|“[^”]*”', ' ', args)   # words inside the feedback never choose the skin
    names = [f'{a}/{b}' for a, b in NAME.findall(args.lower().replace('\\', '/')) if a not in SKIP]
    if m[1] != 'skin-new':
        typed, names = names, [n for n in names if n in skins()]
        if m[1] in ('skin-fix', 'skin-next'): typed = [n for n in typed if os.path.isdir(f"{ROOT}/{n.split('/')[0]}")]   # "front/back" in the user's words is no skin
        if typed and not names:
            print(f'Skin guard: there is no skin {typed[0]}, ' + (f"this session stays on {st['skin']}" if st.get('skin') else 'so none was opened') + f'. Tell the user; the skins are: {", ".join(skins()) or "none yet"}.'); return
    if not names and m[1] == 'skin-new':
        print('Skin guard: no skin chosen. Write /skin-new <hero>/<skin> with only lowercase letters, digits and _ (my_skin, not my-skin). Tell the user, start nothing.'); return
    if not names and st.get('skin'): print(f"Skin guard: this session works on {st['skin']}."); return
    if not names: names = open_skins()
    if len(names) != 1:
        if m[1] == 'skin-status': return
        print('Skin guard: no skin chosen (' + ('none is open' if not names else 'several are open: ' + ', '.join(names)) + '). Ask the user to name it, e.g. /skin-open <hero>/<skin>.'); return
    old = st.get('skin')
    put(sid, dict(skin=names[0]))
    print(f"Skin guard: this session works on {names[0]}. All other custom skins are closed to you and your subagents; don't look for ways around it."
          + (f' It worked on {old} before: tell the user to /clear first, so that skin does not influence this one.' if old and old != names[0] else ''))


class Refused(Exception): pass


def norm(p):
    p = p.strip('"\'').replace('\\', '/')
    p = re.sub(r'^/(?:mnt/|cygdrive/)?([a-zA-Z])(?=/|$)', r'\1:', p)
    return re.sub(r'/+', '/', p)


def absolute(p, cwd):
    p = norm(os.path.expandvars(os.path.expanduser(p)))
    if not re.match(r'[A-Za-z]:', p): p = cwd.rstrip('/') + '/' + p
    return os.path.normpath(p).replace('\\', '/').lower()


def segments(text):
    """The commands of a shell line as word lists, with quotes respected."""
    text = re.sub(r'\\(["\'`$])', "'", text) if '\\"' in text else text
    text = text.replace('\\', '/')
    try:
        lex = shlex.shlex(text, posix=True, punctuation_chars=';|&()<>\n'); lex.whitespace = ' \t\r'; lex.whitespace_split = True; lex.commenters = ''
        words = list(lex)
    except ValueError:  # quotes that don't pair up: split on spaces only
        words = [w.strip('"\'') for w in re.split(r'[ \t\r]+|([;|&()<>\n]+)', text) if w]
    out = [[]]
    for w in words:
        if re.fullmatch(r'[;|&()<>\n]+', w): out.append([])
        elif w not in ('{', '}'): out[-1].append(w)
    return [s for s in out if s]


class Guard:
    def __init__(self, active):
        self.active = active; self.root = ROOT.lower(); all_ = skins()
        self.others = [s for s in all_ if s != active]
        mine = all_.get(active, set())
        self.addons = {n for s in self.others for n in all_[s]} - mine
        self.dirs = [f'{self.root}/{s}' for s in self.others]
        extra = []
        try:
            with open(ROOT + '/tools/defaults.json', encoding='utf-8-sig') as f: d = json.load(f)
            with open(ROOT + '/tools/defaults.local.json', encoding='utf-8-sig') as f:   # this computer's paths
                for k, v in json.load(f).items(): d[k] = {**d[k], **v} if isinstance(v, dict) and isinstance(d.get(k), dict) else v
            extra.append(os.path.join(d['game']['root'], d['game'].get('addons', 'game/citadel/addons')))
            for k in ('csdk', 'cs2'):
                for side in ('content_addons', 'game_addons'): self.dirs += [norm(f"{d[k]['root']}/{d[k][side]}/{n}").lower() for n in self.addons]
        except (OSError, ValueError, KeyError): pass
        for v in ('LOCALAPPDATA', 'APPDATA'):
            if os.environ.get(v): extra.append(os.environ[v] + '/dev.stormix.deadlock-mod-manager')
        self.dirs += [norm(x).lower().rstrip('/') for x in extra]; self.trash = self.root + '/_trash'
        self.deep = self.dirs + ([self.trash] if os.path.isdir(ROOT + '/_trash') else [])   # what a search through the workspace would run into

    def no(self, what): raise Refused(what)

    def path(self, p, deep=False, listing=False, skip_trash=False):
        """Refuse an absolute path in a closed place, or (deep) a search that would run through one."""
        for d in self.dirs:
            if p == d or p.startswith(d + '/'): self.no(p)
        if p == self.trash or p.startswith(self.trash + '/'):
            mine = f'{self.trash}/{self.active}' if self.active else None
            if not mine or not (p == mine or p.startswith(mine + '/')): self.no(p)
        if re.fullmatch(re.escape(self.root) + r'/reorg_manifest[^/]*', p): self.no(p)
        if deep and any(d.startswith(p.rstrip('/') + '/') for d in self.deep if not (skip_trash and d == self.trash)):
            self.no(f'a search through {p} (it would run through other skins: name your skin folder, docs/, tools/ or another folder instead)')
        if listing and p != self.root and p.startswith(self.root + '/') and any(d.startswith(p + '/') for d in self.dirs[:len(self.others)]):
            self.no(p)

    def wild(self, pat, cwd):
        """A path with wildcards: refuse it if it reaches into a closed folder."""
        p = absolute(pat, cwd); parts = p.split('/')
        for d in self.dirs + [self.trash]:
            ds = d.split('/')
            for i, part in enumerate(parts):
                if part == '**': self.no(f'{pat} (reaches other skins)')
                if i >= len(ds): self.no(f'{pat} (reaches other skins)')
                if not fnmatch.fnmatchcase(ds[i], part): break
            else:
                if len(parts) >= len(ds): self.no(f'{pat} (reaches other skins)')

    def raw(self, text):
        """Another skin named anywhere in a command or script."""
        t = NO_TRASH.sub(' ', re.sub(r'[\\/]+', '/', text).lower())
        for s in self.others:
            if re.search(r'(?<![\w-])' + re.escape(s) + r'(?![\w-])', t): self.no(s)
            h, n = s.split('/')
            if re.search(r'''(?<![\w-])%s['"]\s*[,/]\s*['"]?%s(?![\w-])''' % (re.escape(h), re.escape(n)), t): self.no(s)
        for n in self.addons:
            if re.search(r'_addons/' + re.escape(n) + r'(?![\w-])', t) or re.search(r'(?<![\w-])' + re.escape(n) + r'(?![\w-])', t) and '_' in n: self.no(f'the CSDK addon {n}')
        for d in self.dirs[len(self.others):]:
            if d in t or re.sub(r'^([a-z]):', r'/\1', d) in t: self.no(d)
        if 'dev.stormix.deadlock-mod-manager' in t: self.no("Deadlock Mod Manager's store")
        for m in re.finditer(r'(?<![\w-])_trash(/[\w./*-]*)?', t):
            if not self.active or not re.match(r'/' + re.escape(self.active) + r'(?![\w-])', m[1] or ''): self.no('_trash/ (yours is _trash/<hero>/<skin>/)')
        if 'prompt_examples' in t: self.no('prompts of an older skin')

    def at_home(self, expr, text, cwd):
        """Is this piece of code surely a folder in the open skin or a free folder: 'haze/one/work', Path('...'), or a name that is only ever set to such a text?"""
        if len(text) > 12000 or re.search(r'chdir|setattr|globals|exec\(|eval\(', text): return False   # long code: only the strict rules, so this hook stays fast
        lit = r"""[rR]?(['"])([^'"\n]+)\1"""; e = expr.strip(); m = re.fullmatch(r'(?:pathlib\.)?Path\((.*)\)', e)
        if m: e = m[1].strip()
        m = re.fullmatch(lit, e)
        if m:
            p = absolute(m[2], cwd)
            return '..' not in m[2] and any(p == f or p.startswith(f + '/') for f in [f'{self.root}/{x}' for x in ((self.active,) if self.active else ()) + OPEN])
        if not re.fullmatch(r'[A-Za-z_]\w*', e): return False
        sets = re.findall(r'(?<![\w.])' + e + r'\s*(?:=(?!=)|:=|\+=|/=|,[^=\n;()]*=(?!=))', text); plain = re.findall(r'(?:^|[;\n])\s*' + e + r'\s*=(?!=)\s*([^;\n#]+)', text)
        if not plain or len(sets) != len(plain) or re.search(r'\bfor\b(?:(?!\bin\b)[^:]){0,300}?\b' + e + r'\b|[(\[][^()\[\]=]{0,200}\b' + e + r'\b[^()\[\]=]{0,200}[)\]]\s*=(?!=)|\bas\s+' + e + r'\b|\bdef\b[^)]{0,300}\b' + e + r'\b|\blambda\b[^:\n]*\b' + e + r'\b|,\s*' + e + r'\s*=', text): return False
        return all(not re.fullmatch(r'(?:Path\()?\s*' + e + r'\s*\)?', x.strip()) and self.at_home(x, text, cwd) for x in plain)

    def anchored(self, q, before, after, text, cwd):
        """Does the code around the pattern q put it below a folder that is at_home? before, after: the line around it."""
        if len(text) > 12000: return False
        one = r"""((?:pathlib\.)?(?:Path\()?\s*(?:[rR]?(?:'[^'\n]*'|"[^"\n]*")|[A-Za-z_]\w*)\s*\)?)"""
        for rx in (r'(?<![\w.\])/+])' + one + r'\s*\.r?glob\(\s*$', r'\bi?glob\(\s*' + one + r'\s*\+\s*$', r'\bi?glob\(\s*os\.path\.join\(\s*' + one + r"""\s*,(?:\s*'[^'\n./\\:][^'\n:]*'\s*,|\s*"[^"\n./\\:][^"\n:]*"\s*,)*\s*$"""):
            m = re.search(rx, before)
            if m and before.rstrip().endswith('+') and q[0] not in '\\/':   # folder + '**': without a / between them it also means haze/one2
                e = m[1].strip(); ends = [e] if e[-1] in '\'"' else re.findall(r'(?<![\w.])' + re.escape(e) + r'\s*=\s*([^;\n#]+)', text)
                if not ends or not all(re.search(r'[\\/][\'"]\s*$', x) for x in ends): continue
            if m and self.at_home(m[1], text, cwd): return True
        m = re.match(r'[^()\n]*\broot_dir\s*=\s*' + one + r'\s*[,)]', after)
        return bool(m and re.search(r'\bi?glob\(\s*$', before) and self.at_home(m[1], text, cwd))

    def walks_at_home(self, text, cwd):
        """Every call that walks folders starts in a folder that is at_home."""
        if re.search(r'\brglob\b|\biterdir\b', text): return False
        calls = re.findall(r'\b(?:walk|listdir|scandir)\b(\(\s*[^(),\n]*(?:\([^()\n]*\))?\s*[,)])?', text)
        return bool(calls) and all(c and self.at_home(c[1:-1], text, cwd) for c in calls)

    def script(self, text, cwd):
        """Code (python, bpy...) inside a tool call: names and wildcards in its strings."""
        self.raw(text)
        for m in re.finditer(r'''["']([^"'\n*?]*[*?][^"'\n]*)["']''', text):
            q = m[1]; a = text.rfind('\n', 0, m.start()) + 1; z = (text + '\n').index('\n', m.end())
            before = text[a:m.start()]; f = re.match(r'\{([A-Za-z_]\w*)\}[\\/][^{}]*$', q)
            if f and '..' not in q and re.search(r'(?<!\w)[rR]?[fF][rR]?$', before) and self.at_home(f[1], text, cwd): continue   # f'{own folder}/**/*.wav'
            if '..' not in q and not re.match(r'[A-Za-z]:', q) and (q[0] not in '\\/' or before.rstrip().endswith('+')) and self.anchored(q, before, text[m.end():z], text, cwd): continue   # Path(own folder).glob('**/*.wav')
            if '**' in q and '{' in q and ('/' in q or '\\' in q): self.no(f'{q} (start it from your skin folder, written out)')
            if '/' in q or '\\' in q: self.wild(q, cwd)
        if re.search(r'os\.walk|rglob|os\.listdir|scandir|iterdir', text):
            own = self.walks_at_home(text, cwd)
            for q in re.findall(r'''["']([^"'\n]+)["']''', text):
                if own and re.fullmatch(r'[\\/]+', q): continue   # only a separator
                p = absolute(q, cwd)
                if p == self.root or p == cwd.lower() == self.root or any(d.startswith(p + '/') for d in self.dirs[:len(self.others)]): self.no(f'a walk through {q}')

    def shell(self, text, cwd):
        self.raw(text)
        # text handed to a program (heredocs, PowerShell here-strings) is code, not shell: only the names and strings in it count
        for rx in (r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*(?=\r?\n|$)", r"@(['\"])()\r?\n(.*?)\r?\n\1@"):
            for m in re.finditer(rx, text, re.S): self.script(m[3], cwd)
            text = re.sub(rx, ' ', text, flags=re.S)
        for seg in segments(text):
            while seg and re.fullmatch(r'\w+=\S*|sudo|command|time|then|do|else|\$\w+|=|\.', seg[0]): seg = seg[1:]
            if not seg: continue
            verb = os.path.basename(seg[0]).lower().removesuffix('.exe'); args = seg[1:]
            skip = bool(NO_TRASH.search(' '.join(seg)))
            if verb in LISTS: args = [x for i, x in enumerate(args) if not (i and re.fullmatch(r'-(filter|include|exclude)', args[i - 1], re.I) and '/' not in x)]   # a file name filter, not a path
            flags = [x for x in args if x.startswith('-')]; words = [x for x in args if not x.startswith('-')]
            low = [f.lower() for f in flags]; known = verb in LISTS | SEARCH | DEEP
            if verb == 'git' and words[:1] == ['grep']: continue   # git only knows the shared workflow files
            if re.match(r'(python|py|node|perl|bash|sh|powershell|pwsh)', verb):
                code = [args[i + 1] for i, x in enumerate(args[:-1]) if x.lower() in ('-c', '-e', '-command')]
                for c in code: self.shell(c, cwd) if re.match(r'(bash|sh|powershell|pwsh)', verb) else self.script(c, cwd)
                words = [w for w in words if w not in code]
            if verb in SEARCH and not any(f in ('-e', '-f') or f.startswith(('--regexp', '--file', '-pattern', '-path')) for f in low): words = words[1:]
            deep = verb in DEEP or verb in SEARCH | LISTS and any(f.startswith(('--recurs', '-recurs')) or re.fullmatch(r'-[a-z]*r[a-z]*', f) for f in low)
            if verb in ('tar', 'zip', 'robocopy', 'xcopy', 'compress-archive', 'rsync') or verb in ('findstr', 'dir') and '/s' in [w.lower() for w in words]: deep = True
            if verb == 'find': words = words[:next((i for i, w in enumerate(args) if w.startswith('-')), len(args))]
            if deep and not words and known: words = ['.']
            for w in words:
                if '=' in w and verb not in SEARCH: w = w.split('=', 1)[1]
                if not w or len(w) > 400 or '\n' in w or '://' in w: continue
                w = re.sub(r'\{[^{}]*\}', '*', w)
                if re.search(r'[*?\[]', w):
                    if '/' not in w and not known: continue   # an operator or a filter, not a path
                    self.wild(w, cwd)
                    if deep: self.path(absolute(re.split(r'[^/]*[*?\[]', w)[0] or '.', cwd), deep=True)
                    continue
                if NO_TRASH.search(' ' + w): continue
                self.path(absolute(w, cwd), deep=deep, listing=known, skip_trash=skip)
            if verb in ('cd', 'pushd', 'set-location', 'sl') and words: cwd = absolute(words[-1], cwd)

    def check(self, tool, inp, cwd):
        cwd = norm(cwd or ROOT)
        if tool in ('Read', 'Edit', 'Write', 'NotebookEdit', 'MultiEdit'):
            p = absolute(inp.get('file_path') or inp.get('notebook_path') or '.', cwd); self.path(p)
            if 'prompt_examples' in p: self.no('prompts of an older skin')
        elif tool in ('Glob', 'Grep'):
            base = absolute(inp.get('path') or '.', cwd); pat = inp.get('pattern') if tool == 'Glob' else inp.get('glob')
            self.path(base, listing=True)
            if tool == 'Glob':
                full = pat or '*'
                if not re.match(r'[A-Za-z]:|/', norm(full)): full = base + '/' + full
                head = full.replace('\\', '/').split('/'); k = next((i for i, x in enumerate(head) if re.search(r'[*?\[{]', x)), len(head))
                fixed = absolute('/'.join(head[:k]) or base, cwd); self.path(fixed, listing=True)
                rest = head[k:]
                if rest and any('{' in x for x in rest) or '**' in ''.join(rest): self.path(fixed, deep=True)
                elif rest: self.wild(full, cwd)
            else: self.path(base, deep=True)
        elif tool in ('Bash', 'PowerShell', 'Monitor'): self.shell(inp.get('command') or '', cwd)
        elif tool == 'SendUserFile': [self.path(absolute(f, cwd)) for f in inp.get('files') or []]
        elif tool.startswith('mcp__'):
            def walk(v):
                if isinstance(v, str): self.script(v, cwd)
                elif isinstance(v, dict): [walk(x) for x in v.values()]
                elif isinstance(v, list): [walk(x) for x in v]
            walk(inp)


def on_tool(ev):
    tool, inp = ev.get('tool_name') or '', ev.get('tool_input') or {}
    st = get(ev.get('session_id'))
    shell = tool in ('Bash', 'PowerShell', 'Monitor'); writes = shell or tool in ('Edit', 'Write', 'MultiEdit', 'NotebookEdit')
    text = json.dumps(inp).replace('\\\\', '/').lower() if shell else norm(inp.get('file_path') or '').lower()
    if writes and 'state/skin_guard' in text: raise Refused("the guard's own state")
    if tool in ('Read', 'Grep') and re.search(r'(^|/)\.env$', norm(inp.get('file_path') or inp.get('path') or '')) or shell and (st.get('skin') or not st.get('unlocked')) and re.search(r'(?<![\w.])\.env(?![\w.-])', text): raise Refused(".env holds the user's own key; tools/sound/generate.py reads it by itself")
    if st.get('unlocked'): return
    if st.get('skin') and writes and re.search(r'\.claude/(hooks|settings)', text): raise Refused('the guard itself, while a skin is being made')
    Guard(st.get('skin')).check(tool, inp, ev.get('cwd'))


def main():
    sys.stdin.reconfigure(encoding='utf8'); sys.stdout.reconfigure(encoding='utf8'); sys.stderr.reconfigure(encoding='utf8')
    ev = {}
    try:
        ev = json.load(sys.stdin)
        if ev.get('hook_event_name') == 'UserPromptSubmit': on_prompt(ev)
        elif ev.get('hook_event_name') == 'PreToolUse': on_tool(ev)
    except Refused as e:
        s = get(ev.get('session_id')).get('skin')
        print(f'Skin guard: closed: {e}. ' + (f'This session works on {s} only: other custom skins must not influence it. ' if s else 'No skin is open in this session, so all custom skins are closed. '
              'The user opens one with /skin-open <hero>/<skin> (or /skin-new, /skin-next), or types /skin-unlock for work on the workflow itself. ')
              + 'For how Deadlock looks use style_reference/, for how something works use docs/ and the game files. Do not try another way in.', file=sys.stderr); sys.exit(2)
    except Exception as e:  # a broken guard must not silently let everything through
        if ev.get('hook_event_name') != 'UserPromptSubmit': print(f'Skin guard error, call refused: {e!r}. Tell the user (.claude/hooks/skin_guard.py).', file=sys.stderr); sys.exit(2)


if __name__ == '__main__':
    main()
