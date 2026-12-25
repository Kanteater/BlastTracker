"""Swoop and ring check: copy against real, by third octave and time, plus how fast the sound's middle pitch slides down.  python judge2.py [picture name]"""
import sys, numpy as np, render as rd, noise as nz, core, kick2, picture as pc
T = [(0, 15), (15, 40), (40, 80), (80, 130), (130, 200), (200, 300)]; F = [40, 50, 63, 80, 100, 126, 159, 200, 252, 317, 400, 504, 635, 800, 1008, 1600, 2500, 4000]
b = lambda x, f: np.array([core.db((core.bp(x, 44100, f / 1.122, f * 1.122, 2)[400 + int(a * 44.1):400 + int(c * 44.1)] ** 2).mean()) for a, c in T])
def slide(x):
    """Middle pitch (loudness-weighted, 60-1500 Hz, in octaves above 60 Hz) every 10 ms: the path a swoop would take."""
    f = np.geomspace(60, 1500, 40); A = 10 ** (.3 * (pc.cq(x[:16000], f, 5, 88, 14000) + 6 * np.log2(f / 60)[:, None]) / 10); q = (A * np.log2(f / 60)[:, None]).sum(0) / A.sum(0); q = q[200 // 44:]; return np.array([q[i:i + 5].mean() for i in range(0, 130, 5)])
if __name__ == '__main__':
    s, H, v = kick2.load(); R = nz.real((2, 3, 4, 5)); rng = np.random.default_rng(4); out = []
    for l in (2, 3, 4, 5):
        r = [h['x'] for h in R if h['layer'] == l]; c = [rd.hit(s, v, v.mark[l - 1], rng) + rd.hiss(s, 26460, rng) for _ in range(9)]; A = np.array([np.mean([b(x, f) for x in r], 0) for f in F]); C = np.array([np.mean([b(x, f) for x in c], 0) for f in F])
        if l in (3, 5): print(f'strength {l}: copy minus real, dB   ' + '  '.join(f'{a}-{z} ms' for a, z in T)); [print(f'   {f:5d} Hz ' + '  '.join(f'{q:+5.0f} [{p:4.0f}]' for q, p in zip(d, e))) for f, d, e in zip(F, C - A, A)]
        a, k = np.array([slide(x) for x in r]), np.array([slide(x) for x in c]); print(f'strength {l}: middle pitch path, octaves above 60 Hz, at 10, 30, 50, 100, 150, 200, 250 ms: real ' + ' '.join(f'{q:.2f}' for q in a.mean(0)[[1, 3, 5, 10, 15, 20, 25]]) + ' | copy ' + ' '.join(f'{q:.2f}' for q in k.mean(0)[[1, 3, 5, 10, 15, 20, 25]]) + f' | real spread {a.std(0).mean():.2f}')
    if len(sys.argv) > 1:
        for l in (3, 5): r = [h['x'] for h in R if h['layer'] == l]; y, q, z = rd.hit(s, v, v.mark[l - 1], rng, split=True); pc.sheet([r[1], r[4], y + q + z, y + q, q], f'../out/kicks/pics/{sys.argv[1]}_{l}.png')
