"""One line per strength: does anything odd happen on the way from soft to hard?   python strengths.py <copy> [<copy> ...]
lows / slap / top: level in dB against the hit's own lows, first 11 ms.  late mids: 200-450 Hz at 100-200 ms against the peak (should fall or stay, never swell).  ceiling: share of the first 80 ms.  gaps: how deep the hiss is choked."""
import sys, numpy as np, core, noise as nz, anykick as ak, mids
SR = nz.SR; PC = (100, 95, 90, 85, 80, 70, 60, 45, 30, 15); q = lambda y, lo, hi, a, b: core.db((core.bp(y, SR, lo, hi, 3)[400 + int(a * 44.1):400 + int(b * 44.1)] ** 2).mean() + 1e-14)
def line(s, v, p, n=8):
    H = [ak.hit(s, v, -17. - .21 * (100 - p), np.random.default_rng(40 + j), 1., .5) for j in range(n)]; pk = np.array([np.abs(h).max() for h in H]); m = lambda f: np.mean([f(h) for h in H]); low = m(lambda h: q(h, 25, 110, 0, 60)); top = s.crush[0] if getattr(s, 'crush', None) else 9.
    return [core.db(np.mean(pk ** 2)), low, m(lambda h: q(h, 400, 1200, 0, 11)) - low, m(lambda h: q(h, 2000, 4200, 0, 11)) - low, m(lambda h: q(h, 5800, 16000, 0, 11)) - low, m(lambda h: q(h, 200, 450, 100, 200)) - core.db(np.mean(pk ** 2)), 100 * m(lambda h: (np.abs(h[400:3928]) > .99 * top).mean()), np.median([mids.gaps(h) for h in H])]
if __name__ == '__main__':
    for f in sys.argv[1:]:
        s, v, i = ak.load(f); print(f'{f}: sample at {100 - i.get("up", 0) / .21:.0f}%, share of the setting {i.get("much", 1.)}\n   %    peak  lows | knock slap  top | late mids | ceiling  gaps')
        for p in PC: r = line(s, v, p); print(f' {p:3d}  {r[0]:6.1f} {r[1]:5.1f} | {r[2]:5.1f} {r[3]:5.1f} {r[4]:5.1f} | {r[5]:6.1f}    | {r[6]:4.0f}%  {r[7]:5.0f}')
