"""Hash a folder tree, or compare two snapshots. Used before/after moving or rebuilding things.

  snapshot.py take    DIR OUT.tsv          relative path, bytes, SHA-256 (junctions/links recorded, not followed)
  snapshot.py compare A.tsv B.tsv          same paths with the same hash, changed, only in A, only in B
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skinlib as L


def is_link(p):
    return os.path.islink(p) or (hasattr(os.path, 'isjunction') and os.path.isjunction(p))


def take(root, out):
    paths = []
    for dp, dns, fns in os.walk(root):
        for d in list(dns):
            if is_link(os.path.join(dp, d)): paths.append(os.path.join(dp, d)); dns.remove(d)
        paths += [os.path.join(dp, f) for f in fns]

    def one(p):
        if is_link(p): return p, 0, 'LINK:' + os.readlink(p)
        return p, os.path.getsize(p), L.sha256(p)
    with ThreadPoolExecutor(8) as e, open(out, 'w', encoding='utf8', newline='\n') as o:
        for p, z, h in e.map(one, paths): o.write(f'{L.norm(os.path.relpath(p, root))}\t{z}\t{h}\n')
    print(len(paths), 'entries ->', out)


def read(f):
    return {r[0]: r[2] for r in (l.rstrip('\n').split('\t') for l in open(f, encoding='utf8')) if len(r) == 3}


def compare(a, b):
    A, B = read(a), read(b)
    same = sum(1 for k in A if B.get(k) == A[k]); changed = [k for k in A if k in B and B[k] != A[k]]
    print(f'same {same}  changed {len(changed)}  only in A {len(set(A) - set(B))}  only in B {len(set(B) - set(A))}')
    for k in changed[:20]: print('  changed', k)
    return 0 if not changed and set(A) == set(B) else 2


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] not in ('take', 'compare'): sys.exit(__doc__)
    sys.exit(take(sys.argv[2], sys.argv[3]) if sys.argv[1] == 'take' else compare(sys.argv[2], sys.argv[3]))
