"""Do the wires pulse in time with the drum? Depth, pitch and moment of the pulse in the highs of real snares.   python rattle.py   (bp-venv, after snares.py)"""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore'); from bands import *; OUT = '../out/recipe/'
from scipy.ndimage import uniform_filter1d as uf
def bp(x, lo, hi): F = np.fft.rfftfreq(len(x), 1 / SR); L = np.log2(np.maximum(F, 1)); return np.fft.irfft(np.fft.rfft(x) * np.clip((L - np.log2(lo)) / .1 + .5, 0, 1) * np.clip((np.log2(hi) - L) / .1 + .5, 0, 1), len(x))
a, b = LEAD + int(.015 * SR), LEAD + int(.115 * SR); N = 1 << 16; F = np.arange(N // 2 + 1) * SR / N; w = np.hanning(b - a)
def look(X, lo, hi):
    """how the loudness of the highs wobbles: spectrum of their power, flattened, averaged over takes; and how spiky they are (plain hiss = 3)"""
    P = []; Kq = []
    for x in X: y = bp(x, lo, hi); e = uf(y ** 2, int(.012 * SR)); z = y / np.sqrt(e + 1e-16); q = (z ** 2)[a:b]; P.append(np.abs(np.fft.rfft((q - q.mean()) * w, N)) ** 2 / (w ** 2).sum() / q.mean() ** 2); Kq.append(np.mean(z[a:b] ** 4) / np.mean(z[a:b] ** 2) ** 2)
    return np.mean(P, 0), np.mean(Kq)
rng = np.random.default_rng(1); H = [rng.standard_normal(len(np.load(OUT + 'dry.npy'))) for _ in range(40)]
a, b = LEAD + int(.015 * SR), LEAD + int(.115 * SR); w = np.hanning(b - a); t = (np.arange(a, b) - LEAD) / SR
def depth(x, f):
    y = bp(x, 3000, 12000); e = uf(uf(y ** 2, int(.03 * SR)), int(.03 * SR)); q = (y ** 2 / (e + 1e-16))[a:b]; q = q / (q * w).sum() * w.sum(); return 2 * ((q - 1) * w * np.exp(-2j * np.pi * f * t)).sum() / w.sum()
def note(x, lo=130, hi=230): X = np.abs(np.fft.rfft(x[LEAD + 441:LEAD + 8820] * np.hanning(8379), 1 << 17)); F = np.arange(len(X)) * SR / (1 << 17); k = (F > lo) & (F < hi); return F[k][np.argmax(X[k])]
hz = np.arange(60, 130, 2.); hiss = np.mean([[abs(depth(h, f)) for f in hz[::4]] for h in H]); print(f'plain hiss reads as depth {hiss:.2f}')
for n, L in (('dry', '5432'), ('naked', '54321'), ('snsm', ('34', '28', '18', '8')), ('snare', '9753')):
    R = np.load(OUT + n + '_all.npz')
    for l in L:
        X = [R[k] for k in R.files if k.split('_')[0] == l]; f0 = np.median([note(x) for x in X]); D = np.array([[depth(x, f) for f in hz] for x in X]); M = np.sqrt(np.maximum((np.abs(D) ** 2).mean(0) - hiss ** 2 * 4 / np.pi, 0)); j = np.argmax(M); z = D[:, j]; print(f'{n:6s} {l:>2s} note {f0:.0f} Hz, half {f0 / 2:.0f}: deepest at {hz[j]:.0f} Hz, depth {M[j]:.2f}, takes ' + ' '.join(f'{abs(v):.1f}' for v in z) + f' | same moment in every take: {abs((z / abs(z)).mean()):.2f} (chance {1 / np.sqrt(len(z)) * .89:.2f})')
