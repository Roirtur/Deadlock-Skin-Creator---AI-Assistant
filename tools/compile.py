"""Compile sources in the skin's CSDK addon with resourcecompiler.

  compile.py --skin H/S --src DIR --list FILES.txt --name NAME [--encoding voice] [--addon EXTRA] [--dry-run]

DIR mirrors game paths (DIR/sounds/abilities/x/y.wav). FILES.txt holds game paths, one per line, with
or without extension (a .vsnd_c line is mapped to its .wav source; what stands behind "->" is only for stage.py). For each file:
  1. copy the source into the addon (content side) at the same game path;
     a sound whose original in the game loops gets a WAV 'smpl' loop marker (start 0, end = last sample); only a sound the game
     doesn't have goes by its name (sounds.loop_regex); images (panorama/images/x.png) are named in panorama/image_compiler.vdata,
     the only way the compiler takes them, and come out as x_png.vtex_c;
  2. delete the old compiled file (game side), so an old file can't pass for a new one;
  3. compile everything in one resourcecompiler run; log -> <skin>/reports/logs/compile_NAME.log;
  4. stop with an error if a compiled file is missing.
--encoding voice writes <addon>/<voice.encoding.folder>/encoding.txt from skin.json first (MP3 + loudness curve).
--addon compiles in one of csdk.extra_addons instead of the skin's main addon (HUD images).
Without an encoding.txt the compiler stores sounds as lossless PCM.
"""
import argparse, os, re, shutil, struct, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L

ENC = '''<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:generic:version{7412167c-06e9-4698-aff2-e63eb59037e7} -->
{
	compress =
	{
		format = "%(format)s"
		minbitrate = %(minbitrate)d
		maxbitrate = %(maxbitrate)d
		vbr = 1
	}
	envelope =
	{
		mode = "RMS"
		window_ms = %(envelope_ms).1f
		threshold = %(threshold)s
	}
}
'''


def with_loop(src):
    """WAV bytes with a smpl chunk looping the whole file (what the game needs to loop a sound)."""
    b = open(src, 'rb').read(); w = wave.open(src); n = w.getnframes()
    body = struct.pack('<9I', 0, 0, round(1e9 / w.getframerate()), 60, 0, 0, 0, 1, 0) + struct.pack('<6I', 0, 0, 0, n - 1, 0, 0)
    b = b + b'smpl' + struct.pack('<I', len(body)) + body
    return b[:4] + struct.pack('<I', len(b) - 8) + b[8:]


IMAGES = ('.png', '.psd')
MARK = '// written by tools/compile.py'


