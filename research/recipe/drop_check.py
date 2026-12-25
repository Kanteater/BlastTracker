"""How fast does the pitch drop shrink on softer hits?  python drop_check.py   (bp-venv, reads the recordings only)
stretch = (pitch / rest)^2 - 1 = c * 10^(p * dB). p by the strength of the hit, one line per moment, and by how loud the note rings at that moment. The engine uses one p for every drum: .04"""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')})
import glob, numpy as np
from toms_sets import *; from toms_measure import ring, vl
from scipy.signal import fftconvolve
KICKS = {**{f'echo-free {os.path.basename(d)}': dp('BD/' + os.path.basename(d)) for d in sorted(glob.glob(f'{K}/DynamicPercussion/DynamicPercussionDataset/BD/*')) if os.path.isdir(d)},
         'rusty muffled': vl('BigRustyDrums/Samples/kick_24/kick/kick/k_vl*.flac'), 'rusty open': vl('BigRustyDrums/Samples/kick_24_nodamp/kick/kick/*vl*.flac')}
if not any(k.startswith('echo') for k in KICKS): KICKS['echo-free'] = dp('BD')
WIN = ((.03, .05), (.05, .07), (.07, .1), (.1, .14), (.14, .2), (.2, .3), (.3, .42))
def study(n, H):
    X = [cut(p, 1.2)[0] for p, *_ in H]; L = np.array([level(x) for x in X]); g = L - np.sort(L)[-3:].mean(); N = 1 << 17; loud = [x for x, q in zip(X, g) if q > -14]
    P = np.mean([np.abs(np.fft.rfft(x[LEAD + int(.25 * SR):LEAD + int(1. * SR)] * np.hanning(int(1. * SR) - int(.25 * SR)), N)) ** 2 for x in loud], 0); F = np.arange(len(P)) * SR / N; k = (F > 25) & (F < 90); f0 = F[k][np.argmax(P[k])]
    h = np.hanning(1 << 10); s = lambda a: fftconvolve(a, h, 'same'); R = np.full((len(X), len(WIN)), np.nan); E = R.copy()
    for i, x in enumerate(X):
        z = ring(x, 1.12 * f0, .3 * f0); p = np.abs(z) ** 2; v = np.gradient(np.unwrap(np.angle(z))) * SR / 2 / np.pi; f = s(v * p) / (s(p) + 1e-30)
        for j, (a, b) in enumerate(WIN): q = slice(LEAD + int(a * SR), LEAD + int(b * SR)); R[i, j] = (f[q] * p[q]).sum() / p[q].sum(); E[i, j] = 10 * np.log10(p[q].mean())
    soft = np.argsort(g)[:max(4, len(g) // 5)]; rest = np.median(R[soft, -2:]); S = (R / rest) ** 2 - 1; print(f'\n{n}: {len(X)} hits over {np.ptp(g):.0f} dB, rest {rest:.1f} Hz')
    print('  ms after the hit     ' + ' '.join(f'{int(a * 1e3)}-{int(b * 1e3)}'.rjust(8) for a, b in WIN))
    for lab, a, b in (('loudest', -2.5, 9), ('-3..-8', -8, -3), ('-8..-14', -14, -8), ('-14..-22', -22, -14), ('softer', -60, -22)):
        q = (g > a) & (g <= b)
        if q.sum() > 1: print(f'  cents, {lab:9s} x{q.sum():<3d} ' + ' '.join(f'{v:8.0f}' for v in 600 * np.log2(1 + np.median(S[q], 0))))
    from scipy.optimize import least_squares
    ps = []; G = 0.; miss = {}          # fitted on the stretch itself, so that hits with hardly any drop count too
    for j in range(len(WIN)):
        y = S[:, j]; top = np.median(y[g > -4]); ps.append(least_squares(lambda q: q[0] * 10 ** (q[1] * g) - y, [top, .05], loss='soft_l1', f_scale=.03, x_scale=[.1, .01]).x[1] if top > .05 else np.nan)
    print('  p by strength        ' + ' '.join(f'{v:8.3f}' for v in ps)); J = [j for j in range(len(WIN)) if np.median(S[g > -4, j]) > .05]
    for p in (.03, .04, .05, .06, .076, .1): miss[p] = np.sqrt(np.mean([np.median((600 * np.log2(np.maximum(1 + S[:, j], .5)) - 600 * np.log2(1 + (w := 10 ** (p * g)) * (S[:, j] @ w) / (w @ w))) ** 2) for j in J]))
    print('  typical miss, cents: ' + ', '.join(f'p {p}: {v:.0f}' for p, v in miss.items()))
if __name__ == '__main__':
    for n, H in KICKS.items():
        if H: study(n, H)
        else: print(n, 'nothing found')
