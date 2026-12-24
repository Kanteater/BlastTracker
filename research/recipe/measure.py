"""How real drums change from soft to hard, and from hit to hit.   python measure.py   (bp-venv)   -> ../out/recipe/behaviour.npz
For every drum, band and moment: a straight line of level against the strength of the hit (loudness taken out), and what is left over = the drum's natural variation.
A setting = the average line of several drums, pulled towards 'no change' where the drums disagree. Never used here: the Rock kick, the 14x8 birch snare (both its kits), SM Drums and the FL kits: those are for testing."""
import os, sys, glob, re, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../drumlab'); import kicks; from bands import *; from targets import cut, OUT, K
fs = lambda n: sorted(glob.glob(f'{K}/Frankensnare/Samples/{n}/top/sn_vl*.flac'))
SETS = {'muffled kick': dict(rusty=[p for p, *_ in kicks.SETS['rusty24']()], unruly=[p for p, *_ in kicks.SETS['unruly20']()], anechoic=[p for p, *_ in kicks.SETS['anechoic_damped']()]), 'open kick': dict(rusty=[p for p, *_ in kicks.SETS['rusty24_open']()], anechoic=[p for p, *_ in kicks.SETS['anechoic']()]),
        'snare': dict(dry=glob.glob(f'{K}/DynamicPercussion/DynamicPercussionDataset/SN/SN_ON_REG/*.wav'), **{n: fs(n) for n in ('14t_basic', '13b_basic', '16_basic')}),          # snares whose crack goes away on soft hits
        'even snare': dict(s14=sorted(glob.glob(f'{K}/UnrulyDrums/Samples/s14/top/rr*/s14_center_*.flac')), **{n: fs(n) for n in ('14p_basic', '14a_basic', '22_basic', '20m_basic', '14d_basic', '12_basic', '10_basic', '20_basic')})}          # snares that mostly just get quieter
def drum(F, curved=False):
    """curved: take a bent line out before calling the rest variation, so that a drum that doesn't change evenly isn't mistaken for one that varies"""
    X = [cut(p, .8) for p in F]; T = np.array([table(x, MT) for x in X]); L = np.array([level(x) for x in X]); N = np.array([table(np.r_[np.zeros(LEAD), x[-int(.12 * SR):]], np.array([0, .12]))[:, 0] for x in X]); g = L - np.sort(L)[-3:].mean(); ok = T > N[:, :, None] + 6; S = np.full(T.shape[1:], np.nan); E = S.copy(); R = np.full(T.shape, np.nan)
    for b in range(S.shape[0]):
        for m in range(S.shape[1]):
            k = ok[:, b, m] & (g > -26)
            if k.sum() > 9 and np.ptp(g[k]) > 9: y = T[k, b, m] - L[k]; p = np.polyfit(g[k], y, 1); c = y - np.polyval(p, g[k]); R[k, b, m] = y - np.polyval(np.polyfit(g[k], y, 3), g[k]) if curved else c; S[b, m] = p[0]; E[b, m] = c.std() / (g[k].std() * np.sqrt(k.sum()))
    return S, E, R, g
if __name__ == '__main__':
    only = sys.argv[1:]; out = dict(np.load(OUT + 'behaviour.npz')) if only else {}          # python measure.py snare "even snare": learn only these again
    for name, D in SETS.items():
        if only and name not in only: continue
        A = {d: drum(F, 'snare' in name) for d, F in D.items() if F}; S = np.array([a[0] for a in A.values()]); n = np.isfinite(S).sum(0); mean = np.nanmean(np.where(n > 0, S, 0), 0); sd = np.where(n > 1, np.nanstd(np.where(n > 0, S, 0), 0, ddof=1) if len(S) > 1 else .3, .3); mean = np.where(n > 0, mean, 0); keep = mean ** 2 / (mean ** 2 + sd ** 2 / np.maximum(n, 1) + 1e-9); use = mean * keep
        for m in range(1, use.shape[1]): use[:, m] = np.where(n[:, m] == 0, use[:, m - 1], use[:, m])          # nothing to hear there on any drum: as just before
        tb = np.diff(MT)[None] * np.diff(EB)[:, None]; own = 18.9 / np.maximum(tb, 1.5) * (FM[:, None] > 700); V = []          # own: noise wobbles by itself; fresh noise brings that along anyway
        for a in A.values(): r = a[2]; r = r[np.isfinite(r).mean((1, 2)) > .5]; v = np.nanvar(r, 0); V.append(np.where(np.isfinite(r), r, 0) * np.sqrt(np.clip(1 - own / np.maximum(np.nan_to_num(v), 1e-9), 0, 1)) / np.sqrt(len(r) * len(A)))
        V = np.concatenate(V).reshape(-1, use.size); u, s, w = np.linalg.svd(V, full_matrices=False); out[name + '|slope'] = use; out[name + '|vary'] = (s[:, None] * w)[:8]; out[name + '|each'] = S
        print(f'\n{name}: ' + ', '.join(f'{d} ({len(a[3])} hits, {np.ptp(a[3]):.0f} dB)' for d, a in A.items()) + '\n  extra dB per 10 dB softer; the setting (each drum)     variation, dB'); sdv = np.sqrt((V ** 2).sum(0)).reshape(use.shape)
        for b in range(len(FM)): print(f'  {EB[b]:5.0f}-{EB[b + 1]:<5.0f} ' + '  '.join(f'{-10 * use[b, m]:5.1f} ({"/".join("." if np.isnan(q) else f"{-10 * q:.0f}" for q in S[:, b, m])})'.ljust(22 if len(S) < 4 else 26) for m in range(use.shape[1])) + ' | ' + ' '.join(f'{q:3.1f}' for q in sdv[b]))
    np.savez(OUT + 'behaviour.npz', **out)
