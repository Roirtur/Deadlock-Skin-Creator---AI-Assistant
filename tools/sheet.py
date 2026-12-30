"""Put several pictures into one, so an agent looks once instead of once per picture (every picture stays in its context and costs again each time).

  sheet.py --skin H/S --out reports/renders/STEP/sheet.jpg A.png B.png C.jpg ... [--columns 3] [--width 1500]

Each picture gets its file name under it. Put the reference next to the render it belongs to. Overwrites its own sheet.
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--out', required=True); ap.add_argument('pictures', nargs='+')
    ap.add_argument('--columns', type=int); ap.add_argument('--width', type=int, default=1500); a = ap.parse_args(); skin = L.load(a.skin)
    out = L.norm(os.path.abspath(skin.rel(a.out)))
    if not out.lower().startswith(skin.dir.lower() + '/') or not out.lower().endswith(('.jpg', '.png')): L.die('--out: a .jpg or .png inside the skin folder')
    if out.lower().startswith(skin.dir.lower() + '/reference/'): L.die('--out: reference/ is read-only')
    ps = [next((q for q in (skin.rel(p), p) if os.path.isfile(q)), None) or L.die(f'no picture {p}') for p in a.pictures]
    if out.lower() in [L.norm(os.path.abspath(p)).lower() for p in ps]: L.die('--out is one of the pictures')
    ims = []
    for p in ps:
        try: im = Image.open(p).convert('RGBA')
        except OSError: L.die(f'{p} is not a picture')
        bg = Image.new('RGBA', im.size, (90, 90, 90, 255)); bg.alpha_composite(im); ims.append(bg.convert('RGB'))   # gray shows light and dark cut-outs
    n = max(1, a.columns or min(len(ims), 4 if len(ims) > 6 else 3)); w = max(64, a.width // n); cells = []
    for im in ims: s = min(w / im.width, w * 1.4 / im.height); cells.append(im.resize((max(1, int(im.width * s)), max(1, int(im.height * s)))))
    rows = [cells[i:i + n] for i in range(0, len(cells), n)]; hs = [max(c.height for c in r) + 16 for r in rows]
    sheet = Image.new('RGB', (w * n, sum(hs)), (40, 40, 40)); d = ImageDraw.Draw(sheet); y = 0
    for r, (row, h) in enumerate(zip(rows, hs)):
        for c, im in enumerate(row):
            sheet.paste(im, (c * w + (w - im.width) // 2, y)); d.text((c * w + 4, y + h - 14), os.path.basename(ps[r * n + c]).encode('latin-1', 'replace').decode('latin-1'), fill='white')
        y += h
    os.makedirs(os.path.dirname(out), exist_ok=True); sheet.save(out, quality=88); print(out, f'{sheet.width}x{sheet.height}, {len(ims)} pictures')


if __name__ == '__main__':
    main()
