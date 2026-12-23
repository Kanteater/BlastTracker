"""Swoops in the attack: when the energy of each pitch range arrives after contact.  python swoop.py <patch file> [more patch files]
A sound swoops down when high ranges come (and go) clearly before low ones, or when all of them come late. Middle = energy-weighted time in the first 45 ms, length = time holding the middle 80% of the energy."""
import sys, numpy as np, core, anykick as ak, check, noise as nz, render as rd
SR = nz.SR; B = [(120, 250), (250, 500), (500, 800), (800, 1250), (1250, 2000), (2000, 3200), (3200, 5000), (5000, 9000)]; A0, A1 = -.004, .045
def times(x, c):
    o = []
    for lo, hi in B: e = core.bp(x, SR, lo, hi, 2)[int((c + A0) * SR):int((c + A1) * SR)] ** 2; e = np.maximum(e - (core.bp(x, SR, lo, hi, 2)[-5000:] ** 2).mean(), 0); k = np.cumsum(e) / e.sum(); t = 1e3 * (A0 + np.arange(len(e)) / SR); o.append([(e * t).sum() / e.sum(), t[np.searchsorted(k, .1)], t[np.searchsorted(k, .9)]])
    return np.array(o)
def copies(P, l, n=8, mark=None, **k): return [(ak.hit(P[0], P[1], mark[l - 1], np.random.default_rng(q), **k) + rd.hiss(P[0], int(.6 * SR), np.random.default_rng(900 + q)), nz.LEAD) for q in range(n)]
if __name__ == '__main__':
    P = [ak.load(f) for f in sys.argv[1:]]; mark = ak.load(sys.argv[1].split('_')[0] + '_full')[1].mark; print('ms after contact: middle (10% - 90% of the energy)      ' + ' '.join(f'{lo:>6d}-{hi:<6d}' for lo, hi in B))
    for l in (4, 7, 9, 11, 14):
        for n, X in [('real', check.real(P[0][2]['name'], l))] + [(f, copies(p, l, mark=mark)) for f, p in zip(sys.argv[1:], P)]: q = np.mean([times(*x) for x in X], 0); print(f'  strength {l:2d} {n:32s}         ' + ' '.join(f'{a:4.0f}({b:2.0f}-{c:2.0f}) ' for a, b, c in q))
