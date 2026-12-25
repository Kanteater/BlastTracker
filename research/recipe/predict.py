"""Does a recipe learned from one hit foretell the same drum's soft and hard hits?   python predict.py <dry|snsm|snare|naked>   (modifier-venv)
Average miss over bands and moments, against the recording only turned up or down"""
import sys, os, numpy as np, warnings; warnings.filterwarnings('ignore'); from behave import *; import wires as W; from bands import table, MT, EB, FM
n = sys.argv[1]; R = np.load(OUT + n + '_all.npz'); r = load(OUT + n + '.npz'); x0 = np.load(OUT + n + '.npy'); w = W.read(r, x0); own = {'dry': '4_1', 'snsm': '28_1', 'snare': '7_1', 'naked': '4_1', 'unruly': '4_1', 'rusty': '8_2'}[n]; k0 = 10 ** ((level(x0) - level(R[own])) / 20); L = {}
for k in R.files: L.setdefault(int(k.split('_')[0]), []).append(R[k] * k0)
o = []; tabs = lambda Q: 10 * np.log10(np.mean([10 ** (table(q, MT) / 10) for q in Q], 0)); base = tabs([x0]); lay = [l for l in sorted(L)]; lay = lay[::max(1, len(lay) // 8)] if len(lay) > 9 else lay
print(n, 'average miss, dB, per strength (all hits of a layer together)'); D = [np.mean([level(q) for q in L[l]]) - level(x0) for l in lay]; print('  dB from own hit'.ljust(26) + ' '.join(f'{d:5.0f}' for d in D) + '   soft half / rest')
real = [tabs(L[l]) for l in lay]; ok = [t > t.max() - 55 for t in real]
for lab, f in (('volume only', None), ('lively', dict(kind='snare', w=w)), ('even', dict(kind='even snare', w=w))):
    m = []
    for d, t, q in zip(D, real, ok):
        if f is None: p = base + d
        else: H = [hit(r, d=d, seed=s, stretch=1., vary=0., **f) for s in range(6)]; p = tabs(H) + d - (np.mean([level(h) for h in H]) - level(x0))
        m.append(np.abs(p - t)[q].mean())
    m = np.array(m); s = np.array(D) < -7; print('  ' + lab.ljust(24) + ' '.join(f'{v:5.1f}' for v in m) + f'   {m[s].mean() if s.any() else np.nan:.1f} / {m[~s].mean():.1f}')