def image_list(content, paths):
    """Write the list the compiler reads images from; a list made by hand is kept as image_compiler.vdata.bak."""
    f = os.path.join(content, 'panorama', 'image_compiler.vdata')
    if os.path.isfile(f) and MARK not in L.read_text(f) and not os.path.exists(f + '.bak'): shutil.copy2(f, f + '.bak')
    rows = '\n'.join(f'        panorama:"file://{{images}}/{p[len("panorama/images/"):]}",' for p in paths)
    L.write_text(f, ENC.split('\n')[0] + f'\n{MARK}\n{{\n    generic_data_type = "panorama_image_list"\n    image_list =\n    [\n{rows}\n    ]\n}}\n'); return f


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--src', required=True); ap.add_argument('--list', required=True)
    ap.add_argument('--name', required=True); ap.add_argument('--encoding', choices=['voice']); ap.add_argument('--addon'); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(); skin = L.load(a.skin)
    if a.addon and a.addon not in [skin.get('csdk.addon'), *(skin.get('csdk.extra_addons', None) or [])]: L.die(f'"{a.addon}" is not an addon of this skin: add it to csdk.extra_addons first')
    content, game = skin.addon('content', a.addon), skin.addon('game', a.addon)
    src = skin.rel(a.src) if not os.path.isabs(a.src) else a.src
    rx = re.compile(skin.get('sounds.loop_regex', r'$^'))
    items = []
    lf = a.list if os.path.isfile(a.list) else skin.rel(a.list)
    if not os.path.isfile(lf): L.die(f'list file missing: {a.list}')
    for line in L.read_text(lf).splitlines():
        p = line.partition('->')[0].strip().strip('"').replace('\\', '/')   # a build list may rename: a_png.vtex_c -> a_psd.vtex_c
        if not p or p.startswith('#'): continue
        stem, ext = os.path.splitext(p)
        m = re.fullmatch(r'(panorama/images/.+)_(png|psd)', stem)
        if m and ext == '.vtex_c': stem, ext = m[1], '.' + m[2]
        ext = '.wav' if ext in ('', '.vsnd_c', '.vsnd') and stem.startswith('sounds/') else ext
        if ext.endswith('_c'): ext = ext[:-2]
        s = os.path.join(src, stem + ext)
        if not os.path.isfile(s): L.die(f'source missing: {s}')
        items.append((stem, ext, s))
    snd = [stem for stem, ext, _ in items if ext == '.wav'] if a.encoding != 'voice' else []
    has = L.loops(skin, snd) if snd else {}
    loop = {s for s in snd if (has[s] if has[s] is not None else rx.search(s))}
    print(f'{len(items)} files, addon {content}')
    if a.dry_run:
        for stem, ext, s in items[:10]: print('  ', s, '->', f'{content}/{stem}{ext}', '(loop)' if stem in loop else '')
        print('dry run: nothing written'); return
    with L.lock(os.path.join(L.TOOLS, '.cache', f"compile_{a.addon or skin.get('csdk.addon')}.lock"), wait=1800, what='another compile of this skin'):
        build(a, skin, items, content, game, loop)


def build(a, skin, items, content, game, loop):
    if a.encoding == 'voice':
        e = skin.get('voice.encoding'); d = os.path.join(content, e['folder']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'encoding.txt'), 'w', newline='\n').write(ENC % e)
    fl = []
    for stem, ext, s in items:
        d = os.path.join(content, stem + ext); os.makedirs(os.path.dirname(d), exist_ok=True)
        same = os.path.exists(d) and os.path.samefile(s, d)   # the source may already be in the addon
        if stem in loop:
            data = open(s, 'rb').read(); data = data if same and b'smpl' in data else with_loop(s)   # read before the file is opened for writing
            with open(d, 'wb') as f: f.write(data)
        elif not same: shutil.copyfile(s, d)
        if ext not in IMAGES: fl.append(d.replace('/', '\\'))
        c = os.path.join(game, L.compiled(stem + ext))
        if os.path.exists(c): os.remove(c)
    pics = [stem + ext for stem, ext, _ in items if ext in IMAGES]
    if pics: fl.append(image_list(content, pics).replace('/', '\\'))
    logs = os.path.join(skin.dir, 'reports', 'logs'); os.makedirs(logs, exist_ok=True)
    lst = os.path.join(logs, f'compile_{a.name}_files.txt'); open(lst, 'w').write('\n'.join(fl) + '\n')
    r = L.run([skin.csdk('compiler'), '-nop4', '-f', '-game', skin.csdk('game_dir'), '-filelist', lst], cwd=os.path.dirname(skin.csdk('compiler')))
    log = (r.stdout + r.stderr).decode(errors='replace'); open(os.path.join(logs, f'compile_{a.name}.log'), 'w', encoding='utf8').write(log)
    print('\n'.join(log.strip().split('\n')[-4:]))
    miss = [stem + ext for stem, ext, _ in items if not os.path.exists(os.path.join(game, L.compiled(stem + ext)))]
    if miss: L.die(f'{len(miss)} compiled files missing, first: {miss[:5]}')
    print('compiled', len(items), f'({len(loop)} loops)' if loop else '')


if __name__ == '__main__':
    main()
