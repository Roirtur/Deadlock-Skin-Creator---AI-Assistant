"""Generate one sound effect with the user's own ElevenLabs account (sounds only, never a voice). Costs credits of that account.

  generate.py --check                                        is a key there? (free, sends nothing; exit code 1 if not)
  generate.py --skin H/S --text "Video game sound effect, ..." --out source/sounds/raw/NAME.wav [--seconds 1.5] [--loop] [--influence 0.5]

The key is the variable ELEVENLABS_API_KEY or that line in the file .env of the workspace; the user puts it there. It is never printed.
--out is a path in the skin's folder. Writes a 44.1 kHz 16-bit WAV and, next to it, FILE.json with the prompt. Never overwrites.
The approved plan sets how many may be made: skin.json sounds.generations. Each one is written to source/sounds/generations.log before it is asked for, and the tool stops at that number.
One that ElevenLabs refused, or that never reached it, is taken off again. No answer in time stays counted: it may have cost credits.
"""
import argparse, http.client, json, os, subprocess, sys, urllib.error, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import skinlib as L

URL = os.environ.get('ELEVENLABS_TEST_URL') or 'https://api.elevenlabs.io'
NO_KEY = 'no ElevenLabs key: the user makes one at elevenlabs.io (Developers > API keys) and writes ELEVENLABS_API_KEY=<key> into the file .env in this folder. Their own sound files work without it'


def take(skin, log, name, limit):
    """Write one generation to the log, before it is asked for: agents calling at the same time can't pass the limit together."""
    with L.lock(os.path.join(skin.dir, 'work', '.generations.lock')):
        lines = L.read_text(log).splitlines() if os.path.isfile(log) else []
        if len(lines) >= limit: L.die(f'{len(lines)} of {limit} approved generations are used. More cost the user credits: stop and ask for them in your report')
        L.write_text(log, '\n'.join(lines + [name]) + '\n'); return len(lines) + 1


def give_back(skin, log, name):
    """Take one line off again: this one cost nothing."""
    with L.lock(os.path.join(skin.dir, 'work', '.generations.lock')):
        lines = L.read_text(log).splitlines()
        if name in lines: lines.remove(name); L.write_text(log, ''.join(x + '\n' for x in lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true'); ap.add_argument('--skin'); ap.add_argument('--text'); ap.add_argument('--out'); ap.add_argument('--seconds', type=float)
    ap.add_argument('--loop', action='store_true'); ap.add_argument('--influence', type=float, default=0.3); a = ap.parse_args(); key = L.elevenlabs_key()
    if not key: L.die(NO_KEY)
    if a.check: print('ok: an ElevenLabs key is there (not tried: that would cost credits)'); return
    if not a.skin or not a.text or not a.out: L.die('--skin, --text and --out are needed')
    skin = L.load(a.skin); a.out = skin.rel(a.out)
    if not L.norm(os.path.abspath(a.out)).lower().startswith(skin.dir.lower() + '/'): L.die(f'--out must be inside {skin.dir}')
    if a.seconds is not None and not 0.5 <= a.seconds <= 30: L.die('--seconds: 0.5 to 30 (generate 0.5 and cut it for a shorter sound)')
    if os.path.exists(a.out): L.die(f'{a.out} exists: choose another name')
    limit = skin.get('sounds.generations', None); log = skin.rel('source/sounds/generations.log'); name = os.path.basename(a.out)
    if not isinstance(limit, int): L.die('skin.json sounds.generations is not set: it is the number of generations in the plan the user approved (tools/steps.py set sounds.generations <n>)')
    body = dict(text=a.text, model_id='eleven_text_to_sound_v3', prompt_influence=a.influence, loop=a.loop, **({'duration_seconds': a.seconds} if a.seconds else {}))
    q = urllib.request.Request(URL + '/v1/sound-generation?output_format=mp3_44100_128', json.dumps(body).encode(), {'xi-api-key': key, 'Content-Type': 'application/json'})
    used = take(skin, log, name, limit)
    try:
        with urllib.request.urlopen(q, timeout=120) as r: mp3 = r.read()
    except urllib.error.HTTPError as e:
        if e.code < 500: give_back(skin, log, name)
        why = {401: 'the key is not accepted, or may not make sound effects', 402: 'the account needs a paid plan or more credits', 429: 'too many requests or no credits left'}.get(e.code, 'refused')
        L.die(f'ElevenLabs: {why} ({e.code}) {e.read().decode("utf8", "replace")[:300]}')
    except urllib.error.URLError as e: give_back(skin, log, name); L.die(f'ElevenLabs could not be reached: {e}')
    except (OSError, http.client.HTTPException) as e: L.die(f'ElevenLabs did not finish its answer: {e!r}. It may have cost credits, so it stays counted ({used} of {limit}). Do not simply try again: say it in your report')
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-n', '-f', 'mp3', '-i', '-', '-ar', '44100', '-c:a', 'pcm_s16le', a.out], input=mp3, capture_output=True)
    if r.returncode or not os.path.isfile(a.out): L.die('the answer was not a sound: ' + r.stderr.decode('utf8', 'replace')[-300:])
    L.write_json(os.path.splitext(a.out)[0] + '.json', body); print(a.out, f'({used} of {limit} generations)')


if __name__ == '__main__':
    main()
