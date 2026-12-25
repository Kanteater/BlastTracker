"""How real hi-hats change from soft to hard, from closed to open and from hit to hit, and how tonal they are, against the hiss of snare wires.
python hats_measure.py [names, such as "dp closed,rusty open"]   (bp-venv)   -> prints, and $TMPDIR/tomshats/hats_*.npz
Strength = loudness of the first 80 ms, as in measure.py; on hats that is mostly the stick and the first swish. Extra dB = after loudness is taken out."""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMBA_NUM_THREADS')})          # one core each, whatever the shell says; before numpy
import sys, warnings, numpy as np; warnings.filterwarnings('ignore')
from toms_sets import *; from bands import *; from toms_measure import line, floor
from scipy.fft import next_fast_len
from scipy.ndimage import uniform_filter1d
HT = np.r_[MT, .6, 1., 1.6, 2.5, 4.]; SEC = 4.2; BIG = ((200, 700), (700, 1700), (1700, 4500), (4500, 8000), (8000, 16000))
SN = {'wires (dp snare)': [(p, 4, i) for i, p in enumerate(sorted(glob.glob(f'{K}/DynamicPercussion/DynamicPercussionDataset/SN/SN_ON_REG/*_f.wav')))]}          # the hiss the engine knows
def bp(x, lo, hi):
    n = next_fast_len(len(x)); F = np.fft.rfftfreq(n, 1 / SR); l = np.log2(np.maximum(F, 1)); return np.fft.irfft(np.fft.rfft(x, n) * np.clip((l - np.log2(lo)) / .1 + .5, 0, 1) * np.clip((np.log2(hi) - l) / .1 + .5, 0, 1), n)[:len(x)]
def fine(x, a, b, lo, hi):
    """the fine lines of a spectrum: dB around its own smooth course. Hiss gives chance lines, new on every hit; ringing notes stay where they are"""
    i, j = LEAD + int(a * SR), LEAD + int(b * SR); N = next_fast_len(j - i); P = np.abs(np.fft.rfft(x[i:j] * np.hanning(j - i), N)) ** 2 + 1e-20; F = np.arange(len(P)) * SR / N; w = max(9, int(150 / F[1])) | 1; sm = np.maximum(uniform_filter1d(P, w, mode='constant'), 1e-20); k = (F > lo) & (F < hi); q = P[k] / sm[k]; return 10 * np.log10(q + 1e-4), 10 * np.log10(np.exp(np.log(q + 1e-9).mean()) / q.mean()) + 2.51          # second: 0 = plain hiss, the further below the more tonal
def tonal(X, a, b):
    """per big band: how much more lines than hiss, and how alike the lines of equal hits are"""
    o = []
    for lo, hi in BIG: Q = [fine(x, a, b, lo, hi) for x in X]; W = np.array([q[0] for q in Q]); C = np.corrcoef(W) if len(W) > 1 else np.eye(1); o.append((np.mean([q[1] for q in Q]), C[np.triu_indices(len(W), 1)].mean() if len(W) > 1 else np.nan))
    return o
