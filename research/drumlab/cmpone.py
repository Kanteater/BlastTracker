"""How close is a one-hit copy to its own sample at the strength it was learned from?   python cmpone.py jmind_lo_open jmind_hi_open ...
Off = level error per band (rows: moments). Same = how alike the waves are, 100% = identical."""
import sys, numpy as np, core, noise as nz, anykick as ak
SR = nz.SR; W = [(25, 60), (60, 110), (110, 200), (200, 400), (400, 900), (900, 2000)]
for f in sys.argv[1:]:
    s, v, i = ak.load(f); x = nz.real((i['hit'][0],), i['name'])[i['hit'][1]]['x']; H = [ak.hit(s, v, -17. - getattr(s, 'up', 0.), np.random.default_rng(q), 0., .6) for q in range(6)]; bg = ak.env13(x)[:, -300:].mean(1); lag = min(range(-400, 401, 2), key=lambda k: ((core.bp(np.roll(H[0], k) - x, SR, 25, 300, 2)[:12000]) ** 2).sum())
    A = ak.parts(x, nz.LEAD + lag / SR, bg); B = core.db(np.mean([10 ** (ak.parts(h, nz.LEAD) / 10) for h in H], 0)); D = B - A; print(f'{f}: starts {1e3 * lag / SR:.1f} ms in | level off, dB, by band ' + ' '.join(f'{np.sqrt(np.nanmean(q ** 2)):.1f}' for q in D.T))
    for n, q in zip(('click', 'burst', '13-28', '30-55', '60-110'), D): print(f'   {n:7s}' + ' '.join(f'{z:5.1f}' for z in q))
    y = np.roll(H[0], lag); print('   same, % ' + ' '.join(f'{a}-{b} Hz {100 * (lambda p, q: p @ q / np.linalg.norm(p) / np.linalg.norm(q))(core.bp(x, SR, a, b, 2)[:12000], core.bp(y, SR, a, b, 2)[:12000]):.0f}' for a, b in W))
