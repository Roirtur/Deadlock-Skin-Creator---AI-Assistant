"""What a skin has cost so far: the tokens of each step, from Claude Code's own logs on this computer. Reads numbers only, sends nothing.

  usage.py --skin H/S

requests   how often the agent asked the model
start/max  tokens in its context at the first request and at the biggest one (everything is sent again with every request)
new        tokens sent for the first time       again   tokens sent again (they cost about a tenth)       out   tokens written (they cost about five times)
lead       the main sessions that started agents for this skin (a session used for other things counts completely)
"""
import argparse, collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L


def log(path, skin):
    """(step or 'lead' or None, model, contexts per request, new, again, out) of one log file."""
    use = {}; step = None; rx = re.compile(r'Skin ' + re.escape(skin) + r'\. Step (\w+)'); sub = '/subagents/' in L.norm(path)
    with open(path, encoding='utf8', errors='replace') as f:
        for line in f:
            if step is None:
                m = rx.search(line)
                if m: step = m[1] if sub else 'lead'
            if '"usage"' not in line: continue
            try: m = json.loads(line).get('message') or {}
            except (ValueError, AttributeError): continue
            if isinstance(m, dict) and m.get('role') == 'assistant' and m.get('usage'): use[m.get('id')] = (m['usage'], m.get('model') or '')
    u = [x[0] for x in use.values()]; s = lambda k: sum(x.get(k) or 0 for x in u)
    ctx = [sum(x.get(k) or 0 for k in ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')) for x in u]
    return step, next(iter(use.values()))[1] if use else '', ctx, s('input_tokens') + s('cache_creation_input_tokens'), s('cache_read_input_tokens'), s('output_tokens')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skin', required=True); a = ap.parse_args(); skin = L.load(a.skin); name = '/'.join(skin.dir.split('/')[-2:])
    base = os.path.join(os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'), 'projects', re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(L.ROOT)))
    rows = collections.OrderedDict(); order = [s['id'] for s in skin.own.get('steps') or []]
    for p in glob.glob(glob.escape(base) + '/**/*.jsonl', recursive=True):
        step, model, ctx, new, again, out = log(p, name)
        if not step or not ctx: continue
        r = rows.setdefault(step, [set(), 0, 0, ctx[0], 0, 0, 0, 0]); r[0].add(model.replace('claude-', '')); r[1] += 1; r[2] += len(ctx); r[4] = max(r[4], *ctx); r[5] += new; r[6] += again; r[7] += out
    if not rows: print(f'nothing logged for {name} yet'); return
    k = lambda n: f'{n / 1e6:.2f}M' if n >= 1e6 else f'{n / 1e3:.0f}k'
    print(f'{"step":<34}{"model":<14}{"runs":>5}{"requests":>9}{"start":>7}{"max":>7}{"new":>8}{"again":>8}{"out":>8}')
    for s, r in sorted(rows.items(), key=lambda x: (x[0] != 'lead', order.index(x[0]) if x[0] in order else 99)):
        print(f'{s:<34}{"/".join(sorted(r[0]))[:13]:<14}{r[1]:>5}{r[2]:>9}{k(r[3]):>7}{k(r[4]):>7}{k(r[5]):>8}{k(r[6]):>8}{k(r[7]):>8}')
    t = [sum(r[i] for r in rows.values()) for i in (2, 5, 6, 7)]
    print(f'total: {t[0]} requests, {k(sum(t[1:]))} tokens ({k(t[1])} new, {k(t[2])} sent again, {k(t[3])} written)')


if __name__ == '__main__':
    main()
