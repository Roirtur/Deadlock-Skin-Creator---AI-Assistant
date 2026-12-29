"""Build the style reference: one PDF with every playable Deadlock hero in the look the game ships, from your own game files.

  style_reference.py build [--force] [--workers 4]     style_reference/deadlock_heroes.pdf (a few minutes)
  style_reference.py page  HERO [HERO ...]             that hero's page as an image in style_reference/pages/, prints the paths
  style_reference.py check                             exit code 0 if the PDF is there and matches the installed game version

Pages 1-2: all heroes side by side, each with its page number. Then one page per hero: the game's own hero card, front, three quarters,
back, and a close-up of the head. Only the game's original files are read (pak01), never installed mods, so no custom skin is ever in it.
Installed game data stays on this computer: the PDF is ignored by git and must not be shared.
"""
import argparse, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L
from PIL import Image, ImageDraw, ImageFont

DIR = os.path.join(L.ROOT, 'style_reference'); PDF = os.path.join(DIR, 'deadlock_heroes.pdf'); INFO = os.path.join(L.TOOLS, '.cache', 'style_reference.json')
VIEWS = ('front', 'side', 'back', 'head'); BG = (32, 32, 36); FG = (235, 230, 215)
W, H = 1900, 860


def font(n):
    try: return ImageFont.truetype('georgia.ttf', n)
    except OSError: return ImageFont.load_default(n)


def label(h): return (h['name'] or h['id']).replace('_', ' ').title()


def key(h): return os.path.basename(os.path.dirname(h['model']))


def game_key(d):
    st = os.stat(os.path.join(d['game']['root'], d['game']['vpk'])); return f'{st.st_size}-{int(st.st_mtime)}'


def blender(d):
    b = d.get('blender', '')
    if not os.path.isfile(b): L.die('Blender not found (tools/defaults.json "blender"): run /setup')
    return b


