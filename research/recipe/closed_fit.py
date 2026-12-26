"""The fitter's way for closed_two_ways.py: the same marks for the three closed hats that fit.py learned.   (modifier-venv)   python closed_fit.py <numbers.npz from: closed_two_ways.py save>"""
import sys, numpy as np, torch; torch.set_num_threads(1)
import behave as H; from engine import load; from bands import table, level, MT, FM
Z = np.load(sys.argv[1]); HATS = '../out/recipe/hats/'
for h, n in (('dp closed', 'closed_dry'), ('rusty closed', 'closed_rusty'), ('unruly closed', 'closed_unruly')):
    r = load(HATS + n + '_s0.npz'); R, L, S, near, soft = (Z[f'{h}|{k}'] for k in ('R', 'L', 'S', 'near', 'soft')); i = int(Z[h + '|i']); ok = Z[h + '|ok']; v = np.zeros((13, 13, 6)); v[np.arange(13), np.arange(13)] = 1.; H._B['closed|slope'] = S; H._B['closed|vary'] = v.reshape(13, -1); k = R.shape[2]
    def tab(y): y = np.r_[y, np.zeros(max(0, 441 + 35280 - len(y)))]; return table(y, MT) - level(y)
    dist = lambda a, b: np.abs(a - b)[ok].mean(); hit = lambda d, s, v=1.: H.hit(r, 'closed', d, s, vary=v, stretch=1.); e = {j: dist(tab(hit(L[j] - L[i], 100 + int(j))), R[j]) for j in soft}; q = lambda lo, hi: np.mean([v for j, v in e.items() if lo <= L[j] - L[i] < hi] or [np.nan])
    eq = [hit(0., 9 + s) for s in range(4)]; print(f'{h:14s} the fitter, setting    rebuilt {dist(tab(hit(0., 0, 0.)), R[i]):.1f} | equal {np.mean([dist(tab(y), R[near].mean(0)) for y in eq]):.1f} | -5..-10 {q(-10, -5):.1f}  -10..-15 {q(-15, -10):.1f}  -15..-21 {q(-21.5, -15):.1f}  all {np.mean(list(e.values())):.1f}', flush=True)
