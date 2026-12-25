"""A setting for toms in the shape of measure.py's: extra dB per dB of strength by band and moment, pulled towards 'no change' where the kits disagree. And a test: which behaviour foretells a real tom's soft hits best, never having seen its kit?
python toms_settings.py   (bp-venv; toms_measure.py first)   Reads the engine's settings, changes nothing"""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMBA_NUM_THREADS')})          # one core each, whatever the shell says; before numpy
import warnings, numpy as np; warnings.filterwarnings('ignore')
from toms_summary import *
B = dict(np.load(os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/behaviour.npz')); KITS = {'dp': ['dp hi', 'dp med', 'dp lo'], 'rusty': ['rusty 14', 'rusty 15', 'rusty 18'], 'unruly': ['unruly 13', 'unruly 14', 'unruly 22']}; M6 = 6
def bent(d, k): return -(1 - np.exp(np.minimum(d, 0) / k)) / (1 - np.exp(-20 / k)) * 20 if k else d          # strength as the tone feels it: steep near the top, then it matters less and less. k: how many dB that takes. Scaled so that 20 dB under the hardest is still 20
def slopes(n, k=0):
    """as in measure.py, on the hits' strengths d under the loudest; the notes under 1.25 x the main one follow the note itself, because its pitch drop moves it from band to band"""
    g = get(n, 'g'); u = bent(g, k); Y = get(n, 'Y')[:, :, :M6]; S = np.array([[line(u, Y[:, b, m])[0] for m in range(M6)] for b in range(len(FM))]); f = get(n, 'f'); f0 = float(get(n, 'f0')); lev = get(n, 'lev'); j = int(np.argmin(abs(f - f0))); s = [line(u, lev[:, j, w])[0] for w in (0, 1, 2, 4, 5)]; low = EB[1:] <= f0 * 1.6; S[low] = np.array([0., s[0], s[1], s[2], s[3], s[4]]); return S
def merge(kits, k=0, straight=False):
    A = np.array([np.nanmean([slopes(n, k) for n in KITS[q]], 0) for q in kits]); n = np.isfinite(A).sum(0); mean = np.where(n > 0, np.nanmean(A, 0), 0); sd = np.where(n > 1, np.nanstd(A, 0, ddof=1), .3); keep = mean ** 2 / (mean ** 2 + sd ** 2 / np.maximum(n, 1) + 1e-9); use = mean * keep
    for m in range(1, M6): use[:, m] = np.where(n[:, m] == 0, use[:, m - 1], use[:, m])
    return use, A
def miss(n, tab, k=0, top=False):
    """average miss over bands and moments, dB: soft layers foretold from the hits some 4 dB under the loudest"""
    g = get(n, 'g'); lay = get(n, 'lay'); T = get(n, 'T')[:, :, :M6]; fl = np.broadcast_to(get(n, 'fl'), get(n, 'T').shape)[:, :, :M6]; L = get(n, 'L'); mg = {l: g[lay == l].mean() for l in set(lay)}; mL = {l: L[lay == l].mean() for l in set(lay)}; own = min(mg, key=lambda l: abs(mg[l] + 3)); av = lambda l: 10 * np.log10(np.mean(10 ** (T[lay == l] / 10), 0)); base = av(own); o = []
    for l in mg:
        if (mg[l] < mg[own] - 6): t = av(l); p = base + mL[l] - mL[own] + (0 if tab is None else tab * (bent(mg[l], k) - bent(mg[own], k))); ok = (t > t.max() - 55) & (t > fl[lay == l].mean(0) + 6); o.append(np.abs(p - t)[ok].mean())
    return np.mean(o) if o else np.nan
if __name__ == '__main__':
    true = ['dp', 'rusty']
    print('how quickly does the tone stop changing? miss of the left-out kit, dB, for k ='); W = [n for q in KITS for n in KITS[q]]
    KS = (0, 30, 20, 15, 12, 9, 7, 5, 3)
    for k in KS: r = {n: miss(n, merge([q for q in KITS if n not in KITS[q]], k)[0], k) for n in W}; print(f'  k {k or "straight":>8}: ' + ' '.join(f'{r[n]:4.1f}' for n in W) + f' | mean {np.mean(list(r.values())):.2f}')
    print('\nwhich behaviour foretells the soft hits (more than 6 dB softer)? miss in dB\n' + ' ' * 34 + ' '.join(n.rjust(9) for n in N))
    for lab in [None, 'muffled kick', 'open kick', 'snare', 'even snare']: v = [miss(n, None if lab is None else B[lab + '|slope']) for n in N]; print((lab or 'volume only').ljust(34) + ' '.join(f'{q:9.1f}' for q in v) + f' | dp+rusty+unruly {np.mean(v[:3] + v[3:6] + v[7:10]):.2f}')
    for k in (0, 12, 7):
        v = [miss(n, merge([q for q in KITS if n not in KITS[q]], k)[0], k) for n in N]; print(f'tom, own kit left out, k {k or "straight"}'.ljust(34) + ' '.join(f'{q:9.1f}' for q in v) + f' | dp+rusty+unruly {np.mean(v[:3] + v[3:6] + v[7:10]):.2f}')
    print('\nthe snare setting, for comparison: extra dB per 10 dB softer | muffled kick')
    for b in range(len(FM)): print(f'  {EB[b]:5.0f}-{EB[b + 1]:<5.0f} ' + ' '.join(f'{-10 * v:5.1f}' for v in B['snare|slope'][b]) + ' | ' + ' '.join(f'{-10 * v:5.1f}' for v in B['muffled kick|slope'][b]))
    for k in (0, 7):
        use, A = merge(list(KITS), k); print(f'\nTHE SETTING, k {k or "straight"}: extra dB per 10 dB softer (dp/rusty/unruly)' + (', averaged over the top 20 dB (three quarters of it in the first 10)' if k else '')); print(' ' * 14 + ' '.join(f'{int(1e3 * a)}-{int(1e3 * b)}'.ljust(20) for a, b in zip(MT[:-1], MT[1:])))
        for b in range(len(FM)): print(f'  {EB[b]:5.0f}-{EB[b + 1]:<5.0f} ' + ' '.join(f'{-10 * use[b, m]:5.1f} ({"/".join("." if np.isnan(q) else f"{-10 * q:.0f}" for q in A[:, b, m])})'.ljust(20) for m in range(M6)))
        np.savez(f'{TMP}/tom_setting_k{k}.npz', slope=use, each=A)
    print('\nspread of equal hits by band and moment, dB, hiss taken out (measure.py way): toms (mean of 6 true ones + 3 unruly) | muffled kick | snare'); V = []
    lt = MT; tb = np.diff(lt)[None] * np.diff(EB)[:, None]; own = 18.9 / np.maximum(tb, 1.5) * (FM[:, None] > 700)
    for q in KITS:
        for n in KITS[q]:
            g = get(n, 'g'); lay = get(n, 'lay'); Y = get(n, 'Y')[:, :, :M6]; R = np.full(Y.shape, np.nan)
            for b in range(len(FM)):
                for m in range(M6):
                    y = line(g, Y[:, b, m])[2]
                    for l in set(lay):
                        k = (lay == l) & np.isfinite(y)
                        if k.sum() > 2: R[k, b, m] = (y[k] - y[k].mean()) * np.sqrt(k.sum() / (k.sum() - 1))
            V.append(np.maximum(np.nanmean(R ** 2, 0) - own, 0))
    V = np.sqrt(np.nanmean(V, 0)); vs = lambda s: np.sqrt((B[s + '|vary'] ** 2).sum(0)).reshape(len(FM), -1)
    for b in range(len(FM)): print(f'  {EB[b]:5.0f}-{EB[b + 1]:<5.0f} ' + ' '.join(f'{v:4.1f}' for v in V[b]) + ' | ' + ' '.join(f'{v:4.1f}' for v in vs('muffled kick')[b]) + ' | ' + ' '.join(f'{v:4.1f}' for v in vs('snare')[b]))
    print('\ndoes the pitch follow how loud the ring is at that moment? (f/rest)^2 - 1 = c * 10^(p * level): one curve per drum over all hits and moments')
    for n in N:
        b = get(n, 'bend'); w = get(n, 'now'); g = get(n, 'g'); rest = np.nanmedian(b[g < -8, 4:]); y = (b / rest) ** 2 - 1; lev = w - np.nanmax(w); best = None
        for p in np.arange(.02, .16, .005): u = 10 ** (p * lev); k = np.isfinite(y) & (np.arange(7) > 0)[None]; c = (y[k] * u[k]).sum() / (u[k] ** 2).sum(); e = 600 * np.log2((1 + np.maximum(y[k], -.5)) / (1 + c * u[k])); r = np.sqrt(np.mean(e ** 2)); best = min(best, (r, p, c)) if best else (r, p, c)
        r, p, c = best; u = 10 ** (.04 * lev); k = np.isfinite(y) & (np.arange(7) > 0)[None]; c4 = (y[k] * u[k]).sum() / (u[k] ** 2).sum(); r4 = np.sqrt(np.mean((600 * np.log2((1 + np.maximum(y[k], -.5)) / (1 + c4 * u[k]))) ** 2)); top = [np.nanmedian(y[(g > a) & (g <= z), 1]) for a, z in ((-2.5, 1), (-13.5, -7.5))]; gd = [np.nanmedian(g[(g > a) & (g <= z)]) for a, z in ((-2.5, 1), (-13.5, -7.5))]
        print(f'  {n:10s} p {p:.3f}, c {100 * c:5.1f} % (= {600 * np.log2(1 + max(c, 0)):4.0f} cents), typical miss {r:4.0f} cents; with p .04: {r4:4.0f} | by strength alone, 30-60 ms, loudest to about -10: p {np.log10(top[0] / top[1]) / (gd[0] - gd[1]) if min(top) > 0 else np.nan:.3f}')
