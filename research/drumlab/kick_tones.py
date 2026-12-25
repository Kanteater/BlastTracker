"""Ringing tones and pitch bend per hit, using each recording's shared pitches. Adds 'fit' to ../out/kicks/*.pkl"""
import sys, os, pickle, subprocess, warnings; import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); warnings.filterwarnings('ignore'); import core, kicks
USE = dict(anechoic=5, anechoic_damped=4, rusty24=5, unruly20=5, unruly20_out=5, naked=4, naked_sub=4, sm=4)       # tones kept (from kicks.py's list)
def run(n):
    H, T = pickle.load(open(f'{kicks.OUT}/{n}.pkl', 'rb')); f = np.array([q[0] for q in T[USE[n]]]); d = np.array([q[1] for q in T[USE[n]]])
    if len(H) > 100: H = [h for h in H if h['layer'] % 4 in (0, 1)]
    for h in H: h['fit'] = core.fit_hit(h['slow'], f, h['noise_rms'], d0=d) if len(h['slow']) > 200 else None
    pickle.dump((H, f, d), open(f'{kicks.OUT}/{n}_tones.pkl', 'wb')); o = [f'\n== {n}: tones ' + ' '.join(f'{a:.1f}/{b:.0f}' for a, b in zip(f, d))]
    LL = sorted({h['layer'] for h in H}); LL = LL if len(LL) <= 8 else LL[::len(LL) // 7]
    for l in LL:
        G = [h['fit'] for h in H if h['layer'] == l and h['fit']]; a = len([h for h in H if h['layer'] == l])
        if not G: o.append(f'   {l:3d} can\'t tell'); continue
        b = np.array([g['bend'] for g in G]); br = np.array([g['bend_raw'] for g in G]); sh = np.mean([g['share'] for g in G], 0); fa = np.nanmedian([g['fade'] for g in G], 0)
        o.append(f"   {l:3d} left out {np.median([g['err0'] for g in G]):.3f}->{np.median([g['err'] for g in G]):.3f} bend {np.nanmedian(b) if np.isfinite(b).any() else np.nan:5.0f} (sure {np.isfinite(b).sum()}/{a}; raw {np.median(br):.0f}±{br.std():.0f}, tau {np.median([g['tau'] for g in G]) * 1e3:.0f}ms) share {np.round(sh, 2)} fade {np.round(fa)}")
    return '\n'.join(o)
if len(sys.argv) > 1: print(run(sys.argv[1]))
else:
    for p in [subprocess.Popen([sys.executable, __file__, n], stdout=subprocess.PIPE, text=True) for n in USE]: print(p.communicate()[0], end='')
