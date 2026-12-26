"""Closed hats: which way of making them comes closest to real hits it never heard?   python closed_two_ways.py ["rusty closed" ...]   (bp-venv)
Ways: the open hat's (notes and noise, hats_open.py), with its own rule for soft hits or the closed hats' setting (own kit left out), and from two hits (hats_two.py). The fitter's way (fit.py): closed_fit.py, on the same numbers.
Prints: the hit rebuilt | new equal hits | soft hits by strength, dB off by band and moment after loudness is taken out; and how alike the fine lines of equal hits are (hiss: 0)."""
import os, sys, time; from toms_sets import *
import hats_open as O, hats_two as T; from hats_measure import tonal; from bands import FM, MM, MT, table; from hats_prep import down
OUT = os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/hats/'; EACH = np.load(OUT + 'hat_setting_closed.npz')['each']; KITS = ['dp', 'rusty', 'unruly']
def setting(skip=None):
    """as hats_summary.merge, with one kit left out"""
    A = EACH[[i for i, k in enumerate(KITS) if k != skip]]; n = np.isfinite(A).sum(0); mean = np.where(n > 0, np.nanmean(np.where(n > 0, A, 0), 0), 0); sd = np.where(n > 1, np.nanstd(np.where(n > 0, A, 0), 0, ddof=1), .3); u = mean * mean ** 2 / (mean ** 2 + sd ** 2 / np.maximum(n, 1) + 1e-9)
    for m in range(1, 6): u[:, m] = np.where(n[:, m] == 0, u[:, m - 1], u[:, m])
    return np.nan_to_num(u)
def shaped(r, d, slope):
    """the setting laid over a recipe for a hit d dB under it: bands of 1/3 octave, so it goes on the notes' curves and the noise alike"""
    f = np.interp(np.log(O.FC), np.log(FM), np.arange(len(FM))); i = np.minimum(f.astype(int), len(FM) - 2); u = (f - i)[:, None]; S = (1 - u) * slope[i] + u * slope[i + 1]; on = lambda v: v + d * np.array([np.interp(np.log(O.KT[:v.shape[1]] + .002), np.log(MM + .002), s) for s in S]); return dict(r, duck=on(r['duck']), E=on(r['E']))
def real(h):
    X = [x for x in (cut(p, .8)[0] for p, *_ in HATS[h]) if np.abs(x).max() > 1e-4]; L = np.array([level(x) for x in X]); o = np.argsort(L)[::-1]; return X, L, o, o[len(o) // 6]
def marks(h, X, L, o, i):
    tab = lambda y: table(y, MT) - level(y); R = [tab(x) for x in X]; own = table(X[i], MT); ok = own > own.max() - 45; near = [j for j in o if j != i and abs(L[j] - L[i]) < 3][:10]; soft = [j for j in o if -21.5 < L[j] - L[i] < -5]; M = lambda J: np.mean([R[j] for j in J], 0)
    return tab, R, ok, near, soft, M, lambda a, b: np.abs(a - b)[ok].mean()
if __name__ == '__main__':
    names = sys.argv[1:] or ['dp closed', 'rusty closed', 'unruly closed', 'rusty tight', 'unruly tight']
    if names[0] == 'save':
        o = {}
        for h in ('dp closed', 'rusty closed', 'unruly closed'): X, L, q, i = real(h); _, R, ok, near, soft, *_ = marks(h, X, L, q, i); o.update({f'{h}|{k}': v for k, v in dict(R=np.array(R), L=L, S=setting(h.split()[0]), near=near, soft=soft, i=i, ok=ok).items()})
        np.savez(names[1], **o); sys.exit()
    for h in names:
        X, L, o, i = real(h); tab, R, ok, near, soft, M, dist = marks(h, X, L, o, i); S = setting(h.split()[0]); t = time.time(); ways = {}
        a = np.array([dist(R[j], M([k for k in near + [i] if k != j])) for j in near]).mean(); ton = tonal([X[j] for j in near[:6]], .02, .12)
        print(f'\n{h}: {len(X)} hits, learned from one; {len(near)} equal, {len(soft)} softer down to {min(L[soft] - L[i]) if soft else 0:.0f} dB. Real equal hits {a:.1f} dB apart; alike above 1.7 kHz ' + ' '.join(f'{q[1]:.2f}' for q in ton[2:]))
        r = {k: O.learn(X[i], keep=k) for k in (1000, 200)}; r[0] = O.around(X[i], r[200]['B'][:1, :4] * [1, 1, 0, 0], r[200]['droop']); tl = time.time() - t
        for k in r: ways[f'{k:4d} notes, open rule'] = lambda d, s, v=1., q=r[k]: O.hit(q, d, s, v); ways[f'{k:4d} notes, setting'] = lambda d, s, v=1., q=r[k]: O.hit(shaped(q, d, S), d, s, v, bright=0.)
        ways['recording turned down'] = lambda d, s, v=1.: X[i]
        inside = [j for j in soft if L[j] - L[i] > -21]
        if inside:
            js = min(inside, key=lambda j: L[j]); far = L[js] - L[i]; w = T.two(X[i], X[js]); ways['two hits'] = lambda d, s, v=1.: T.between(w, d / far, s, d + L[i], vary=v)
        for n, f in ways.items():
            e = {j: dist(tab(f(L[j] - L[i], 100 + j)), R[j]) for j in soft if not (n == 'two hits' and j == js)}; q = lambda lo, hi: np.mean([v for j, v in e.items() if lo <= L[j] - L[i] < hi] or [np.nan]); eq = [f(0., 9 + s) for s in range(6)]
            print(f'  {n:24s} rebuilt {dist(tab(f(0., 0, 0.)), R[i]):.1f} | equal {np.mean([dist(tab(y), M(near)) for y in eq[:4]]) if near else np.nan:.1f} | -5..-10 {q(-10, -5):.1f}  -10..-15 {q(-15, -10):.1f}  -15..-21 {q(-21.5, -15):.1f}  all {np.mean(list(e.values())):.1f} | alike ' + ' '.join(f'{v[1]:.2f}' for v in tonal(eq, .02, .12)[2:]), flush=True)
        print(f'  ({tl:.0f} s to learn, {time.time() - t:.0f} s in all; notes kept: {len(r[1000]["B"])})')
