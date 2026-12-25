"""One line per tom out of toms_measure.py's numbers: tone against strength, main note, overtones, fades, pitch drop, and how equal hits differ.   python toms_summary.py   (bp-venv)"""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMBA_NUM_THREADS')})          # one core each, whatever the shell says; before numpy
import sys, warnings, numpy as np; warnings.filterwarnings('ignore')
from toms_sets import *; from bands import *; from toms_measure import line, WIN
A = {}
for q in ('dphi', 'naked1'): A.update(dict(np.load(f'{TMP}/toms_{q}.npz')))
N = [n for n in TOMS if n + '|g' in A]; get = lambda n, k: A[f'{n}|{k}']; f1 = lambda v, w=6, d=1: ('.' if not np.isfinite(v) else f'{v:.{d}f}').rjust(w)
def use(n): g = get(n, 'g'); return g > -40
def slope(n, y): g = get(n, 'g'); k = use(n); s = line(g[k], y[k]); return -10 * s[0]
def pool(n, lo, hi, m):
    """level of a group of bands in one moment, against loudness"""
    k = (FM >= lo) & (FM < hi); T = get(n, 'T')[:, k, m]; fl = get(n, 'fl'); fl = np.broadcast_to(fl, get(n, 'T').shape)[:, k, m]; P = 10 * np.log10((10 ** (T / 10) * np.diff(EB)[k]).sum(1)); Q = 10 * np.log10((10 ** (fl / 10) * np.diff(EB)[k]).sum(1)); return np.where(P > Q + 6, P - get(n, 'L'), np.nan)
