"""When does the rattle of the wires settle? How deep the hiss pulses, the same in every take, moment by moment and layer by layer.   python settle.py   (modifier-venv, after snares.py and fits)"""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore'); from behave import *; import wires as W
def bp(x, lo, hi): F = np.fft.rfftfreq(len(x), 1 / SR); L = np.log2(np.maximum(F, 1)); return np.fft.irfft(np.fft.rfft(x) * np.clip((L - np.log2(lo)) / .08 + .5, 0, 1) * np.clip((np.log2(hi) - L) / .08 + .5, 0, 1), len(x))
u = lambda v, s: uniform_filter1d(v, int(s * SR)); C = (.03, .045, .06, .075, .09, .105, .12, .14, .16, .2, .26, .34)
print('pulse depth, the same in every take, 3-12 kHz, around ms:', *[int(c * 1e3) for c in C])
for n, lays in (('dry', '2345'), ('naked', ('3', '4', '5', '6'))):
    r = load(OUT + n + '.npz'); w = W.read(r, np.load(OUT + n + '.npy')); R = np.load(OUT + n + '_all.npz')
    for l in lays:
        Q = [R[k] for k in R.files if k.split('_')[0] == l]
        if len(Q) < 3: continue
        o = []; t = (np.arange(len(Q[0])) - LEAD) / SR
        for c in C:
            v = []
            for x in Q: y = bp(x, 3000, 12000) ** 2; q = y / (u(u(y, .022), .022) + 1e-18); s, e = LEAD + int((c - .022) * SR), LEAD + int((c + .022) * SR); h = np.hanning(e - s); v.append([2 * (q[s:e] * h * np.exp(-2j * np.pi * f * t[s:e])).sum() / (q[s:e] * h).sum() for f in w['half'] * np.array([.94, .97, 1, 1.03, 1.06])])
            o.append(np.abs(np.mean(v, 0)).max())
        print(f'  {n} layer {l} ({len(Q)} takes) ' + ' '.join(f'{q:5.2f}' for q in o) + f'   chance alone about {1.1 / np.sqrt(len(Q)) * .15:.2f}')
