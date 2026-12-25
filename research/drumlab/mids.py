"""Does the tone of the mids move over time like the sample's?   python mids.py <name> <copy> [<copy> ...]      (centre of 300-3500 Hz, 16 ms windows; levels in fine steps; hiss gaps)"""
import sys, numpy as np, core, noise as nz, anykick as ak
from scipy.signal import correlate
SR = nz.SR; C0 = 400; f = np.fft.rfftfreq(8192, 1 / SR); T = [5, 12, 20, 28, 36, 44, 52, 60, 68, 76, 84, 92, 100, 110, 120, 135, 150, 170, 200]; E = np.geomspace(200, 12000, 25); TT = np.arange(4, 220, 6)
def spec(y, T, win): n = int(win * SR / 1e3); z = np.pad(y, (n, n)); return np.array([np.abs(np.fft.rfft(z[C0 + int(t * SR / 1e3) - n // 2 + n:][:n] * np.hanning(n), 8192)) ** 2 for t in T])
def centre(y, lo=300, hi=3500): k = (f >= lo) & (f < hi); P = spec(y, T, 16)[:, k]; return np.exp(P @ np.log(f[k]) / P.sum(1))
def fine(y): P = spec(y, TT, 14); return np.array([P[:, (f >= a) & (f < b)].mean(1) for a, b in zip(E[:-1], E[1:])])
def gaps(y, a=25, b=65): e = np.convolve(core.bp(y, SR, 700, 6000, 3) ** 2, np.hanning(66) / 33, 'same')[C0 + int(a * 44.1):C0 + int(b * 44.1)]; return np.subtract(*core.db(np.percentile(e, [90, 10])))
if __name__ == '__main__':
    x = nz.real((1,), sys.argv[1] + '24')[0]['x']; print(f'{"centre of the mids, Hz, at ms":34s}' + ' '.join(f'{t:4d}' for t in T)); X = centre(x); print(f'{"sample":34s}' + ' '.join(f'{q:4.0f}' for q in X)); FX = core.db(fine(x))
    for n in sys.argv[2:]:
        s, v, i = ak.load(n); H = [ak.hit(s, v, -17., np.random.default_rng(q), 0., .5) for q in range(10)]; y = H[0]; lag = int(np.argmax(correlate(core.bp(x, SR, 25, 300, 2)[:9000], core.bp(y, SR, 25, 300, 2)[:9000], 'full'))) - 8999; H = [np.roll(h, lag) for h in H]; C = np.array([centre(h) for h in H]); K = np.median(C, 0); F = [fine(h) for h in H]; M = np.mean(F, 0); D = core.db(M) - FX; own = np.mean([np.sqrt(((core.db(F[j]) - core.db(np.mean(np.delete(F, j, 0), 0))) ** 2).mean()) for j in range(4)])
        same = ' '.join(f'{100 * (lambda p, q: p @ q / np.linalg.norm(p) / np.linalg.norm(q))(core.bp(x, SR, a, b, 2)[:12000], core.bp(H[0], SR, a, b, 2)[:12000]):.0f}' for a, b in ((25, 60), (60, 110), (110, 200), (200, 400), (400, 900), (900, 2000)))
        print(f'{n:34s}' + ' '.join(f'{q:4.0f}' for q in K) + f'\n     off by {np.sqrt((np.log2(K / X)[2:] ** 2).mean()):.2f} octaves from 20 ms on | fine grid (24 ranges, 6 ms steps) off by {np.sqrt((D ** 2).mean()):.1f} dB, 200-900 Hz {np.sqrt((D[E[1:] < 950] ** 2).mean()):.1f}, chance alone gives about {own:.1f} | gaps in the hiss 25-65 ms {np.median([gaps(h) for h in H]):.0f} dB (sample {gaps(x):.0f}) | wave alike % {same}')
