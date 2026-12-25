"""Do soft hits of a one-hit copy do what the setting asks for?   python setting_check.py jmind_c4_open   -> level minus asked per band, pitch over time, how much still clips; picture ../out/kicks/pics/<name>.png"""
import sys, numpy as np, core, noise as nz, anykick as ak, picture, kicks
SR = nz.SR; s, v, i = ak.load(sys.argv[1]); b = ak.borrow(i['kind']); x = nz.real((i['hit'][0],), i['name'])[i['hit'][1]]['x']; A = ak.parts(x, nz.LEAD, ak.env13(x)[:, -300:].mean(1)); W = [x]
def pitch(y): y = core.bp(y, SR, 25, 160, 2); z = np.nonzero((y[:-1] < 0) != (y[1:] < 0))[0]; z = z + y[z] / (y[z] - y[z + 1]); return ' '.join(f'{np.interp(t, ((z[:-1] + z[1:]) / 2 - 400) / SR * 1e3, SR / 2 / np.diff(z)):4.0f}' for t in (10, 15, 20, 30, 40, 60))
print(sys.argv[1], '| sample pitch at 10 15 20 30 40 60 ms', pitch(x))
for g in (-36, -32, -28, -24, -20, -17):
    H = [ak.hit(s, v, g, np.random.default_rng(q), 1., .45) for q in range(5)]; P = core.db(np.mean([10 ** (ak.parts(h, nz.LEAD) / 10) for h in H], 0)); T = A + ak.trend(ak.share(ak.change(b, 'M', g) - (ak.change(b, 'M', -17. - i['up']) if i.get('up') else 0.), i.get('much', 1.)))[0]; D = np.where(T > T.max(1)[:, None] - 45, P - T, np.nan); L = ak.hit(s, v, g, np.random.default_rng(0), 0., .45, split=True)[0]; cl = 1e3 * (np.abs(L) >= getattr(s, 'clip', 9) * .999).sum() / SR
    print(f'  {g + 17:4d} dB: ' + ' '.join(f'{q:5.1f}' for q in np.nanmean(D, 0)) + f' | burst ' + ' '.join(f'{q:4.0f}' for q in D[1]) + f' | pitch {pitch(H[0])} | clips {cl:.0f} ms')
    if g in (-32, -24, -17): W.append(H[0])
picture.sheet([w / np.abs(w).max() for w in W], f'{kicks.OUT}/pics/{sys.argv[1]}.png', lo=30, hi=12000, ms=300, rng=60, cyc=8, W=420, lead=400, marks=(50, 100, 200, 400, 800, 1600, 3200, 6400))
