"""Do the overtones go away on soft hits as much as on the real drum? The four loudest, against the heard loudness of the whole hit.
python ringing.py <recipe> <drum> <own hit> <behaviour> <choke,choke,...>, such as: snare snare 7_1 snare 0,1.2   (modifier-venv)"""
import sys, os, numpy as np, warnings; warnings.filterwarnings('ignore'); from behave import *; import wires as W
from scipy.signal import lfilter, resample_poly
def kweight(x):
    y = resample_poly(x, 160, 147); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y)
    y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y); return np.sqrt((y[:int(.4 * 48000)] ** 2).mean())
F = np.arange((1 << 14) + 1) * SR / (1 << 15); WIN = ((.008, .038), (.07, .15), (.13, .25)); rec, n, own, kind = sys.argv[1:5]
def spec(x, a, b, N=1 << 15): i, j = LEAD + int(a * SR), LEAD + int(b * SR); h = np.hanning(j - i); return np.abs(np.fft.rfft(x[i:j] * h, N)) ** 2 / (h ** 2).sum()
R = np.load(OUT + n + '_all.npz'); x0 = np.load(OUT + n + '.npy'); r = load(OUT + rec + '.npz'); w = W.read(r, x0); lev = {}
for k in R.files: lev.setdefault(int(k.split('_')[0]), []).append(k)
own_l = int(own.split('_')[0]); gl = {l: np.mean([level(R[k]) for k in K]) for l, K in lev.items()}; lay = [l for l in sorted(gl) if gl[l] - gl[own_l] > -24]; lay = lay[::max(1, len(lay) // 6)]
S = np.mean([10 * np.log10(spec(R[k], .012, .15) + 1e-15) for k in lev[own_l]], 0); q = w['f0']; pk = [i for i in range(3, len(F) - 3) if q * 1.25 < F[i] < 1400 and S[i] == S[max(0, i - int(.06 * F[i] / F[1])):i + int(.06 * F[i] / F[1]) + 1].max()]; pk = sorted(sorted(pk, key=lambda i: -S[i])[:4])
def bal(Q):
    o = []
    for x in Q: L = 20 * np.log10(kweight(x[LEAD:LEAD + int(.4 * SR)])); P = [spec(x, a, b) for a, b in WIN]; o.append([[10 * np.log10(p[(F > F[i] * .955) & (F < F[i] * 1.045)].max() + 1e-15) - L for p in P] for i in pk])
    return np.mean(o, 0)
D = [gl[l] - gl[own_l] for l in lay]; real = np.array([bal([R[k] for k in lev[l]]) for l in lay]); tot = lambda A: 10 * np.log10((10 ** (A / 10)).sum(1)); ref = real[[abs(d) < 5 for d in D]].mean(0); big = int(np.argmax(ref[:, 1])); print(f'{rec} ({kind}): overtones {[int(F[i]) for i in pk]} Hz against the heard loudness, summed (the loudest, {int(F[pk[big]])} Hz, in brackets); strengths {[round(d) for d in D]}; early / 70-150 / 130-250 ms')
show = lambda A: ' | '.join(' '.join(f'{v:4.0f}({u:3.0f})' for v, u in zip(tot(A)[:, j], A[:, big, j])) for j in range(3)); print('  real       ', show(real)); soft = np.array(D) < -5
for c in [float(v) for v in sys.argv[5].split(',')]: M = np.array([bal([hit(r, kind, d, 10 * i + s, stretch=1., w=w, choke=c) for s in range(6)]) for i, d in enumerate(D)]); E = tot(M) - tot(real); print(f'  choke {c:3.1f}   ', show(M), '| too loud by, soft hits: ' + ' '.join(f'{v:4.1f}' for v in E[soft].mean(0)) + ', the rest: ' + ' '.join(f'{v:4.1f}' for v in E[~soft].mean(0)))