def paste(page, im, box):
    im = im.convert('RGBA'); im.thumbnail((box[2], box[3]), Image.LANCZOS)
    page.paste(im, (box[0] + (box[2] - im.width) // 2, box[1] + (box[3] - im.height) // 2), im)


def hero_page(h, n, tmp):
    pg = Image.new('RGB', (W, H), BG); dr = ImageDraw.Draw(pg)
    dr.text((30, 18), label(h), font=font(44), fill=FG); dr.text((W - 330, 30), f'{h["id"]}  ·  page {n}', font=font(24), fill=(150, 150, 150))
    c = os.path.join(tmp, 'img', os.path.splitext(h['card'])[0] + '.png')
    if h['card'] and os.path.isfile(c): paste(pg, Image.open(c), (20, 100, 290, 730))
    x = 320
    for v, w in zip(VIEWS, (400, 400, 400, 370)):
        im = Image.open(os.path.join(tmp, 'r', f'{key(h)}_{v}.png')).convert('RGB')
        if v != 'head':
            cut = int(im.width * .22) if narrow(im) else 0; im = im.crop((cut, 0, im.width - cut, im.height))
        paste(pg, im, (x, 90, w - 10, 750)); x += w
    return pg


def narrow(im):
    """True if nothing but background is in the outer 22 % on both sides."""
    from PIL import ImageChops
    diff = ImageChops.difference(im, Image.new('RGB', im.size, im.getpixel((2, 2)))).convert('L').point(lambda v: 255 if v > 14 else 0)
    box = diff.getbbox(); return not box or (box[0] > im.width * .22 and box[2] < im.width * .78)


def overview(rows, first, tmp, pages):
    pg = Image.new('RGB', (W, 1180), BG); dr = ImageDraw.Draw(pg); cw, ch = W // 7, 1100 // 3
    dr.text((24, 14), 'Deadlock: the look of every playable hero' + (' (2)' if first else ''), font=font(36), fill=FG)
    for i, h in enumerate(rows):
        x, y = i % 7 * cw, 72 + i // 7 * ch
        paste(pg, Image.open(os.path.join(tmp, 'r', f'{key(h)}_side.png')), (x + 4, y, cw - 8, ch - 38))
        dr.text((x + 14, y + ch - 36), f'{label(h)}  p. {pages[h["id"]]}', font=font(22), fill=FG)
    return pg


def build(a, d):
    if os.path.isfile(PDF) and not a.force and current(d): print('already up to date:', L.norm(PDF)); return
    heroes = sorted((h for h in L.heroes() if h['playable']), key=label)
    vpk = os.path.join(d['game']['root'], d['game']['vpk']); exe = d['s2v'] if os.path.isabs(d['s2v']) else os.path.join(L.ROOT, d['s2v'])
    with tempfile.TemporaryDirectory(prefix='styleref_') as tmp:
        tmp = L.norm(tmp); os.makedirs(tmp + '/r')

        def s2v(filt, out, *more):
            r = L.run([exe, '-i', vpk, '-f', filt, '-o', out, '-q', *more])
            if r.returncode: print('WARN: Source2Viewer-CLI:', filt[:80], (r.stdout + r.stderr).decode(errors='replace')[-200:], file=sys.stderr)
        jobs = [(','.join(h['card'] for h in heroes if h['card']), tmp + '/img/', '-d', '--threads', '4')]
        jobs += [(h['model'] + '_c', tmp + '/glb/', '--gltf_export_format', 'glb', '--gltf_export_materials', '--gltf_textures_adapt') for h in heroes]
        with ThreadPoolExecutor(a.workers) as ex: list(ex.map(lambda j: s2v(*j), jobs))
        glb = {h['id']: tmp + '/glb/' + h['model'][:-5] + '.glb' for h in heroes}
        ok = [h for h in heroes if os.path.isfile(glb[h['id']])]
        print(f'{len(ok)} of {len(heroes)} hero models read from the game; rendering', flush=True)

        def render(part):
            r = L.run([blender(d), '--background', '--factory-startup', '--python', os.path.join(L.TOOLS, 'model', 'render_heroes.py'), '--', tmp + '/r', '760', *[glb[h['id']] for h in part]])
            for l in (r.stdout + r.stderr).decode(errors='replace').splitlines():
                if l.startswith('FAILED'): print('WARN:', l, file=sys.stderr)
        with ThreadPoolExecutor(a.workers) as ex: list(ex.map(render, [ok[i::a.workers] for i in range(a.workers)]))
        done = [h for h in ok if all(os.path.isfile(f'{tmp}/r/{key(h)}_{v}.png') for v in VIEWS)]
        if not done: L.die('no hero could be rendered')
        n_over = -(-len(done) // 21); pages = {h['id']: n_over + 1 + i for i, h in enumerate(done)}
        ims = [overview(done[i * 21:(i + 1) * 21], i, tmp, pages) for i in range(n_over)] + [hero_page(h, pages[h['id']], tmp) for h in done]
        os.makedirs(DIR, exist_ok=True); part = os.path.join(DIR, '.unfinished.pdf')
        ims[0].save(part, 'PDF', save_all=True, append_images=ims[1:], resolution=120, quality=88); os.replace(part, PDF)
    shutil.rmtree(os.path.join(DIR, 'pages'), ignore_errors=True)
    L.write_json(INFO, dict(key=game_key(d), pages={k: v for h in done for k, v in ((h['id'], pages[h['id']]), (h['name'], pages[h['id']]), (key(h), pages[h['id']]))}, count=n_over + len(done)))
    miss = [label(h) for h in heroes if h not in done]
    print(f'{L.norm(PDF)}: {len(done)} heroes, {n_over + len(done)} pages, {os.path.getsize(PDF) / 1e6:.1f} MB' + (f'; MISSING: {", ".join(miss)}' if miss else ''))


def current(d): return os.path.isfile(INFO) and L.read_json(INFO).get('key') == game_key(d)


def page(names):
    """The page image is stored inside the PDF as a JPEG: read it back without any PDF program."""
    if not os.path.isfile(PDF) or not os.path.isfile(INFO): L.die('no style reference yet: run style_reference.py build')
    info = L.read_json(INFO); b = open(PDF, 'rb').read(); jp = []; i = 0
    while (i := b.find(b'/DCTDecode', i)) >= 0:
        s = b.index(b'stream', i); s += 8 if b[s + 6:s + 8] == b'\r\n' else 7; e = b.index(b'endstream', s); jp.append(b[s:e]); i = e
    if len(jp) != info['count']: L.die('the PDF does not match its index: run style_reference.py build --force')
    os.makedirs(os.path.join(DIR, 'pages'), exist_ok=True)
    for n in names:
        want = range(1, min(info['pages'].values())) if n == 'all' else [info['pages'].get(n) or L.die(f'no hero "{n}" in the style reference: {", ".join(sorted(info["pages"]))}')]
        for p in want:
            out = os.path.join(DIR, 'pages', f'{n}_{p}.jpg' if n == 'all' else f'{n}.jpg')
            with open(out, 'wb') as f: f.write(jp[p - 1])
            print(L.norm(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['build', 'page', 'check']); ap.add_argument('heroes', nargs='*', help='hero names, or "all" for the overview')
    ap.add_argument('--force', action='store_true'); ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args(); d = L.defaults()
    if a.cmd == 'build': build(a, d)
    elif a.cmd == 'page': page([x.lower() for x in a.heroes] or ['all'])
    else:
        ok = os.path.isfile(PDF) and current(d); print('up to date' if ok else 'missing or older than the installed game: run style_reference.py build'); sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
