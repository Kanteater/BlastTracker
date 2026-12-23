"""Does one drum's behaviour carry over to another?  python carry.py rusty
1) how far each copy is from the real drum (dB, by band and time, first 60 ms, only where the real drum is above its own hiss), 2) how much each band drops from the hardest hit, real against borrowed."""
import sys, numpy as np, core, anykick as ak, check, noise as nz, render as rd
SR = nz.SR; name = sys.argv[1]; F, O = ak.load(f'{name}_full'), ak.load(f'{name}_one_borrowed'); mark = F[1].mark; src = F[2]['name']; N = len(mark); K = [('low 25-120', (0, 1)), ('mid 120-1k', (2, 3, 4)), ('high 1k-16k', (5, 6, 7, 8))]
def tab(xs): return np.array([check.table(*x)[:, :4] for x in xs])
real, ok = {}, {}
for l in range(1, N + 1):
    R = check.real(src, l); real[l] = tab(R); bg = np.mean([[core.db((core.bp(x / check.kweight(x), SR, lo, hi, 3)[-5000:] ** 2).mean()) for lo, hi in check.FB] for x, _ in R], 0); ok[l] = real[l].mean(0) > bg[:, None] + 6
def rms(d, l, k): k = list(k); m = ok[l][k]; return np.sqrt((d[k][m] ** 2).mean()) if m.any() else np.nan
row = lambda n, f: [print(f'   {t:12s}' + ' '.join(f'{f(l, k):5.1f}' for l in range(1, N + 1))) for t, k in K]
print('dB off (rms), strengths 1 to', N)
for t, (s, v, i) in (('full copy', F), ('one-hit copy', O)): c = {l: tab([(rd.hiss(s, int(.6 * SR), np.random.default_rng(q)) + ak.hit(s, v, mark[l - 1], np.random.default_rng(50 + q)), nz.LEAD) for q in range(8)]).mean(0) for l in real}; print(' ' + t); row(t, lambda l, k: rms(c[l] - real[l].mean(0), l, k))
print(' one hard real hit, only turned down (what a plain sampler does)'); row('', lambda l, k: rms(real[N].mean(0) - real[l].mean(0), l, k)); print(' two real repeats against each other'); row('', lambda l, k: rms(real[l][0] - real[l][1], l, k))
g = np.array([mark[l - 1] for l in (11, 8, 5, 2)]); print('drop of each band from the hardest hit, dB (bands: ' + ' '.join(f'{np.exp(m):.0f}' for m in ak.MID) + ' Hz); force drop in front')
wf, wo = F[2], O[2]; at = lambda w, q: np.array([np.interp(q, w['G'], c) for c in w['want'].T])
for q in g: print(f'  {q - mark[-1]:5.1f} real    ' + ' '.join(f'{x:6.1f}' for x in at(wf, q) - at(wf, mark[-1])) + '\n        borrowed' + ' '.join(f'{x:6.1f}' for x in at(wo, q) - at(wo, mark[-1])))
