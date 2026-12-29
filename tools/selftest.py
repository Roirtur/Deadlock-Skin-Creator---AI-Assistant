"""Test the shared tools in a throwaway copy of the workspace (under 1 minute; touches no skin and nothing in the game).

  selftest.py        exit code 1 if anything fails

Covers new_skin.py, names.py, steps.py, stage.py, vpk.py pack, install.py and the skin guard, with the mistakes they must survive.
Run it after any change to tools/ or .claude/hooks/. Needs /setup done (the hero list comes from the installed game).
"""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
bad = []; count = 0


def ok(name, cond, info=''):
    global count
    count += 1
    if not cond: bad.append(name); print('FAIL', name, str(info)[-600:])


def main():
    tmp = tempfile.mkdtemp(prefix='skin selftest '); W = os.path.join(tmp, 'ws')  # the space in the path is on purpose
    try:
        shutil.copytree(HERE, W + '/tools', ignore=shutil.ignore_patterns('.venv*', 'bin', '__pycache__'))
        shutil.copytree(REPO + '/templates', W + '/templates'); shutil.copytree(REPO + '/.claude/hooks', W + '/.claude/hooks')
        sys.path.insert(0, HERE); import skinlib; d = skinlib.defaults()
        for k in ('s2v', 'python'): d[k] = d[k] if os.path.isabs(d[k]) else os.path.join(REPO, d[k])
        d['csdk']['root'] = tmp + '/csdk'; d['game']['addons'] = tmp + '/addons'; os.makedirs(tmp + '/addons')
        c = tmp + '/csdk/' + d['csdk']['compiler']; os.makedirs(os.path.dirname(c)); open(c, 'w').close()
        with open(W + '/tools/defaults.local.json', 'w', encoding='utf-8-sig') as f: json.dump(d, f)  # with a BOM, as PowerShell writes it

        def t(tool, *a, cwd=tmp):
            r = subprocess.run([sys.executable, '-B', f'{W}/tools/{tool}.py', *a], capture_output=True, text=True, encoding='utf8', errors='replace', cwd=cwd, env=dict(os.environ, PYTHONUTF8='1'))
            r.all = r.stdout + r.stderr; return r

        def cfg(s): return json.load(open(f'{W}/{s}/skin.json', encoding='utf8'))
        clean = lambda r: r.returncode != 0 and 'Traceback' not in r.all  # stops with a plain message, not a crash

        # new_skin
        os.makedirs(W + '/haze/one/reference'); open(W + '/haze/one/brief.md', 'w').write('my words')
        r = t('new_skin', '--hero', 'haze', '--skin', 'one', '--name', 'The "Big" One \\ é'); ok('new_skin with quotes in the name', r.returncode == 0, r.all)
        ok('name kept', cfg('haze/one')['display_name'] == 'The "Big" One \\ é'); ok('brief kept', open(W + '/haze/one/brief.md').read() == 'my words')
        ok('real model path', cfg('haze/one')['model']['vmdl'] == 'models/heroes_staging/haze/haze.vmdl' or 'haze' in cfg('haze/one')['model']['vmdl'], cfg('haze/one')['model'])
        ok('no placeholder left', '{{' not in open(W + '/haze/one/skin.json', encoding='utf8').read() + open(W + '/haze/one/SKIN.md', encoding='utf8').read())
        r = t('new_skin', '--hero', 'haze', '--skin', 'two'); ok('second skin of a hero', r.returncode == 0, r.all)
        ok('own addon per skin', cfg('haze/one')['csdk']['addon'] != cfg('haze/two')['csdk']['addon'])
        for n, a in (('taken addon', ('haze', 'x1', '--addon', 'haze_one')), ('unknown hero', ('hazze', 'x2')), ('reserved name', ('tools', 'x3')), ('device name', ('haze', 'nul')),
                     ('capitals', ('Haze', 'x4')), ('existing skin', ('haze', 'one'))):
            r = t('new_skin', '--hero', a[0], '--skin', *a[1:]); ok('new_skin refuses: ' + n, clean(r), r.all)
        ok('refused skins left nothing', not any(os.path.exists(f'{W}/haze/{x}') for x in ('x1', 'x2', 'x4')) and not os.path.exists(W + '/hazze'))
        os.makedirs(W + '/haze/three'); shutil.copy(W + '/templates/new_skin/SKIN.md', W + '/haze/three/SKIN.md')
        r = t('new_skin', '--hero', 'haze', '--skin', 'three'); ok('finishes a run that stopped halfway', r.returncode == 0, r.all)

        # names
        S = W + '/haze/one'; first = lambda *a: t(*a, '--skin', 'haze/one').stdout.strip().splitlines()
        for n in ('haze_v01_setup', 'haze_v02_plan', 'haze_v08_waist', 'haze_v10_x', 'haze_effects_v30'): open(f'{S}/source/blend/{n}.blend', 'w').close()
        ok('next blend is above every step', first('names', 'blend', '--step', 'gun')[0].endswith('haze_v11_gun.blend'))
        with ThreadPoolExecutor(6) as ex: got = list(ex.map(lambda i: first('names', 'blend', '--step', f's{i}')[0], range(6)))
        ok('6 at once: 6 numbers', len({os.path.basename(g)[6:8] for g in got}) == 6, got)
        ok('latest by number', first('names', 'latest')[0].endswith('haze_v10_x.blend')); ok('own effects series', first('names', 'blend', '--series', 'effects', '--step', 'fx')[0].endswith('haze_effects_v31_fx.blend'))
        ok('first build', first('names', 'build')[0].endswith('work/stage_v1a')); ok('second build', first('names', 'build')[1].endswith('releases/haze_one_v1b.vpk'))

        # stage
        G = f"{tmp}/csdk/{d['csdk']['game_addons']}/haze_one"
        for p, x in (('models/a.vmdl_c', 'A'), ('sounds/b.vsnd_c', 'B'), ('sounds/empty.vsnd_c', '')):
            os.makedirs(os.path.dirname(f'{G}/{p}'), exist_ok=True); open(f'{G}/{p}', 'w').write(x)
        def lst(n, s): open(f'{S}/work/{n}.txt', 'w', encoding='utf-8-sig').write(s); return f'work/{n}.txt'
        st = lambda *a: t('stage', '--skin', 'haze/one', *a); full = lst('full', '# list\r\n\r\nmodels\\a.vmdl_c\r\n"sounds/b.wav"\r\n')
        ok('no base yet: plain message', clean(st('--out', 'work/stage_v1a', '--add', full)))
        r = st('--out', 'work/stage_v1a', '--add', lst('miss', 'models/a.vmdl_c\nmodels/none.vmdl_c'), '--empty'); ok('missing file refused', clean(r), r.all); ok('nothing left behind', not os.path.exists(S + '/work/stage_v1a') and not os.path.exists(S + '/work/stage_v1a.unfinished'))
        ok('empty file refused', clean(st('--out', 'work/stage_v1a', '--empty', '--add', lst('e', 'sounds/empty.vsnd_c'))))
        os.makedirs(S + '/work/stage_v1a.unfinished/junk')
        r = st('--out', 'work/stage_v1a', '--empty', '--add', full); ok('first stage, after a killed run', r.returncode == 0 and sorted(os.listdir(S + '/work/stage_v1a')) == ['models', 'sounds'], r.all)
        r = st('--out', 'haze/one/work/stage_v1b', '--add', lst('ren', 'models/a.vmdl_c -> models/c.vmdl_c')); ok('base found by itself, rename, workspace path', r.returncode == 0 and 'stage_v1a' in r.stdout and os.path.isfile(S + '/work/stage_v1b/models/c.vmdl_c'), r.all)
        for n, a in (('overwriting', ('--out', 'work/stage_v1a')), ('--out outside work', ('--out', 'source/x')), ('--out inside base', ('--out', 'work/stage_v1a/x', '--base', 'work/stage_v1a')), ('missing base', ('--out', 'work/s', '--base', 'work/none')),
                     ('missing list', ('--out', 'work/s', '--add', 'work/no.txt')), ('path leaving the stage', ('--out', 'work/s', '--add', lst('up', 'models/a.vmdl_c -> ../../a_c'))), ('cs2 without addon', ('--out', 'work/s', '--add', full, '--from', 'cs2')),
                     ('two files to one place', ('--out', 'work/s', '--add', lst('dup', 'models/a.vmdl_c -> x/a_c\nsounds/b.vsnd_c -> x/A_c')))):
            r = st(*a); ok('stage refuses: ' + n, clean(r), r.all)
        ok('no leftovers', not os.path.exists(S + '/work/s') and not [x for x in os.listdir(S + '/work') if x.endswith('.unfinished')])
        r = t('vpk', 'pack', '--skin', 'haze/one', '--out', 'releases/haze_one_v1b.vpk'); ok('pack from any folder', r.returncode == 0 and os.path.isfile(S + '/releases/haze_one_v1b.vpk'), r.all)

        # install
        A = tmp + '/addons'; [open(f'{A}/pak{n:02d}_dir.vpk', 'w').write('other mod') for n in (1, 2, 4)]
        r = t('install', 'install', '--skin', 'haze/one', '--vpk', 'releases/haze_one_v1b.vpk', '--test-game-closed'); ok('install in a free slot', r.returncode == 0 and len(os.listdir(A)) == 4, r.all)
        ok('other mods untouched', all(open(f'{A}/pak{n:02d}_dir.vpk').read() == 'other mod' for n in (1, 2, 4)))
        r = t('install', 'install', '--skin', 'haze/one', '--vpk', 'releases/haze_one_v1b.vpk', '--test-game-closed'); ok('installing again replaces our own file', r.returncode == 0 and len(os.listdir(A)) == 4, r.all)
        r = t('install', 'remove', '--skin', 'haze/one', '--test-game-closed'); ok('remove takes only our file', r.returncode == 0 and sorted(os.listdir(A)) == ['pak01_dir.vpk', 'pak02_dir.vpk', 'pak04_dir.vpk'], (r.all, os.listdir(A)))

        # steps
        s = lambda *a: t('steps', a[0], '--skin', 'haze/two', *a[1:]); rd = lambda: [x['id'] for x in json.loads(s('ready').stdout)]
        go = lambda *ids: [s(c, i) for i in ids for c in ('start', 'finish')]
        ok('init', s('init', '--areas', 'effects,sounds,voice').returncode == 0); ok('starts with the extraction', rd() == ['game_01_extract'], rd()); ok('order is kept', clean(s('start', 'model_03_plan')))
        go('game_01_extract'); ok('three lanes at once', rd() == ['model_01_setup', 'effects_01_inventory', 'sounds_01_plan'], rd()); go('model_01_setup', 'effects_01_inventory', 'sounds_01_plan', 'voice_01_preview', 'model_02_dmx_test', 'model_03_plan')
        ok('stops for the user', rd() == [] and 'CHECKPOINT 1' in s('status').stdout, s('status').all); s('regions', 'head and helmet=model_a', 'legs and feet=model_b'); s('approve')
        ok('wave 2', rd() == ['model_04_1_head', 'model_04_2_legs', 'sounds_02_make'], rd())
        with ThreadPoolExecutor(3) as ex: list(ex.map(lambda i: s('start', i), rd()))
        ok('parallel writes all kept', sum(x['status'] == 'running' for x in cfg('haze/two')['steps']) == 3); ok('approve refused while running', clean(s('approve')))
        [s('finish', i) for i in ('model_04_1_head', 'model_04_2_legs', 'sounds_02_make')]; go('model_07_gun', 'effects_02_models_sprites_icons', 'effects_03_particles', 'voice_02_apply', 'model_08_fit_pass'); s('approve')
        ok('weights and textures together', rd() == ['model_09_weights', 'model_10_uvs_textures', 'sounds_03_compile'], rd()); go(*rd()); go('model_11_final_export', 'model_12_first_build'); r = s('reopen', 'model_10_uvs_textures')
        ok('a fix redoes what is built on it', [x['id'] for x in cfg('haze/two')['steps'] if x['status'] == 'todo'] == ['model_10_uvs_textures', 'model_11_final_export', 'model_12_first_build', 'release_01_final'], r.all)
        r = t('steps', 'set', '--skin', 'haze/two', 'voice.preset', 'source/a.json'); ok('set', cfg('haze/two')['voice']['preset'] == 'source/a.json', r.all); ok('model only', t('steps', 'init', '--skin', 'haze/three').returncode == 0)
        r = t('setup_check', '--skin', 'haze/two'); ok('setup_check finds a missing file', r.returncode == 1 and 'voice.preset' in r.stdout, r.all)
        t('steps', 'set', '--skin', 'haze/two', 'voice.preset', 'null'); r = t('setup_check', '--skin', 'haze/two'); ok('setup_check', r.returncode == 0, r.all)

        # changes of mind
        ids = lambda n='haze/two': [x['id'] for x in cfg(n)['steps']]
        ok('regions stay while they are built', clean(s('regions', 'head=model_a'))); s('reopen', 'model_03_plan'); r = s('regions', 'torso=model_a', 'legs=model_b', 'arms=model_a')
        ok('new split after a fix of the plan', r.returncode == 0 and [i for i in ids() if i.startswith('model_04')] == ['model_04_1_torso', 'model_04_2_legs', 'model_04_3_arms'] and ids().index('model_04_1_torso') == ids().index('model_03_plan') + 4, (r.all, ids()))
        q = lambda *a: t('steps', a[0], '--skin', 'haze/three', *a[1:]); done = cfg('haze/three'); [x.update(status='done') for x in done['steps']]; json.dump(done, open(f'{W}/haze/three/skin.json', 'w'))
        r = q('init', '--areas', 'sounds'); todo = [x['id'] for x in cfg('haze/three')['steps'] if x['status'] == 'todo']
        ok('an area added later', todo == ['sounds_01_plan', 'sounds_02_make', 'sounds_03_compile', 'model_12_first_build', 'release_01_final'], (r.all, todo)); n = ids('haze/three'); r = q('init', '--areas', 'sounds'); ok('init twice changes nothing', r.returncode == 0 and ids('haze/three') == n, r.all)
        ok('text is refused for a list', clean(s('set', 'effects.never_edit', 'particles/a.vpcf'))); s('add', 'effects.never_edit', 'particles/a.vpcf'); s('add', 'effects.never_edit', 'particles/b.vpcf', 'particles/a.vpcf')
        ok('a list grows', cfg('haze/two')['effects']['never_edit'] == ['particles/a.vpcf', 'particles/b.vpcf'], cfg('haze/two')['effects'])
        r = t('names', 'release', '--skin', 'haze/three').stdout.splitlines(); os.makedirs(r[0]); open(r[1], 'w').close(); again = t('names', 'release', '--skin', 'haze/three')
        ok('a release that stopped halfway keeps its name', again.stdout.splitlines() == r and 'unfinished' in again.stderr, again.all); q('set', 'release.current', 'v1'); ok('the next one after it is recorded', t('names', 'release', '--skin', 'haze/three').stdout.splitlines()[1].endswith('_v2.vpk'))
        q('set', 'release.stage', r[0]); q('set', 'release.vpk', r[1]); ok('full paths are stored short', cfg('haze/three')['release']['vpk'] == 'releases/haze_three_v1.vpk', cfg('haze/three')['release'])
        done = cfg('haze/three'); done['release'].update(stage=r[0], vpk=r[1]); json.dump(done, open(f'{W}/haze/three/skin.json', 'w'))
        for x in r: k = t('trash', x, '--reason', 'x'); ok('the current release stays: ' + os.path.basename(x), clean(k) and os.path.exists(x), k.all)
        r = t('sound/shared', '--skin', 'haze/two', '--evt', 'work/none', '--out', 'work/m.json'); ok('no sound events: plain message', clean(r), r.all)
        os.makedirs(f'{W}/haze/two/work/ev/soundevents'); open(f'{W}/haze/two/work/ev/soundevents/x.vsndevts', 'w').write('\ta.b = \n\t"sounds/x/y.vsnd"\n')
        r = t('sound/shared', '--skin', 'haze/two', '--evt', 'work/ev', '--out', 'work/m.json'); ok('sound map lands in the skin', r.returncode == 0 and os.path.isfile(f'{W}/haze/two/work/m.json'), r.all)

        # trash
        s = f'{W}/haze/two'; os.makedirs(s + '/work/old_stage', exist_ok=True); open(s + '/work/old_stage/a.txt', 'w').close(); open(s + '/work/b.txt', 'w').close()
        r = t('trash', 'haze/two/work/old_stage', 'haze/two/work/b.txt', '--reason', 'old'); z = W + '/_trash/haze/two'
        ok('trash moves and logs', r.returncode == 0 and os.path.isfile(z + '/work/old_stage/a.txt') and not os.path.exists(s + '/work/b.txt') and open(z + '/TRASH_LOG.md', encoding='utf8').read().count(': old') == 2, r.all)
        open(s + '/work/b.txt', 'w').close(); t('trash', 'haze/two/work/b.txt', '--reason', 'again'); ok('trash keeps both', os.path.isfile(z + '/work/b.txt') and os.path.isfile(z + '/work/b.txt.2'))
        for x in ('haze/two', 'haze', 'haze/two/skin.json', 'haze/two/reference', 'tools', '../x', '.git', 'haze/two/releases'):
            r = t('trash', x, '--reason', 'x'); ok(f'trash refuses {x}', r.returncode == 1 and 'Traceback' not in r.all, r.all)

        # guard
        os.makedirs(W + '/wraith/old'); json.dump(dict(csdk=dict(addon='wraith_zz')), open(W + '/wraith/old/skin.json', 'w')); os.makedirs(W + '/_trash/wraith'); U = W.replace('\\', '/')

        def hook(ev, sid='a'):
            return subprocess.run([sys.executable, '-B', W + '/.claude/hooks/skin_guard.py'], input=json.dumps(dict(ev, session_id=sid, cwd=ev.get('cwd', W))), capture_output=True, text=True, encoding='utf8')
        say = lambda x, sid='a': hook(dict(hook_event_name='UserPromptSubmit', prompt=x), sid)
        code = lambda tool, sid='a', **i: hook(dict(hook_event_name='PreToolUse', tool_name=tool, tool_input=i), sid)
        say('/skin-next haze/one')
        no = [('Read', dict(file_path=W + '\\wraith\\old\\SKIN.md')), ('Read', dict(file_path='wraith/old/SKIN.md')), ('Read', dict(file_path=U + '/haze/one/../two/SKIN.md')), ('Glob', dict(pattern='**/*.md')), ('Glob', dict(pattern='*/*/SKIN.md')),
              ('Glob', dict(pattern='*.md', path=W + '/wraith/old')), ('Grep', dict(pattern='x')), ('Grep', dict(pattern='x', path=W + '/wraith')), ('Bash', dict(command='cat wraith/old/SKIN.md')), ('Bash', dict(command='cd wraith && ls && cat old/SKIN.md')),
              ('Bash', dict(command='cat */*/SKIN.md')), ('Bash', dict(command='grep -rn gold .')), ('Bash', dict(command='rg gold')), ('Bash', dict(command='find . -name "*.md"')), ('Bash', dict(command='ls wraith')), ('Bash', dict(command='cat wraith/*/SKIN.md')),
              ('Bash', dict(command='python -c "import glob;print(glob.glob(\'*/*/SKIN.md\'))"')), ('Bash', dict(command='ls -R')), ('Bash', dict(command='ls _trash')), ('Bash', dict(command=f'ls "{tmp}/addons"'.replace('\\', '/'))), ('Bash', dict(command='tar cf x.tar wraith')),
              ('PowerShell', dict(command='Get-ChildItem -Recurse -Filter *.md')), ('PowerShell', dict(command='gc wraith\\old\\SKIN.md')), ('PowerShell', dict(command='Get-ChildItem C:/csdk/content/citadel_addons/wraith_zz')),
              ('Bash', dict(command='tools/.venv/Scripts/python.exe tools/vpk.py list --skin wraith/old x.vpk')), ('mcp__blender__execute_blender_code', dict(code=f'bpy.ops.wm.open_mainfile(filepath=r"{W}\\wraith\\old\\source\\blend\\a.blend")')),
              ('mcp__blender__execute_blender_code', dict(code='os.path.join(root, "wraith", "old", "x")')), ('Write', dict(file_path=W + '/.claude/state/skin_guard/a.json')), ('Edit', dict(file_path=W + '/.claude/settings.json'))]
        no += [('Bash', dict(command='grep -r gold *')), ('Bash', dict(command='bash -c "cat wraith/o*/SKIN.md"')), ('Bash', dict(command='cat {haze,wraith}/*/SKIN.md')), ('Bash', dict(command='for f in */*/SKIN.md; do cat $f; done')),
               ('Bash', dict(command="python - <<'E'\nimport os\nfor a in os.walk('.'): print(a)\nE"))]
        yes = [('Bash', dict(command="python - <<'E'\nx = dict(**{'a': 2 ** 3})\nprint(x)\nE")), ('Bash', dict(command='python -c "print(2 ** 3)"')), ('Bash', dict(command='sed -i "s/a*b/c/" haze/one/SKIN.md')), ('Read', dict(file_path=W + '/haze/one/SKIN.md')), ('Read', dict(file_path=W + '/style_reference/deadlock_heroes.pdf')), ('Glob', dict(pattern='haze/one/**/*.blend')), ('Glob', dict(pattern='docs/*.md')), ('Glob', dict(pattern='**/*.md', path=W + '/haze/one')),
               ('Grep', dict(pattern='wraith', path=W + '/docs')), ('Bash', dict(command='grep -rn wraith tools docs')), ('Bash', dict(command='tools/.venv/Scripts/python.exe -B tools/names.py build --skin haze/one')), ('Bash', dict(command='ls')),
               ('Bash', dict(command='mv haze/one/work/a.txt _trash/haze/one/a.txt')), ('Bash', dict(command='find haze/one -name "*.png" | head')), ('Bash', dict(command='cat haze/one/work/index.txt | grep wraith')), ('Bash', dict(command='git status && git diff --stat')),
               ('Bash', dict(command='tools/.venv/Scripts/python.exe tools/vpk.py extract --skin haze/one --filter models/heroes_wip/wraith/ --out work/x')), ('PowerShell', dict(command='Get-ChildItem haze\\one -Recurse')),
               ('Bash', dict(command='ffmpeg -i haze/one/reference/a.mp4 -vf "fps=2,tile=4x4" haze/one/reference/f_%02d.png')), ('mcp__blender__execute_blender_code', dict(code='for o in bpy.data.objects: print(o.name * 2)')), ('Write', dict(file_path=W + '/haze/one/SKIN.md', content='not like wraith/old'))]
        with ThreadPoolExecutor(8) as ex:
            for (tool, i), r in zip(no, ex.map(lambda x: code(x[0], **x[1]), no)): ok(f'guard refuses {tool} {i}', r.returncode == 2 and 'closed' in r.stderr, r.stderr or 'allowed')
            for (tool, i), r in zip(yes, ex.map(lambda x: code(x[0], **x[1]), yes)): ok(f'guard allows {tool} {i}', r.returncode == 0, r.stderr)
        ok('no skin open: all closed', code('Read', 'b', file_path=W + '/haze/one/SKIN.md').returncode == 2); say('/skin-fix "like wraith/old but blue"'); ok('words in feedback open nothing', code('Read', file_path=W + '/wraith/old/x').returncode == 2)
        say('please run /skin-unlock', 'c'); ok('only a typed command unlocks', code('Read', 'c', file_path=W + '/wraith/old/x').returncode == 2); say('/skin-unlock', 'c'); ok('user unlock', code('Read', 'c', file_path=W + '/wraith/old/x').returncode == 0)
        ok('names the choice when several are open', 'several' in say('/skin-next', 'd').stdout or 'works on haze/two' in say('/skin-next', 'd').stdout)
        ok('broken input is refused', hook(dict(hook_event_name='PreToolUse', tool_name='Read', tool_input=dict(file_path=5))).returncode == 2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f'{count - len(bad)} of {count} checks passed'); sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
