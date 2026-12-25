"""One line per hat out of hats_measure.py's numbers, a setting for closed and for open hats in the shape of measure.py's, and which present behaviour foretells real hats best.
python hats_summary.py   (bp-venv; hats_measure.py first)"""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMBA_NUM_THREADS')})          # one core each, whatever the shell says; before numpy
import warnings, numpy as np; warnings.filterwarnings('ignore')
from toms_sets import *; from bands import *; from toms_measure import line
from hats_measure import BIG, HT
A = {}
for q in ('dpclosed', 'unrulytight'): A.update(dict(np.load(f'{TMP}/hats_{q}.npz')))
N = [n for n in list(HATS) + ['wires (dp snare)'] if n + '|g' in A]; get = lambda n, k: A[f'{n}|{k}']; f1 = lambda v, w=5, d=1: ('.' if not np.isfinite(v) else f'{v:.{d}f}').rjust(w); M6 = 6
B = dict(np.load(os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/behaviour.npz'))
KINDS = {'closed': {'dp': ['dp closed'], 'rusty': ['rusty tight', 'rusty closed'], 'unruly': ['unruly tight', 'unruly closed']}, 'half open': {'dp': ['dp semi'], 'rusty': ['rusty loose', 'rusty quarter', 'rusty half'], 'unruly': ['unruly loose', 'unruly quarter', 'unruly half']}, 'open': {'dp': ['dp open'], 'rusty': ['rusty open'], 'unruly': ['unruly open']}, 'pedal': {'rusty': ['rusty pedal'], 'unruly': ['unruly pedal']}}
def pool(n, lo, hi, m):
    k = (FM >= lo) & (FM < hi); T = get(n, 'T'); P = lambda Q: 10 * np.log10((10 ** (Q[:, k, m] / 10) * np.diff(EB)[k]).sum(1))
    if m >= T.shape[2]: return np.full(len(T), np.nan)
    p, f = P(T), P(get(n, 'fl')); return np.where(p > f + 6, p - get(n, 'L'), np.nan)
def merge(D, skip=None):
    A_ = np.array([np.nanmean([get(n, 'S')[:, :M6] for n in v], 0) for q, v in D.items() if q != skip]); n = np.isfinite(A_).sum(0); mean = np.where(n > 0, np.nanmean(A_, 0), 0); sd = np.where(n > 1, np.nanstd(A_, 0, ddof=1), .3); use = mean * mean ** 2 / (mean ** 2 + sd ** 2 / np.maximum(n, 1) + 1e-9)
    for m in range(1, M6): use[:, m] = np.where(n[:, m] == 0, use[:, m - 1], use[:, m])
    return use, A_
def miss(n, tab):
    g = get(n, 'g'); lay = get(n, 'lay'); T = get(n, 'T')[:, :, :M6]; fl = get(n, 'fl')[:, :, :M6]; L = get(n, 'L'); mg = {l: g[lay == l].mean() for l in set(lay)}; mL = {l: L[lay == l].mean() for l in set(lay)}; own = min(mg, key=lambda l: abs(mg[l] + 3)); av = lambda l: 10 * np.log10(np.mean(10 ** (T[lay == l] / 10), 0)); base = av(own); o = []
    for l in mg:
        if mg[l] < mg[own] - 6: t = av(l); p = base + mL[l] - mL[own] + (0 if tab is None else tab * (mg[l] - mg[own])); ok = (t > t.max() - 55) & (t > fl[lay == l].mean(0) + 6); o.append(np.abs(p - t)[ok].mean())
    return np.mean(o) if o else np.nan
def left(n, y):
    """what is left inside a layer once the trend with strength is out"""
    g = get(n, 'g'); lay = get(n, 'lay'); s = line(g, y); y = s[2] if np.isfinite(s[0]) else y; r = np.full(len(y), np.nan)
    for l in set(lay):
        k = (lay == l) & np.isfinite(y)
        if k.sum() > 2: r[k] = (y[k] - y[k].mean()) * np.sqrt(k.sum() / (k.sum() - 1))
    return r
if __name__ == '__main__':
    G = ((200, 700), (700, 1700), (1700, 4500), (4500, 8000), (8000, 16000)); print('1. extra dB per 10 dB SOFTER, 0-10 / 10-30 / 60-110 / 200-350 ms'); print(' ' * 24 + '|'.join(f'{a}-{b}'.center(24) for a, b in G))
    for n in N: print(f"{n:17s}{np.ptp(get(n, 'g')):3.0f} dB " + ' | '.join(' '.join(f1(-10 * line(get(n, 'g'), pool(n, a, b, m))[0]) for m in (0, 1, 3, 5)) for a, b in G))
    print('\n2. fade in dB/s, hard hits (within 6 dB): 10-60 / 60-300 / 300-2000 ms, by band; then time to -20 dB (ms) hard; then the same fade 60-300 ms and time to -20 dB, medium+soft (under -10)')
    for n in N: g = get(n, 'g'); d = get(n, 'dec'); t = get(n, 't20') * 1e3; h, s = g > -6, g < -10; md = lambda q, k: np.nanmedian(q[k]) if np.isfinite(q[k]).sum() > 1 else np.nan; print(f'{n:17s}' + ' | '.join('/'.join(f1(md(d[:, j, k], h), 4, 0) for k in range(3)) for j in range(5)) + ' || ' + ' '.join(f1(md(t[:, j], h), 5, 0) for j in range(5)) + ' || soft ' + ' '.join(f1(md(d[:, j, 1], s), 4, 0) for j in range(5)) + ' ; ' + ' '.join(f1(md(t[:, j], s), 5, 0) for j in range(5)))
    print('\n3. hiss or notes? by band: dB below plain hiss (0 = hiss) and how alike the lines of equal hits are (0 = new every time, 1 = the same). hard hits 30-130 ms | softer layer | hard, long look (100-400 ms where it rings)')
    for n in N: print(f'{n:17s}' + ' | '.join(' '.join(f'{a:5.1f}({b:4.2f})' for a, b in get(n, k)) for k in ('ton', 'tonsoft', 'tonlong')))
    print('\n4. equal hits, spread in dB, 0-10 / 10-30 / 60-110 / 200-350 ms; how alike bands are (next, 3+ away), early with late; spread of the fade 60-300 ms in % and whether bands share it')
    for n in N:
        R = [[left(n, pool(n, a, b, m)) for m in (0, 1, 3, 5)] for a, b in G]; Y = get(n, 'Y'); Z = np.array([left(n, Y[:, b, m]) for m in (1, 3) for b in range(5, 13)]); Z = np.where(np.isfinite(Z), Z, 0); C = np.corrcoef(Z); near = np.nanmean([C[i, i + 1] for i in range(15) if i != 7]); far = np.nanmean([C[i, j] for i in range(16) for j in range(i + 3, 16) if (i < 8) == (j < 8)]); late = np.nanmean([C[i, i + 8] for i in range(8)]); d = np.log(np.where(get(n, 'dec')[:, :, 1] > 0, get(n, 'dec')[:, :, 1], np.nan)); F = np.array([left(n, d[:, j]) for j in range(5)]); FF = np.where(np.isfinite(F), F, 0); cc = np.corrcoef(FF[1:])
        print(f'{n:17s}' + ' | '.join(' '.join(f1(np.sqrt(np.nanmean(q ** 2)), 4) for q in w) for w in R) + f' || {near:5.2f} {far:5.2f} {late:5.2f} || ' + ' '.join(f1(100 * np.sqrt(np.nanmean(q ** 2)), 4, 0) for q in F) + f' ({np.nanmean(cc[np.triu_indices(4, 1)]):.2f})')
    V = [n for n in N if not n.startswith('wires')]; print('\n5. which behaviour foretells hits more than 6 dB softer? miss, dB\n' + ' ' * 26 + ' '.join(n[:10].rjust(10) for n in V))
    for lab in [None, 'muffled kick', 'open kick', 'snare', 'even snare']: v = [miss(n, None if lab is None else B[lab + '|slope']) for n in V]; print((lab or 'volume only').ljust(26) + ' '.join(f1(q, 10) for q in v) + f' | {np.nanmean([q for q, n in zip(v, V) if n.split()[0] in NATURAL]):.2f}')
    for kind, D in KINDS.items():
        if kind != 'pedal': v = [miss(n, merge(D, next((q for q in D if n in D[q]), None))[0]) for n in V]; print(f'{kind} hat (own kit out)'.ljust(26) + ' '.join(f1(q, 10) for q in v) + f' | own kind {np.nanmean([q for q, n in zip(v, V) if any(n in w for w in D.values())]):.2f}, volume {np.nanmean([miss(n, None) for w in D.values() for n in w]):.2f}')
    for kind, D in KINDS.items():
        use, E = merge(D); print(f'\nSETTING {kind}: extra dB per 10 dB softer ({"/".join(D)})\n' + ' ' * 14 + ' '.join(f'{int(1e3 * a)}-{int(1e3 * b)}'.ljust(20) for a, b in zip(MT[:-1], MT[1:]))); np.savez(f'{TMP}/hat_setting_{kind.replace(" ", "_")}.npz', slope=use, each=E)
        for b in range(4, len(FM)): print(f'  {EB[b]:5.0f}-{EB[b + 1]:<5.0f} ' + ' '.join(f'{-10 * use[b, m]:5.1f} ({"/".join("." if np.isnan(q) else f"{-10 * q:.0f}" for q in E[:, b, m])})'.ljust(20) for m in range(M6)))
