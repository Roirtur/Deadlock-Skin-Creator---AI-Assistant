"""Structural diff of two particle systems (.vpcf KV3 text, e.g. decompiled with vpk.py extract --decompile).

  diff.py A.vpcf B.vpcf

Prints operators/initializers/renderers present in only one file, and changed values of shared top-level keys,
in the short form of kv3.short() (literal values, ranges and curves instead of full KV3 blocks).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kv3 import parse, short


def ops(d):
    out = {}
    for k, v in d.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            for i, x in enumerate(v): out[f'{k}[{i}] {x.get("_class", "")}'] = short(x)
    return out


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    A, B = (parse(open(f, encoding='utf8').read()) for f in sys.argv[1:])
    oa, ob = ops(A), ops(B)
    for k in sorted(set(oa) | set(ob)):
        if k not in ob: print('- ', k, oa[k])
        elif k not in oa: print('+ ', k, ob[k])
        elif oa[k] != ob[k]: print('~ ', k, '\n     A', oa[k], '\n     B', ob[k])
    for k in sorted(set(A) & set(B)):
        if not isinstance(A[k], list) and A[k] != B[k]: print('~ ', k, short(A[k]), '->', short(B[k]))
