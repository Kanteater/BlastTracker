"""An open hat or a cymbal from two real hits, a hard and a soft one.   (bp-venv; make.py and cymbals_two.py use it)
One hit can't show what a soft one sounds like: the hiss dies down and a few notes are left ringing, on every cymbal in its own way (hats.md).
Every note has two levels and two fades, the noise and the bands two sets of curves; a hit of strength s (0 hard, 1 soft) takes them in between, straight in dB.
The soft hit should be one the plugin can play: at most 21 dB under the hard one. Softer ones pull the middle the wrong way."""
import numpy as np, hats_open as O; from hats_open import SR, LEAD
SEC = 4.
def cutto(x): x = x[:LEAD + int(SEC * SR)]; return x / np.abs(x).max() * .5
def pairs(f, g, a, b):
    """the same note in both hits: closest pitch first, within 2 Hz or a thousandth"""
    k = [(abs(f[i] - g[j]), i, j) for i in range(len(f)) for j in np.where(np.abs(g - f[i]) < np.maximum(2, f[i] * .001))[0]]; U, V, o = set(), set(), []
    for _, i, j in sorted(k):
        if i not in U and j not in V: U.add(i); V.add(j); o.append((i, j))
    return o
def two(xh, xs, gone=20., keep=1000, tell=lambda: None):
    """xh, xs: a hard and a soft hit of the same thing. A note that only one of them has is 'gone' dB down in the other; the noise then fills up what the notes that are kept leave open in each"""
    xh, xs = cutto(xh), cutto(xs); h = O.learn(xh); tell(); s = O.learn(xs); tell(); H, S = h['B'], s['B']; dB = lambda B, r: 20 * np.log10(np.hypot(B[:, 2], B[:, 3]) + 1e-12) - r['own']; ph = lambda B: np.angle(B[:, 2] + 1j * B[:, 3]); a, b, pa, pb = dB(H, h), dB(S, s), ph(H), ph(S); P = pairs(H[:, 0], S[:, 0], H, S); ui, uj = {i for i, _ in P}, {j for _, j in P}
    N = np.array([(H[i, 0], H[i, 1], S[j, 1], a[i], b[j], pa[i]) for i, j in P] + [(H[i, 0], H[i, 1], H[i, 1], a[i], a[i] - gone, pa[i]) for i in range(len(H)) if i not in ui] + [(S[j, 0], S[j, 1], S[j, 1], b[j] - gone, b[j], pb[j]) for j in range(len(S)) if j not in uj])
    en = lambda l, d: 10 ** (l / 10) * np.exp(-.1 * d) / d; share = lambda l, d, X: en(l, d) / (X[np.clip(np.round(3 * np.log2(N[:, 0] / O.FC[0])), 0, 29).astype(int)] + 1e-20); band = lambda l, d: np.bincount(np.clip(np.round(3 * np.log2(N[:, 0] / O.FC[0])), 0, 29).astype(int), en(l, d), 30)
    N = N[np.argsort(-np.maximum(share(N[:, 3], N[:, 1], band(N[:, 3], N[:, 1])), share(N[:, 4], N[:, 2], band(N[:, 4], N[:, 2]))))[:keep]]; N = N[np.argsort(N[:, 0])]
    end = lambda x, r, d, l, p: O.around(x, np.c_[N[:, 0], d, 10 ** ((l + r['own']) / 20) * np.cos(p), 10 ** ((l + r['own']) / 20) * np.sin(p)], r['droop']); h, s = end(xh, h, N[:, 1], N[:, 3], N[:, 5]), end(xs, s, N[:, 2], N[:, 4], N[:, 5])
    m = max(h['duck'].shape[1], s['duck'].shape[1]); e = max(h['E'].shape[1], s['E'].shape[1]); lift = lambda v: np.pad(v, ((0, 0), (0, m - v.shape[1])), mode='edge')
    def fill(v):          # the shorter one fades on as fast as it did at its end
        n = v.shape[1]; q = min(4, n - 1); f = np.minimum(0, (v[:, -1] - v[:, -1 - q]) / (O.KT[n - 1] - O.KT[n - 1 - q])); return np.c_[v, v[:, -1:] + f[:, None] * (O.KT[n:e] - O.KT[n - 1])[None]]
    return dict(N=N, duck=(lift(h['duck']), lift(s['duck'])), E=(fill(h['E']) - h['own'], fill(s['E']) - s['own']), droop=(h['droop'], s['droop']), both=len(P), n=max(h['n'], s['n']), own=h['own'])
def at(r, s):
    """the recipe of a hit of strength s (0 the hard one, 1 the soft one), at loudness 0; past the soft or the hard end it stays as it is"""
    s = float(np.clip(s, 0, 1)); q = lambda a, b: a * (1 - s) + b * s; N = r['N']; d = np.exp(q(np.log(N[:, 1]), np.log(N[:, 2]))); a = 10 ** (q(N[:, 3], N[:, 4]) / 20)
    return dict(B=np.c_[N[:, 0], d, a * np.cos(N[:, 5]), a * np.sin(N[:, 5])], duck=q(*r['duck']), E=q(*r['E']), droop=q(*r['droop']), n=r['n'])
def between(r, s, seed=0, d=0., **k): return O.hit(at(r, s), d, seed, bright=0., **k)
