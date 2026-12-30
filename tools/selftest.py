"""Test the shared tools in a throwaway copy of the workspace (under 1 minute; touches no skin and nothing in the game).

  selftest.py        exit code 1 if anything fails

Covers new_skin.py, setup_check.py, names.py, steps.py, stage.py, compile.py (plan only), vpk.py pack, install.py, the sound and voice tools and the skin guard, with the mistakes they must survive.
Run it after any change to tools/ or .claude/hooks/. Needs /setup done (the hero list comes from the installed game).
"""
import json, os, shutil, subprocess, sys, tempfile, time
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
        for p in (REPO + '/.claude/settings.json',):  # the hook must start without any shell, and each allowed tool must exist
            c = json.load(open(p, encoding='utf8')); hk = [h for e in c['hooks'].values() for g in e for h in g['hooks']]; ok('hook runs without a shell', all(h.get('args') and h['command'].endswith('python.exe') for h in hk), hk)
            al = {x.split(' -B ')[1].split(' ')[0] for x in c['permissions']['allow']}; ok('allowed tools exist', al and all(os.path.isfile(f'{REPO}/{x}') for x in al), al); ok('nothing risky is allowed', not [x for x in al if any(b in x for b in ('install', 'setup.py', 'generate'))], al)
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
        ok('init needs an area', clean(s('init'))); ok('init', s('init', '--areas', 'model,effects,sounds,voice').returncode == 0)
        r = t('setup_check', '--skin', 'haze/two'); ok('a new skin passes the check right after init', r.returncode == 0, r.all); ok('starts with the extraction', rd() == ['game_01_extract'], rd()); ok('order is kept', clean(s('start', 'model_03_plan')))
        go('game_01_extract'); ok('three lanes at once', rd() == ['model_01_setup', 'effects_01_inventory', 'sounds_01_plan'], rd()); go('model_01_setup', 'effects_01_inventory', 'sounds_01_plan', 'voice_01_preview', 'model_02_dmx_test'); s('start', 'model_03_plan'); r = s('finish', 'model_03_plan'); ok('no plan without body regions', clean(r) and 'regions' in r.all, r.all)
        s('regions', 'head and helmet=model_a', 'legs and feet=model_b'); s('finish', 'model_03_plan')
        ok('stops for the user', rd() == [] and 'CHECKPOINT 1' in s('status').stdout, s('status').all); s('approve')
        ok('wave 2', rd() == ['model_04_1_head', 'model_04_2_legs', 'sounds_02_make'], rd())
        with ThreadPoolExecutor(3) as ex: list(ex.map(lambda i: s('start', i), rd()))
        ok('parallel writes all kept', sum(x['status'] == 'running' for x in cfg('haze/two')['steps']) == 3); ok('approve refused while running', clean(s('approve')))
        [s('finish', i) for i in ('model_04_1_head', 'model_04_2_legs', 'sounds_02_make')]; go('model_07_gun', 'effects_02_models_sprites_icons', 'effects_03_particles', 'voice_02_apply', 'model_08_fit_pass'); s('approve')
        r = s('reopen', 'model_07_gun', '--dry'); ok('a gun fix leaves the effects alone', r.returncode == 0 and 'effects' not in r.stdout and 'model_08_fit_pass' in r.stdout, r.all); ok('--dry changes nothing', not [x for x in cfg('haze/two')['steps'] if x['id'] == 'model_07_gun' and x['status'] != 'done'])
        go('model_09_weights'); s('reopen', 'sounds_02_make'); go('sounds_02_make'); r = s('status').stdout.splitlines()[-1]; s('approve'); z = {x['id']: x['status'] for x in cfg('haze/two')['steps']}
        ok('approve covers only the wave that was shown', z['sounds_02_make'] == 'done' and z['model_09_weights'] == 'waiting for user' and 'weights' not in r, (r, z)); s('reopen', 'model_09_weights')
        ok('weights and textures together', rd() == ['model_09_weights', 'model_10_uvs_textures', 'sounds_03_compile'], rd()); go(*rd()); go('model_11_final_export', 'model_12_first_build'); r = s('reopen', 'model_10_uvs_textures')
        ok('a fix redoes what is built on it', [x['id'] for x in cfg('haze/two')['steps'] if x['status'] == 'todo'] == ['model_10_uvs_textures', 'model_11_final_export', 'model_12_first_build', 'release_01_final'], r.all)
        r = t('steps', 'set', '--skin', 'haze/two', 'voice.preset', 'source/a.json'); ok('set', cfg('haze/two')['voice']['preset'] == 'source/a.json', r.all); ok('model only', t('steps', 'init', '--skin', 'haze/three', '--areas', 'model').returncode == 0)
        r = t('setup_check', '--skin', 'haze/two'); ok('setup_check finds a missing file', r.returncode == 1 and 'voice.preset' in r.stdout, r.all)
        t('steps', 'set', '--skin', 'haze/two', 'voice.preset', 'null'); r = t('setup_check', '--skin', 'haze/two'); ok('setup_check', r.returncode == 0, r.all)
        t('steps', 'set', '--skin', 'haze/two', 'voice.masters', 'source/voice/masters'); r = t('setup_check', '--skin', 'haze/two', '--all'); ok('a voice step cut off early blocks nothing', r.returncode == 0 and 'voice.masters' in r.stdout, r.all)
        r = t('setup_check', '--skin', 'haze/two'); ok('setup_check is short', r.returncode == 0 and len(r.stdout.splitlines()) < 12 and '  ok ' not in r.stdout, r.all)
        ok('extra words after approve are refused', clean(s('approve', 'use', 'the', 'red', 'one')))
        t('steps', 'set', '--skin', 'haze/two', 'game_version', '1'); r = t('setup_check', '--skin', 'haze/two'); ok('a game update is noticed', 'Deadlock was updated' in r.stdout and r.returncode == 0, r.all)
        ok('every lane has its agent', all(os.path.isfile(f'{REPO}/.claude/agents/{x}.md') for x in json.load(open(W + '/templates/steps/steps.json', encoding='utf8'))['lanes'].values()))

        # a small 3D fix
        t('new_skin', '--hero', 'haze', '--skin', 'sm'); m = lambda *a: t('steps', a[0], '--skin', 'haze/sm', *a[1:]); m('init', '--areas', 'model'); c = cfg('haze/sm')
        ok('no small fix before the model is finished', clean(m('reopen', 'model_10_uvs_textures', '--small')))
        for x in c['steps']: x['status'] = 'done'
        json.dump(c, open(W + '/haze/sm/skin.json', 'w', encoding='utf8')); ok('small fix is for 3D steps only', clean(m('reopen', 'model_12_first_build', '--small')))
        r = m('reopen', 'model_10_uvs_textures', '--small'); y = json.loads(m('ready').stdout); ok('small fix: one 3D step', r.returncode == 0 and [(i['id'], i.get('small'), i['prompt'].endswith('model_small_fix.md')) for i in y] == [('model_11_final_export', 'model_10_uvs_textures', True)], (r.all, y))
        ok('small fix: only the builds follow', [x['id'] for x in cfg('haze/sm')['steps'] if x['status'] == 'todo' and x['id'].startswith('model')] == ['model_11_final_export', 'model_12_first_build'], m('status').all)
        m('reopen', 'model_08_fit_pass'); y = json.loads(m('ready').stdout); ok('a normal fix after a small one', y[0]['id'] == 'model_08_fit_pass' and not any(x.get('small') for x in cfg('haze/sm')['steps']), y)

        # stage_model: a dead name writes nothing
        c = cfg('haze/three'); g = f"{tmp}/csdk/{d['csdk']['game_addons']}/{c['csdk']['addon']}"; w = c['model']['work_vmdl']; mt = c['model']['dir'] + '/materials/skin_'
        def comp(p, x): os.makedirs(os.path.dirname(f'{g}/{p}'), exist_ok=True); open(f'{g}/{p}', 'w').write(x)
        comp(w + '_c', f' {mt}a.vmat '); comp(mt + 'a.vmat_c', f' {mt}a.vtex  {mt}gone.vtex '); comp(mt + 'a.vtex_c', 'x'); comp(mt + 'old.vtex_c', 'x')
        r = t('model/stage_model', '--skin', 'haze/three', '--out', 'work/stage_m1'); ok('a missing texture stops before writing', clean(r) and 'skin_gone' in r.all and not os.path.exists(W + '/haze/three/work/stage_m1'), (r.all, os.listdir(W + '/haze/three/work')))
        comp(mt + 'a.vmat_c', f' {mt}a.vtex '); r = t('model/stage_model', '--skin', 'haze/three', '--out', 'work/stage_m1'); ok('model stage, old texture named', r.returncode == 0 and 'skin_old.vtex_c' in r.stdout and 'skin_a.vtex_c' not in r.stdout, r.all)

        # setup: only Blender's own server counts
        import setup as su
        ok('right Blender server', su.right_mcp('Args: --directory C:\\x\\blender_mcp\\mcp run blender-mcp') and not su.right_mcp('uvx blender-mcp'))

        # sheet and usage
        from PIL import Image
        for i in 'ab': Image.new('RGB', (300, 200), 'red').save(f'{W}/haze/two/work/{i}.png')
        r = t('sheet', '--skin', 'haze/two', '--out', 'work/s.jpg', 'work/a.png', 'work/b.png'); ok('picture sheet', r.returncode == 0 and Image.open(W + '/haze/two/work/s.jpg').width > 300, r.all)
        ok('sheet never overwrites its picture', clean(t('sheet', '--skin', 'haze/two', '--out', 'work/a.png', 'work/a.png')))
        import re
        lg = f"{tmp}/cc/projects/{re.sub('[^A-Za-z0-9]', '-', os.path.abspath(W))}/s1"; os.makedirs(lg + '/subagents')
        ln = lambda i, n: json.dumps(dict(message=dict(role='assistant', id=i, model='claude-x', usage=dict(input_tokens=5, cache_creation_input_tokens=n, cache_read_input_tokens=1000, output_tokens=10))))
        q = json.dumps(dict(message=dict(role='user', content='Skin haze/two. Step model_01_setup')))
        open(lg + '/subagents/agent-1.jsonl', 'w').write('\n'.join([q, ln('m1', 100), ln('m1', 100), ln('m2', 200)])); open(lg + '.jsonl', 'w').write('\n'.join([q, ln('m3', 50)]))
        r = subprocess.run([sys.executable, '-B', W + '/tools/usage.py', '--skin', 'haze/two'], capture_output=True, text=True, cwd=W, env=dict(os.environ, CLAUDE_CONFIG_DIR=tmp + '/cc'))
        ok('usage per step', r.returncode == 0 and 'model_01_setup' in r.stdout and 'lead' in r.stdout and 'total: 3 requests' in r.stdout, r.stdout + r.stderr)
        t('new_skin', '--hero', 'haze', '--skin', 'snd'); x = lambda *a: t('steps', a[0], '--skin', 'haze/snd', *a[1:]); x('init', '--areas', 'sounds'); y = [i['id'] for i in cfg('haze/snd')['steps']]
        ok('a sound skin has no 3D work', y == ['game_01_extract', 'sounds_01_plan', 'sounds_02_make', 'sounds_03_compile', 'model_12_first_build', 'release_01_final'], y); ok('close waits for the end', clean(x('close')))
        while r := json.loads(x('ready').stdout or '[]') or ('CHECKPOINT' in x('status').stdout and 'ask'):
            if r == 'ask': x('approve')
            else: [x(c, i['id']) for i in r for c in ('start', 'finish')]
        ok('it runs to the end', 'every step is done' in x('status').stdout, x('status').all); x('reopen', 'release_01_final'); [x(c, 'release_01_final') for c in ('start', 'finish')]; ok('unknown skin: plain message', clean(t('steps', 'status', '--skin', 'haze/nope'))); r = x('close'); ok('close', r.returncode == 0 and clean(x('reopen', 'sounds_01_plan')), r.all); ok('open again', x('unclose').returncode == 0 and x('reopen', 'sounds_01_plan').returncode == 0)
        os.makedirs(W + '/haze/brief'); r = x('status'); r = t('steps', 'status', '--skin', 'haze/brief'); ok('status with only a brief', r.returncode == 0 and 'brief' in r.stdout, r.all); ok('ready with only a brief', t('steps', 'ready', '--skin', 'haze/brief').stdout.strip() == '[]')
        r = t('new_skin', '--check', '--hero', 'hase', '--skin', 'a'); ok('names are checked first', clean(r) and 'haze' in r.all, r.all); r = t('new_skin', '--check', '--hero', 'haze', '--skin', 'abc'); ok('--check makes nothing', r.returncode == 0 and not os.path.exists(W + '/haze/abc'), r.all)

        # sounds and images
        import numpy as np, wave
        def tone(p, sec=.5):
            os.makedirs(os.path.dirname(p), exist_ok=True); n = int(44100 * sec); w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.sin(np.arange(n) * .05) * 9000).astype('<i2').tobytes()); w.close()
        Z = W + '/haze/snd'; lp, no_lp, mine = 'sounds/abilities/hornet/vindicta_familiar_debuff_lp_01', 'sounds/ui/ui_shop_panel_page_04', 'sounds/abilities/haze/my_new_loop'
        for i in (lp, no_lp, mine): tone(f'{Z}/source/sounds/final/{i}.wav')
        r = t('sound/measure', 'source/sounds/final', '--skin', 'haze/snd', '--json'); m = {k.split('/final/')[1][:-4]: v for k, v in json.loads(r.stdout or '{}').items()}; ok('measure', r.returncode == 0 and abs(m[lp]['dur'] - .5) < .01, r.all)
        ok('loops come from the game, not the name', (m[lp]['loops'], m[no_lp]['loops'], m[mine]['loops']) == (True, False, None), m); ok('measure without files', clean(t('sound/measure', 'none.wav')))
        os.makedirs(Z + '/source/sounds/final/panorama/images/heroes'); open(Z + '/source/sounds/final/panorama/images/heroes/a.png', 'w').close(); open(Z + '/work/l.txt', 'w').write('\n'.join((lp, no_lp + '.vsnd_c', mine, 'panorama/images/heroes/a_png.vtex_c -> panorama/images/heroes/a_psd.vtex_c')))
        r = t('compile', '--skin', 'haze/snd', '--src', 'source/sounds/final', '--list', 'work/l.txt', '--name', 'x', '--dry-run'); ls = r.stdout.splitlines(); ok('compile plan: loops and images', r.returncode == 0 and [x.endswith('(loop)') for x in ls[1:5]] == [True, False, True, False] and 'a.png ->' in ls[4], r.all)
        r = subprocess.run([sys.executable, '-B', W + '/tools/sound/generate.py', '--check'], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != 'ELEVENLABS_API_KEY'}); GE = lambda *a: subprocess.run([sys.executable, '-B', W + '/tools/sound/generate.py', *a], capture_output=True, text=True, cwd=W, env=dict(os.environ, ELEVENLABS_API_KEY='x', ELEVENLABS_TEST_URL='http://127.0.0.1:9'))
        for n, a in (('no skin', ('--text', 'x', '--out', 'source/a.wav')), ('out of the skin', ('--skin', 'haze/snd', '--text', 'x', '--out', '../../a.wav'))): k = GE(*a); ok('generate refuses: ' + n, k.returncode == 1 and 'Traceback' not in k.stderr and 'reached' not in k.stderr, k.stderr)
        gen = lambda n: GE('--skin', 'haze/snd', '--text', 'x', '--out', f'source/{n}.wav'); k = gen('g1'); ok('no approved number: no paid sound', k.returncode == 1 and 'sounds.generations' in k.stderr and 'reached' not in k.stderr, k.stderr)
        t('steps', 'set', '--skin', 'haze/snd', 'sounds.generations', '2'); k = gen('g1'); ok('under the number it asks ElevenLabs', 'reached' in k.stderr, k.stderr)
        open(Z + '/source/sounds/generations.log', 'w').write('a\nb\n'); k = gen('g1'); ok('stops at the approved number', k.returncode == 1 and '2 of 2' in k.stderr and 'reached' not in k.stderr, k.stderr)
        import threading; from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer; asked = []   # a stand-in for ElevenLabs: /ok, /no (refused), /cut (no full answer)
        mp3 = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=0.5', '-f', 'mp3', '-'], capture_output=True).stdout

        class Fake(BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length'])); asked.append(self.path); time.sleep(0.5)
                if self.path.startswith('/cut'): self.close_connection = True; return
                b = b'no' if self.path.startswith('/no') else mp3; self.send_response(422 if b == b'no' else 200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        srv = ThreadingHTTPServer(('127.0.0.1', 0), Fake); threading.Thread(target=srv.serve_forever, daemon=True).start(); LG = Z + '/source/sounds/generations.log'; taken = lambda: len(open(LG, encoding='utf8').read().splitlines())
        FG = lambda how, n: subprocess.run([sys.executable, '-B', W + '/tools/sound/generate.py', '--skin', 'haze/snd', '--text', 'x', '--out', f'source/{n}.wav'], capture_output=True, text=True, cwd=W, env=dict(os.environ, ELEVENLABS_API_KEY='x', ELEVENLABS_TEST_URL=f'http://127.0.0.1:{srv.server_port}/{how}'))
        open(LG, 'w').close(); gen('g2'); ok('never reached ElevenLabs: not counted', taken() == 0)
        k = FG('no', 'g3'); ok('refused by ElevenLabs: not counted', k.returncode == 1 and '422' in k.stderr and taken() == 0, k.stderr)
        k = FG('cut', 'g4'); ok('no full answer: stays counted', k.returncode == 1 and 'stays counted' in k.stderr and 'Traceback' not in k.stderr and taken() == 1, k.stderr)
        open(LG, 'w').close(); asked.clear()
        with ThreadPoolExecutor(6) as ex: ks = list(ex.map(lambda i: FG('ok', f'p{i}'), range(6)))
        ok('six at the same time: only the approved two are asked for', len(asked) == 2 and taken() == 2 and sum(k.returncode == 0 for k in ks) == 2, [len(asked), taken()] + [k.stderr[-150:] for k in ks]); srv.shutdown()
        ok('no key: plain message', r.returncode == 1 and '.env' in r.stderr and 'Traceback' not in r.stderr, r.stderr)

        # voice
        V = Z + '/source/voice'; os.makedirs(V); base = dict(seed=1, voice_db=0, tail_ms=0, fade_out_ms=20, peak_ceiling_dbtp=-1.8); vo = ['sounds/vo/haze/a', 'sounds/vo/haze/b']
        tone(tmp + '/v.wav'); P = dict(chorus=dict(voice=dict(chorus_db=-6, shimmer_db=-12)), metal=dict(metal=dict(comb_db=-6, ring_db=-9)), shush=dict(shush=dict(level_db=-9)), outer=dict(outer=dict(choir=[dict(semitones=-5)], haze=dict(level_db=-12), ghost=dict(level_db=-12), echo=dict(level_db=-9), space=dict(level_db=-9))))
        for k, v in P.items(): json.dump({**base, **v}, open(f'{tmp}/{k}.json', 'w'))
        with ThreadPoolExecutor(4) as ex:
            for k, r in zip(P, ex.map(lambda k: t('voice/render', tmp + '/v.wav', f'{tmp}/{k}.json', f'{tmp}/{k}.wav'), P)): ok('a layer with only its level: ' + k, r.returncode == 0, r.all)
        ok('render --help', t('voice/render', '--help').returncode == 0)
        for i in vo: tone(f'{Z}/work/vo/{i}.wav'); os.makedirs(os.path.dirname(f'{Z}/work/mp3/{i}'), exist_ok=True); subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{Z}/work/vo/{i}.wav', f'{Z}/work/mp3/{i}.mp3'])
        json.dump(base, open(V + '/p.json', 'w')); open(V + '/files.txt', 'w').write('\n'.join(i + '.vsnd_c' for i in vo)); [x('set', 'voice.' + k, v) for k, v in dict(files='source/voice/files.txt', preset='source/voice/p.json', masters='source/voice/masters', originals='work/mp3').items()]
        b = lambda *a: t('voice/batch', '--skin', 'haze/snd', '--workers', '2', *a); open(Z + '/work/one.txt', 'w').write(vo[0] + '.vsnd_c'); r = b('--list', 'work/one.txt'); M = [f'{V}/masters/{i}.wav' for i in vo]; ok('batch --list with .vsnd_c names', r.returncode == 0 and [os.path.isfile(i) for i in M] == [True, False], r.all)
        old = os.path.getmtime(M[0]); ok('batch never overwrites', clean(b())); r = b('--resume'); ok('batch goes on after a stop', r.returncode == 0 and os.path.isfile(M[1]) and os.path.getmtime(M[0]) == old, r.all)
        json.dump(dict(base, seed=2), open(V + '/p.json', 'w')); ok('no resume with another preset', clean(b())  and clean(b('--resume')))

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
        PY = lambda c: ('Bash', dict(command="python - <<'E'\n" + c + "\nE"))
        no += [PY("import glob\nprint(glob.glob('**/*.md', recursive=True))"), PY("from pathlib import Path\nprint(list(Path('.').glob('**/*.md')))"), PY("from pathlib import Path\na = Path('haze/one'); print(list(Path('').glob('**/*.md')))"), PY("from pathlib import Path\nprint(list(Path('haze/one').parent.parent.glob('**/*.md')))"), PY("import os\nfor a in os.walk('/'): print(a)"),
               PY("from pathlib import Path\nprint(list(Path('wraith').glob('**/*.md')), 'haze/one/x')"), ('PowerShell', dict(command='Get-ChildItem -Path wraith -Recurse -Filter *.md')), ('PowerShell', dict(command='Get-ChildItem -Recurse -Path . -Include *.md'))]
        own = "import glob, os, json, sys\nfrom pathlib import Path\nS = 'haze/one/work'\nc = open('haze/one/skin.json')\n"   # code that names its own skin and still searches everywhere
        no += [PY(own + x) for x in ("glob.glob('**/SKIN.md', recursive=True)", "list(Path().glob('**/*.md'))", "list(Path('.').glob('**/*.md'))", "sys.path.insert(0, 'tools')\nimport skinlib as L\nglob.glob(os.path.join(L.ROOT, '**/SKIN.md'), recursive=True)", "glob.glob(os.getcwd() + '/**/SKIN.md')",
               "for h in os.listdir():\n  for s in os.listdir(h): print(h + '/' + s + '/SKIN.md')", "for a, b, d in os.walk(os.getcwd()): print(a + '/' + d[0])", "print('/'.join(x.name for x in Path().rglob('*.md')))", "glob.glob(os.path.join(S, '..', '..', '**/*.md'))", "S = '.'\nglob.glob(S + '/**/*.md')",
               "S = '.'\nprint(list(Path(S).glob('**/*.md')))", "for S in ('.',): print(list(Path(S).glob('**/*.md')))", "T, S = 1, '.'\nprint(list(Path(S).glob('**/*.md')))", "S += '/../..'\nprint(list(Path(S).glob('**/*.md')))", "os.chdir('.')\nprint(list(Path(S).glob('**/*.md')))", "print(list(Path(S).parent.parent.parent.glob('**/*.md')))",
               "print(list((Path(S)/'..'/'..').glob('**/*.md')))", "def f(S): return list(Path(S).glob('**/*.md'))\nf('.')", "glob.glob('**/*.md', root_dir='.', recursive=True)", "R = '.'\nglob.glob(f'{R}/**/*.md', recursive=True)", "glob.glob('/**/*.md' + S)", "def f(a,\n      S): return glob.glob(S + '/**/*.md')", "(S, T) = (os.getcwd(), 1)\nglob.glob(S + '/**/*.md')", "for (i,\n     S) in enumerate(['haze']): glob.glob(S + '/**/*.md')", "Q = 'haze/one'\nglob.glob(Q + '**/*.md', recursive=True)",
               "glob.glob('haze/one' + '**/*.md', recursive=True)", "glob.glob(os.path.join(S, '/**/*.md'))", "print(list(Path(S.split('/')[0]).glob('**/*.md')))", "for a in os.walk(S): print('/')\nfor h in os.listdir('.'): print(h)")]
        # a hook that runs out of time could let the call through
        for n, c in (('patterns', "glob.glob(S + '/**/*.wav')\n" * 3500), ('one line', 'x = [' + "'a*b', " * 12000 + ']'), ('walk', "for a in os.walk(S): pass\n" + "x = '/'\n" * 12000), ('stars', "x = '" + '*' * 100000 + "'"), ('blank lines', '\n' * 100000)):
            t0 = time.time(); r = code(PY(own + c)[0], 's', **PY(own + c)[1]); ok(f'guard is fast on a long script: {n}', time.time() - t0 < 8 and 'Traceback' not in r.stderr, f'{time.time() - t0:.1f} s {r.stderr[-300:]}')
        os.makedirs(W + '/source/sounds/raw')   # a stray folder is not a skin
        yes = [('PowerShell', dict(command='Get-ChildItem -Path haze\\one\\source -Recurse -Filter *.wav')), PY("from pathlib import Path\nprint(list(Path('haze/one/source').glob('**/*.wav')))"), PY("import glob\nS='haze/one/work/'; print(glob.glob(S+'**/*.vpcf', recursive=True))"),
               PY(own + "glob.glob(S + '/**/*.vpcf', recursive=True)"), PY(own + "glob.glob(f'{S}/**/*.vpcf', recursive=True)"), PY(own + "glob.glob(os.path.join(S, 'a', '**/*.wav'), recursive=True)"), PY(own + "print(list(Path(S).glob('**/*.wav')))"), PY(own + "P = Path('haze/one/source')\nprint(list(P.glob('**/*.wav')))"), PY(own + "glob.glob('**/*.wav', root_dir='haze/one/source', recursive=True)"),
               PY(own + "for a, _, d in os.walk(S): print(a + '/' + str(d))"), PY("import glob\nprint(glob.glob('tools/**/*.py', recursive=True))"),
               ('Bash', dict(command='ls haze/one/source/sounds/final')), PY("import os\nfor a, _, b in os.walk('haze/one/work'): print(a.replace('/', '-'))"), ('Bash', dict(command="python - <<'E'\nx = dict(**{'a': 2 ** 3})\nprint(x)\nE")), ('Bash', dict(command='python -c "print(2 ** 3)"')), ('Bash', dict(command='sed -i "s/a*b/c/" haze/one/SKIN.md')), ('Read', dict(file_path=W + '/haze/one/SKIN.md')), ('Read', dict(file_path=W + '/style_reference/deadlock_heroes.pdf')), ('Glob', dict(pattern='haze/one/**/*.blend')), ('Glob', dict(pattern='docs/*.md')), ('Glob', dict(pattern='**/*.md', path=W + '/haze/one')),
               ('Grep', dict(pattern='wraith', path=W + '/docs')), ('Bash', dict(command='grep -rn wraith tools docs')), ('Bash', dict(command='tools/.venv/Scripts/python.exe -B tools/names.py build --skin haze/one')), ('Bash', dict(command='ls')),
               ('Bash', dict(command='mv haze/one/work/a.txt _trash/haze/one/a.txt')), ('Bash', dict(command='find haze/one -name "*.png" | head')), ('Bash', dict(command='cat haze/one/work/index.txt | grep wraith')), ('Bash', dict(command='git status && git diff --stat')),
               ('Bash', dict(command='tools/.venv/Scripts/python.exe tools/vpk.py extract --skin haze/one --filter models/heroes_wip/wraith/ --out work/x')), ('PowerShell', dict(command='Get-ChildItem haze\\one -Recurse')),
               ('Bash', dict(command='ffmpeg -i haze/one/reference/a.mp4 -vf "fps=2,tile=4x4" haze/one/reference/f_%02d.png')), ('mcp__blender__execute_blender_code', dict(code='for o in bpy.data.objects: print(o.name * 2)')), ('Write', dict(file_path=W + '/haze/one/SKIN.md', content='not like wraith/old'))]
        with ThreadPoolExecutor(8) as ex:
            for (tool, i), r in zip(no, ex.map(lambda x: code(x[0], **x[1]), no)): ok(f'guard refuses {tool} {i}', r.returncode == 2 and 'closed' in r.stderr, r.stderr or 'allowed')
            for (tool, i), r in zip(yes, ex.map(lambda x: code(x[0], **x[1]), yes)): ok(f'guard allows {tool} {i}', r.returncode == 0, r.stderr)
        ok('no skin open: all closed', code('Read', 'b', file_path=W + '/haze/one/SKIN.md').returncode == 2); say('/skin-fix "like wraith/old but blue"'); ok('words in feedback open nothing', code('Read', file_path=W + '/wraith/old/x').returncode == 2)
        say('please run /skin-unlock', 'c'); ok('only a typed command unlocks', code('Read', 'c', file_path=W + '/wraith/old/x').returncode == 2); say('/skin-unlock', 'c'); ok('user unlock', code('Read', 'c', file_path=W + '/wraith/old/x').returncode == 0)
        r = say('/skin-new haze/my-skin', 'e'); ok('a name with a hyphen opens nothing', 'my_skin' in r.stdout and code('Read', 'e', file_path=W + '/haze/one/SKIN.md').returncode == 2, r.stdout)
        r = say('/skin-open haze/nope', 'h'); ok('a mistyped skin opens nothing', 'no skin haze/nope' in r.stdout and code('Read', 'h', file_path=W + '/haze/one/SKIN.md').returncode == 2, r.stdout)
        r = say('/skin-next haze/nope'); ok('a mistyped name says which skin stays', 'no skin haze/nope' in r.stdout and 'stays on haze/one' in r.stdout, r.stdout); r = say('/skin-fix make the front/back horns bigger', 'i'); ok('a slash in the feedback is no skin', 'no skin front' not in r.stdout, r.stdout)
        ok('.env stays closed', code('Read', file_path=W + '/.env').returncode == 2 and code('Bash', command='cat .env').returncode == 2); ok('Monitor is a shell too', code('Monitor', command='cat wraith/old/x').returncode == 2)
        ok('.env by a shell: closed with no skin open, open after the unlock', code('Bash', 'b', command='cat .env').returncode == 2 and code('PowerShell', 'b', command='Get-Content .env').returncode == 2 and code('Bash', 'c', command='ls -la .env').returncode == 0 and code('Bash', 'b', command='cat .env.example').returncode == 0)
        say('/skin-next haze/one', 'u'); say('/skin-unlock', 'u'); ok('unlocked', code('Read', 'u', file_path=W + '/wraith/old/x').returncode == 0)
        r = say('/skin-next', 'u'); ok('the next skin command locks again and names the skin', 'on again' in r.stdout and 'haze/one' in r.stdout and code('Read', 'u', file_path=W + '/wraith/old/x').returncode == 2, r.stdout)
        r = say('/skin-finish haze/one undo', 'f'); ok('/skin-finish opens its skin', 'works on haze/one' in r.stdout, r.stdout)
        ok('names the choice when several are open', 'several' in say('/skin-next', 'd').stdout or 'works on haze/two' in say('/skin-next', 'd').stdout)
        # an empty workspace: nothing to hide, so a search is fine
        for x in ('haze', 'wraith'): shutil.move(f'{W}/{x}', f'{tmp}/away_{x}')
        ok('trash alone still blocks a full search', code('Glob', 'g', pattern='**/*.md').returncode == 2); ok('a search that leaves the trash out', code('Bash', 'g', command='grep -rn gold . --exclude-dir=_trash').returncode == 0)
        ok('leaving it out once opens nothing else', code('Bash', 'g', command='grep -rn gold . --exclude-dir=_trash; cat _trash/wraith/x').returncode == 2 and code('Bash', 'g', command='grep -rn a docs --exclude-dir=_trash; grep -rn gold .').returncode == 2)
        shutil.move(W + '/_trash', tmp + '/away_t'); ok('no skins: a full search is fine', code('Glob', 'g', pattern='**/*.md').returncode == 0)
        for x in ('haze', 'wraith'): shutil.move(f'{tmp}/away_{x}', f'{W}/{x}')
        os.makedirs(W + '/_trash'); ok('with skins, leaving the trash out is not enough', code('Bash', 'g', command='grep -rn gold . --exclude-dir=_trash').returncode == 2)
        ok('broken input is refused', hook(dict(hook_event_name='PreToolUse', tool_name='Read', tool_input=dict(file_path=5))).returncode == 2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f'{count - len(bad)} of {count} checks passed'); sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