def study(n, H):
    C = [cut(p, SEC) for p, *_ in H]; C, H = zip(*[(c, h) for c, h in zip(C, H) if np.abs(c[0]).max() > 1e-4]); X = [c[0] for c in C]; E = np.array([min(c[1], SEC) for c in C]); lay = np.array([h[1] for h in H]); L = np.array([level(x) for x in X]); nat = n.split()[0] != 'naked'; g = L - np.sort(L)[-3:].mean() if nat else (lay - lay.max()) * 8.
    lt = HT[HT <= E.min() - .02]; T = np.array([table(x, lt) for x in X]); q = np.argsort(L)[:4]; fl = np.broadcast_to(floor([X[i] for i in q], [E[i] for i in q])[None, :, None] if nat else np.array([floor([x], [e]) for x, e in zip(X, E)])[:, :, None], T.shape); Y = np.where(T > fl + 6, T - L[:, None, None], np.nan); S = np.full(T.shape[1:], np.nan); er = S.copy()
    for b in range(S.shape[0]):
        for m in range(S.shape[1]): S[b, m], er[b, m], _ = line(g, Y[:, b, m])
    dec = np.full((len(X), len(BIG), 3), np.nan); t20 = np.full((len(X), len(BIG)), np.nan); rough = np.full(len(X), np.nan)
    for i, x in enumerate(X):
        for j, (lo, hi) in enumerate(BIG):
            y = bp(x, lo, hi) ** 2; nf = 10 * np.log10(y[LEAD + int(E[i] * .85 * SR):LEAD + int(E[i] * .95 * SR)].mean() + 1e-14); e = 10 * np.log10(uniform_filter1d(y, 441, mode='constant')[::44] + 1e-14); t = (np.arange(len(e)) * 44 - LEAD) / SR
            for k, (a, b) in enumerate(((.01, .06), (.06, .3), (.3, 2.))):
                z = (t > a) & (t < min(b, E[i] * .8)); low = np.flatnonzero(z & (e < nf + 8)); z &= t < (t[low[0]] if len(low) else 9)
                if z.sum() > 25: dec[i, j, k] = -np.polyfit(t[z], e[z], 1)[0]
            p = e[t < .02].max(); z = np.flatnonzero((t > .005) & (e < p - 20)); t20[i, j] = t[z[0]] if len(z) and p - 20 > nf + 3 else np.nan
    hd = g > -6; a, b = (.03, .13) if E.min() < 2.2 else (.1, .4); best = max(set(lay[hd]), key=lambda l: (lay == l).sum() + .01 * l); same = [x for x, l in zip(X, lay) if l == best][:8]; low_ = [x for x, l in zip(X, lay) if l == (sorted(set(lay))[len(set(lay)) // 3])][:8]
    o = dict(g=g, L=L, lay=lay, T=T, Y=Y, S=S, er=er, lt=lt, fl=fl, dec=dec, t20=t20, ton=np.array(tonal(same, .03, .13)), tonsoft=np.array(tonal(low_, .03, .13)), tonlong=np.array(tonal(same, a, b)))
    print(f'\n=== {n}: {len(X)} hits, {len(set(lay))} layers, {np.ptp(g):.0f} dB' + ('' if nat else ' (guessed)')); print('  extra dB per 10 dB SOFTER, by moment'.ljust(18) + ' '.join(f'{int(a * 1e3)}-{int(b * 1e3)}'.rjust(9) for a, b in zip(lt[:-1], lt[1:])))
    for b in range(4, len(FM)): print(f'   {EB[b]:5.0f}-{EB[b + 1]:<5.0f}'.ljust(38) + ' '.join('        .' if np.isnan(v) else f'{-10 * v:5.1f}±{10 * q:<3.1f}' for v, q in zip(S[b], er[b])) + '  | hard, dB under loudness ' + ' '.join('  .' if np.isnan(v) else f'{v:3.0f}' for v in np.nanmean(Y[hd, b], 0)))
    return o
if __name__ == '__main__':
    D = {**HATS, **SN}; only = sys.argv[1].split(',') if len(sys.argv) > 1 else list(D); A = {}
    for n in only:
        H = [h for h in D[n] if n[:2] != 'sm' or n == 'sm open' or h[1] % 3 == 0 and h[2] < 5]          # SM Drums has far more layers than needed: every third, four takes
        if sum(np.abs(sf.read(h[0])[0]).max() > 1e-4 for h in H) < 6: print(f'\n=== {n}: silent or too few files, skipped'); continue
        for k, v in study(n, H).items(): A[n + '|' + k] = v
        np.savez(TMP + '/hats_' + only[0].replace(' ', '') + '.npz', **A); sys.stdout.flush()
