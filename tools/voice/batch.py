"""Render the hero's voice lines with the skin's preset (DSP only, the game's own recordings).

  batch.py --skin H/S [--out DIR] [--resume | --force] [--only name ...] [--list FILE] [--workers N]

Reads from skin.json: voice.files (game paths, one per line, as .vsnd_c), voice.originals (folder with the
game MP3s at their game paths), voice.preset, voice.ceiling (per-file limiter ceilings, optional),
voice.batch_params (optional overrides of PARAMS below). Writes WAV masters to voice.masters (or --out),
at their game paths, and a log to voice.batch_log (default reports/voice/data/batch_log.json).
Existing masters are never overwritten without --force (they are what was compiled into the release). A run that was cut off goes on with
--resume: lines that are there are kept. That is refused when the preset has changed since.

Per line, on top of the preset: the tail fits the free space at the end of the line, the fade never starts
inside the speech, the limiter ceiling is PARAMS.ceiling_dbtp (or the per-file value), loudness of lines
shorter than short_s is measured padded to short_s, and their sample peak is kept at or under the original's.
"""
import argparse, hashlib, json, os, sys, time
import numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '../sound')]
import skinlib as L

PARAMS = dict(sr=44100, speech_db=-45, tail_budget_ms=250, tail_max_ms=150, fade_min_ms=20, fade_max_ms=250, ceiling_dbtp=-1.8, short_s=0.4)


def one(job):
    import render; from measure import load
    p, src, out, preset, ceiling, K = job
    t0 = time.time(); x = load(src)[0][:, 0]; n = len(x); sr = K['sr']; h = sr // 100
    r = np.sqrt(np.convolve(x ** 2, np.ones(h) / h, 'valid')); k = np.nonzero(r > 10 ** (K['speech_db'] / 20))[0]
    end = (k[-1] + h) / sr if len(k) else n / sr
    free = n / sr - end; tail = int(np.clip(K['tail_budget_ms'] - free * 1000, 0, K['tail_max_ms']))
    fade = max(K['fade_min_ms'], min(K['fade_max_ms'], int((n / sr + tail / 1000 - end) * 1000)))
    P = dict(preset); P.update(tail_ms=tail, fade_out_ms=fade, peak_ceiling_dbtp=K['ceiling_dbtp'])
    if n < K['short_s'] * sr: P['lufs_pad_s'] = K['short_s']
    if ceiling is not None: P['peak_ceiling_dbtp'] = ceiling
    os.makedirs(os.path.dirname(out), exist_ok=True); part = out[:-4] + '.part.wav'; info = render.render(src, P, part); info['ceiling'] = P['peak_ceiling_dbtp']
    if n < K['short_s'] * sr:
        y = load(part)[0][:, 0]; t = min(20 * np.log10(np.abs(x).max()), 20 * np.log10(np.abs(y).max())); g = t - 20 * np.log10(np.abs(y).max())
        if g < 0: render.write(part, y * 10 ** (g / 20))
        info['short_peak_gain_db'] = round(g, 2)
    os.replace(part, out)   # a master is there only when it is complete
    info.update(tail_ms=tail, fade_ms=fade, speech_end=round(end, 3), n_orig=n, sec=round(time.time() - t0, 1))
    return p, {k: (float(v) if isinstance(v, (float, np.floating)) else int(v)) for k, v in info.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); ap.add_argument('--out'); ap.add_argument('--force', action='store_true'); ap.add_argument('--resume', action='store_true')
    ap.add_argument('--only', nargs='*'); ap.add_argument('--list'); ap.add_argument('--workers', type=int, default=min(60, max(1, (os.cpu_count() or 4) - 2)))   # Windows allows 61
    a = ap.parse_args(); skin = L.load(a.skin)
    K = dict(PARAMS, **skin.get('voice.batch_params', {}))
    lf = (a.list if os.path.isfile(a.list) else skin.rel(a.list)) if a.list else skin.path('voice.files')
    if not os.path.isfile(lf): L.die(f'list of voice lines missing: {lf}')
    files = [l.strip().replace('\\', '/').removesuffix('.vsnd_c') for l in L.read_text(lf).splitlines() if l.strip()]
    if a.only: files = [f for f in files if any(f.endswith('/' + o) for o in a.only)]
    preset = json.load(open(skin.path('voice.preset'), encoding='utf8'))
    cf = skin.path('voice.ceiling', None); ce = json.load(open(cf)) if cf and os.path.exists(cf) else {}
    out = skin.rel(a.out) if a.out else skin.path('voice.masters')
    logf = skin.rel(skin.get('voice.batch_log', 'reports/voice/data/batch_log.json')) if not a.out else os.path.join(out, 'batch_log.json')
    log = json.load(open(logf)) if os.path.exists(logf) else {}
    mark = hashlib.sha256(json.dumps([preset, K], sort_keys=True).encode()).hexdigest()[:16]
    if a.resume and log.get('_preset') not in (None, mark): L.die('the preset has changed since that run, so the finished lines would not match: use --force to make all of them again')
    if not (a.list or a.only) or '_preset' not in log: log['_preset'] = mark
    kept = 0; jobs = []

    def save(): os.makedirs(os.path.dirname(logf), exist_ok=True); L.write_text(logf, json.dumps(log, indent=0))
    for p in files:
        o = os.path.join(out, p + '.wav')
        if os.path.exists(o) and a.resume: kept += 1; continue
        if os.path.exists(o) and not a.force: L.die(f'{o} exists: --resume goes on with a run that was cut off, --out makes a test folder, --force makes all again')
        jobs.append((p, os.path.join(skin.path('voice.originals'), p + '.mp3'), o, preset, ce.get(p), K))
    save()
    with ProcessPoolExecutor(a.workers) as e:
        for i, (p, info) in enumerate(e.map(one, jobs, chunksize=1)):
            log[p] = info
            if len(jobs) < 20 or i % 100 == 0: print(i, p, info, flush=True); save()
    save(); print('done', len(jobs), '->', out, f'({kept} were there already)' if kept else '')


if __name__ == '__main__':
    main()
