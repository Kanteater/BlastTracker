"""How do real snares grow near their loudest? dB per dB of loudness for the crack, the wires after it and the ring-out.   python loud_growth.py <drum,drum,...> <file for the numbers.npz>, such as: dry,snare,snsm x.npz   (bp-venv; also knows every snare in measure.py)"""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore'); from measure import *; import soundfile as sf
def bp(x, lo, hi): F = np.fft.rfftfreq(len(x), 1 / SR); L = np.log2(np.maximum(F, 1)); return np.fft.irfft(np.fft.rfft(x) * np.clip((L - np.log2(lo)) / .08 + .5, 0, 1) * np.clip((np.log2(hi) - L) / .08 + .5, 0, 1), len(x))
Z = ((230, 850), (850, 1700), (1700, 4000), (4000, 14000)); M = ((-.001, .008), (.016, .035), (.035, .08), (.08, .16), (.16, .3), (.3, .45)); D = {**SETS['snare'], **SETS['even snare']}; which = sys.argv[1].split(','); out = {}
for n in which:
    if n in D: X = [cut(p, .6) for p in D[n]]
    else: R = np.load(OUT + n + '_all.npz'); X = [R[k][:LEAD + int(.6 * SR)] for k in R.files]
    if len(X) < 8: continue
    T = np.array([[[10 * np.log10((y[LEAD + int(a * SR):LEAD + int(b * SR)] ** 2).mean() + 1e-14) for a, b in M] for y in [bp(x, *z) for z in Z]] for x in X]); fl = np.array([[10 * np.log10((bp(x, *z)[-int(.04 * SR):] ** 2).mean() + 1e-14) for z in Z] for x in X]); L = np.array([level(x) for x in X]); g = L - np.sort(L)[-3:].mean(); o = np.full((2,) + T.shape[1:], np.nan)
    for i in range(len(Z)):
        for j in range(len(M)):
            ok = (T[:, i, j] > fl[:, i] + 5) | (j < 3)
            for h, k in enumerate((ok & (g > -20) & (g < -5), ok & (g > -7.5))):
                if k.sum() > 4 and np.ptp(g[k]) > 3.5: o[h, i, j] = np.polyfit(g[k], T[k, i, j], 1)[0]
    out[n] = o; print(f'{n:10s} {len(X):3d} hits, {(g > -7.5).sum():2d} loud | ' + ' || '.join(' '.join(f'{v:4.1f}' for v in o[1, i]) for i in range(1, 4)) + '   softer: ' + ' '.join(f'{v:4.1f}' for v in o[0, 2:].mean(0)))
np.savez(f"{sys.argv[2]}", **out)