if __name__ == '__main__':
    G = (('body<300', 30, 300), ('300-700', 300, 700), ('.7-1.7k', 700, 1700), ('1.7-4.5k', 1700, 4500), ('4.5-16k', 4500, 16000))
    print('0. is it a straight line? extra dB per 10 dB softer, 0-10 ms, upper 12 dB of strength / below it')
    for n in N:
        g = get(n, 'g'); print(f'{n:10s}', '  '.join(f'{t} ' + '/'.join(f1(-10 * line(g[k], pool(n, lo, hi, 0)[k])[0], 5) for k in (g > -12.5, g < -7)) for t, lo, hi in G))
    print('1. extra dB per 10 dB SOFTER (Naked: per layer of 3, x1.25, direction only)'); print(' ' * 24 + ''.join(f'| {t:^29s}' for t, *_ in G)); print('tom'.ljust(11) + 'Hz  range     ' + ('|  0-10 10-30 60-110 200-350   ') * 5)
    R = {}
    for n in N:
        v = [[slope(n, pool(n, lo, hi, m)) for m in (0, 1, 3, 5)] for _, lo, hi in G]; R[n] = v; print(f"{n:10s} {float(get(n, 'f0')):3.0f} {np.ptp(get(n, 'g')):4.0f} dB    " + ' | '.join(' '.join(f1(q) for q in w) + ' ' for w in v))
    print('\n2. main note and overtones. level at 60-100 / 160-260 ms, extra per 10 dB softer | its fade, dB/s 50-250 ms: hard (>-5), medium, soft (<-14) ; 250-1000 ms: the same | overtones (notes from 1.3 to 6 x, within 35 dB): level 30-60 ms, 160-260 ms; median fade hard -> soft')
    for n in N:
        f = get(n, 'f'); f0 = float(get(n, 'f0')); g = get(n, 'g'); j = int(np.argmin(abs(f - f0))); lev = get(n, 'lev'); d = get(n, 'dec'); o = [i for i in range(len(f)) if 1.3 < f[i] / f0 < 6 and get(n, 'size')[i] > -35]; Z = (g > -5, (g <= -5) & (g > -14), (g <= -14) & (g > -40)); md = lambda y, k: np.nanmedian(y[k]) if np.isfinite(y[k]).sum() > 1 else np.nan
        print(f'{n:10s} {f1(slope(n, lev[:, j, 2]))} {f1(slope(n, lev[:, j, 4]))} | ' + ' '.join(f1(md(d[:, j, 0], k), 4, 0) for k in Z) + ' ; ' + ' '.join(f1(md(d[:, j, 1], k), 4, 0) for k in Z) + ' | ' + f'{len(o)} notes at x' + ','.join(f'{f[i] / f0:.2f}' for i in o).ljust(34) + ''.join(f1(np.nanmedian([slope(n, lev[:, i, w]) for i in o])) for w in (1, 4)) + ' ; ' + ' '.join(f1(np.nanmedian([md(d[:, i, 0], k) for i in o]), 4, 0) for k in Z) + ' ; late ' + ' '.join(f1(np.nanmedian([md(d[:, i, 1], k) for i in o]), 4, 0) for k in Z))
    print('\n3. pitch drop of the main note: cents over its rest at 30-60 ms, by strength; time to half; and the engine rule (f/rest)^2 - 1 = c * 10^(p * dB), its c in % at the loudest and p (the engine has .04)')
    for n in N:
        b = get(n, 'bend'); g = get(n, 'g'); rest = np.nanmedian(b[g < -8, 4:]) if (g < -8).sum() > 3 else np.nanmedian(b[:, 5:]); c = 1200 * np.log2(b / rest); Z = ((-3, 1), (-7, -3), (-13, -7), (-22, -13), (-50, -22)); r = [np.nanmedian(c[(g > a) & (g <= z), 1]) if ((g > a) & (g <= z)).sum() > 1 else np.nan for a, z in Z]; top = np.nanmedian(c[g > -3], 0); t = np.array([np.mean(w) for w in WIN]); half = np.interp(-top[1] / 2, -top[1:], t[1:]) - t[1] if top[1] > 20 else np.nan
        y = (b[:, 1] / rest) ** 2 - 1; k = y > .004; q = np.polyfit(g[k], np.log10(y[k]), 1) if k.sum() > 7 and np.ptp(g[k]) > 5 else (np.nan, np.nan); print(f'{n:10s} rest {rest:5.1f} Hz | ' + ' '.join(f1(v, 5, 0) for v in r) + f' | over time, loudest: ' + ' '.join(f1(v, 4, 0) for v in top) + f' | half after {f1(1e3 * half, 4, 0)} ms | c {100 * 10 ** q[1]:5.1f} %  p {q[0]:.3f}')
    print('\n4. equal hits: spread in dB after a bent line over strength is taken out (what plain hiss would do by itself); likeness between neighbour / far bands; single notes, main note')
    for n in N:
        g = get(n, 'g'); lay = get(n, 'lay'); Y = get(n, 'Y'); own = lambda b, m: np.sqrt(18.9 / max(1.5, (get(n, 'lt')[m + 1] - get(n, 'lt')[m]) * (EB[b + 1] - EB[b])))
        def left(y):
            y = line(g, y)[2]          # the trend with strength is taken out first: a layer's own hits differ by 1-2 dB in strength
            r = np.full(len(y), np.nan)          # inside each layer, loudness trend of the layer's own hits not removed: loudness itself is out already
            for l in set(lay):
                k = (lay == l) & np.isfinite(y)
                if k.sum() > 2: r[k] = (y[k] - y[k].mean()) * np.sqrt(k.sum() / (k.sum() - 1))
            return r
        sd = lambda y: np.sqrt(np.nanmean(left(y) ** 2)); Rb = np.array([left(Y[:, b, m]) for m in (1, 3) for b in range(2, 11)]); Rb = np.where(np.isfinite(Rb), Rb, 0); C = np.corrcoef(Rb); near = np.nanmean([C[i, i + 1] for i in range(17) if i != 8]); far = np.nanmean([C[i, j] for i in range(18) for j in range(i + 3, 18) if (i < 9) == (j < 9)]); late = np.nanmean([C[i, i + 9] for i in range(9)])
        f = get(n, 'f'); f0 = float(get(n, 'f0')); lev = get(n, 'lev'); j = int(np.argmin(abs(f - f0))); o = [i for i in range(len(f)) if i != j and get(n, 'size')[i] > -35]; W = np.array([left(lev[:, i, 3]) for i in o]); W = np.where(np.isfinite(W), W, 0); cc = np.corrcoef(W) if len(o) > 1 else np.eye(1)
        print(f'{n:10s} ' + ' | '.join(f'{t} ' + ' '.join(f'{sd(pool(n, lo, hi, m)):.1f}' for m in (0, 1, 3, 5)) for t, lo, hi in G) + f' | bands alike: next {near:.2f}, far {far:.2f}, early with late {late:.2f} | main {sd(lev[:, j, 3]):.1f}, overtones ' + ' '.join(f'{sd(lev[:, i, 3]):.1f}' for i in o) + f' (alike {np.mean(cc[np.triu_indices(len(o), 1)]):.2f}) | level {sd(get(n, "L")):.1f}')
