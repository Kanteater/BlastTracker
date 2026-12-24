"""Is the ring of a recipe really a ring, or made of hiss? How alike equally hard hits are, band by band, real drum against recipe, and how much of the recipe is noise.
python alike.py <recipe> <drum> <layer>, such as: dry dry 4   (modifier-venv)   Hiss where the real takes are alike sounds like gravel, worst in fast beats"""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore'); from behave import *; import wires as W
E = [130, 200, 300, 420, 600, 850, 1200, 1700, 2400, 3400]
def bp(x, lo, hi): F = np.fft.rfftfreq(len(x), 1 / SR); L = np.log2(np.maximum(F, 1)); return np.fft.irfft(np.fft.rfft(x) * np.clip((L - np.log2(lo)) / .08 + .5, 0, 1) * np.clip((np.log2(hi) - L) / .08 + .5, 0, 1), len(x))
a, b = LEAD + int(.012 * SR), LEAD + int(.15 * SR)
def alike(Q, lo, hi):
    """how alike the waves of equal hits are in a band (0-1), after sliding each pair up to half a period"""
    Y = [bp(q, lo, hi)[a - 200:b + 200] for q in Q]; o = []; m = min(180, int(SR / lo / 2))
    for i in range(len(Y)):
        for j in range(i): u = Y[i][200:-200]; o.append(max((u * Y[j][200 + s:len(Y[j]) - 200 + s]).sum() / np.sqrt((u ** 2).sum() * (Y[j][200 + s:len(Y[j]) - 200 + s] ** 2).sum()) for s in range(-m, m + 1, 3)))
    return np.mean(o)
rec, n, lay = sys.argv[1:4]
r = load(OUT + rec + '.npz'); w = W.read(r, np.load(OUT + n + '.npy')); R = np.load(OUT + n + '_all.npz'); X = [R[k] for k in R.files if k.split('_')[0] == lay][:5]; Z = list(zip(E, E[1:]))
P = [hit(r, 'snare', 0., s, stretch=1., w=w, parts=True, choke=0.) for s in range(5)]; H = [p + q for p, q in P]
if rec == n: print(f'{n}, 12-150 ms, by band'.ljust(34) + ' '.join(f'{lo:>4d}-{hi:<4d}' for lo, hi in Z) + '\n  real takes alike'.ljust(35) + ' '.join(f'{alike(X, l, h):9.2f}' for l, h in Z))
print(f'  {rec}: hits alike'.ljust(34) + ' '.join(f'{alike(H, l, h):9.2f}' for l, h in Z) + f'\n  {rec}: hiss share'.ljust(35) + ' '.join(f'{min(1.5, np.mean([(bp(q, l, h)[a:b] ** 2).sum() / (bp(p + q, l, h)[a:b] ** 2).sum() for p, q in P])):9.2f}' for l, h in Z))
