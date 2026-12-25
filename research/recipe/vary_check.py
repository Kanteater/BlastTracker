"""How far do equally hard hits differ, real drum against recipe?   python vary_check.py <dry|snsm|snare|naked|unruly|rusty>   (modifier-venv)
Spread in dB: the main note, single overtones, the crack, the wires early and late, and how fast they fade (10 dB/s)"""
import sys, numpy as np, warnings, time; warnings.filterwarnings('ignore'); from behave import *; import wires as W
def bp(x, lo, hi): F = np.fft.rfftfreq(len(x), 1 / SR); L = np.log2(np.maximum(F, 1)); return np.fft.irfft(np.fft.rfft(x) * np.clip((L - np.log2(lo)) / .1 + .5, 0, 1) * np.clip((np.log2(hi) - L) / .1 + .5, 0, 1), len(x))
P = lambda x, a, b: 10 * np.log10((x[LEAD + int(a * SR):LEAD + int(b * SR)] ** 2).mean() + 1e-14)
def feats(x, f0, ov):
    lv = level(x); X = np.abs(np.fft.rfft(x[LEAD + 220:LEAD + 220 + 4410] * np.hanning(4410), 1 << 16)); F = np.arange(len(X)) * SR / (1 << 16); pk = lambda f: 20 * np.log10(X[(F > f * .96) & (F < f * 1.04)].max() + 1e-9); w = bp(x, 2500, 12000)
    e = 10 * np.log10(uniform_filter1d(w ** 2, 441) + 1e-14); i = np.arange(LEAD + int(.05 * SR), LEAD + int(.16 * SR), 44); return [pk(f0) - lv, *[pk(f) - lv for f in ov], P(bp(x, 1000, 3000), 0, .009) - lv, P(w, 0, .009) - lv, P(w, .015, .05) - lv, P(w, .06, .15) - lv, -np.polyfit(i / SR, e[i], 1)[0] / 10]
n = sys.argv[1]; lay = {'dry': '4', 'snsm': '28', 'snare': '7', 'naked': '4', 'unruly': '4', 'rusty': '8'}[n]; R = np.load(OUT + n + '_all.npz'); X = [R[k] for k in R.files if k.split('_')[0] == lay]; r = load(OUT + n + '.npz'); x0 = np.load(OUT + n + '.npy'); w = W.read(r, x0); f = np.exp(num(r['lf'])); a = np.hypot(*num(r['c']).T) * reach(f, math.exp(float(r['ltau']))) / np.sqrt(np.exp(num(r['ld']))); ov = []
for k in np.argsort(-a):
    if w['f0'] * 1.3 < f[k] < 1500 and all(abs(np.log2(f[k] / o)) > .15 for o in ov) and len(ov) < 4: ov.append(f[k])
names = ['main', *[f'{o:.0f}Hz' for o in ov], 'crack mid', 'crack hi', 'wires', 'w tail', 'fade/10']; sd = lambda Q: np.array([feats(q, w['f0'], ov) for q in Q]).std(0, ddof=1); out = [f"{n}: wires start {1e3 * w['on']:.1f} ms, note {w['f0']:.0f}, rattle {w['half']:.0f} Hz depth {w['depth']:.2f}", '  spread between equal hits, dB  ' + ' '.join(f'{q:>9s}' for q in names), f'  real ({len(X)} takes)'.ljust(33) + ' '.join(f'{v:9.1f}' for v in sd(X))]
for lab, kw in (('hiss only', dict(kind=None, vary=0.)), ('lively', dict(kind='snare', w=w)), ('even', dict(kind='even snare', w=w))):
    out.append(f'  {lab}'.ljust(33) + ' '.join(f'{v:9.1f}' for v in sd([hit(r, d=0., seed=s, stretch=1., **kw) for s in range(24)])))
t = time.time(); hit(r, 'snare', 0., 1, w=w, stretch=1.); out.append(f'  one hit takes {time.time() - t:.2f} s'); print('\n'.join(out))
