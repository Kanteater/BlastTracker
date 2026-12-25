"""How close does a snare made from one sample, with nobody's help, come to the real drum? Against the benchmark (several hits, some numbers set by hand).   python drop_check.py <name>   (bp-venv, after drop_render.py)
floor = how far the average of a few real hits is from the average of the others: closer than that means nothing"""
import sys; from snare_kits_page import *; BM = OUT + 'benchmark-snares-2026-12-24/'
F = np.fft.rfftfreq(1 << 15, 1 / SR); FQ = 25. * 2 ** (np.arange(7, 28) / 3); nm = lambda x: np.asarray(x, float) / 10 ** (level(np.asarray(x, float)) / 20)
def one(x, a, b): s = np.abs(np.fft.rfft(np.pad(nm(x), (0, 40000))[LEAD + int(a * SR):LEAD + int(b * SR)], 1 << 15)) ** 2; return np.array([s[(F > q / 2 ** (1 / 6)) & (F < q * 2 ** (1 / 6))].mean() for q in FQ])
if __name__ == '__main__':
    n = sys.argv[1]; D = np.load(OUT + f'drop/{n}_play.npz'); S = np.load(BM + f'snare_{n}.npz'); at = DR[n][0]; print(f'{n}: average miss, dB, in the first 30 ms / 30-120 / 120-350'); tot = {}
    for p in (100, 80, 40):
        q = at if p == 80 else p; G = [R[n][k] for k in RL[n](p)]; V = {'hands-off': [D[f'{p}|{i}'] for i in range(8)], **({'hands-off + my numbers': [D[f'hand|{p}|{i}'] for i in range(8)]} if p != 80 else {}), 'benchmark': [S[k] for k in S.files if k.startswith(f'{q}|1|1|')][:8]}
        W3 = ((0, .03), (.03, .12), (.12, .35)); g = [np.array([one(x, *w) for x in G]) for w in W3]; L = lambda s: 10 * np.log10(s.mean(0) + 1e-12)
        fl = [np.mean([np.abs(L(t[i::2]) - L(t[1 - i::2])).mean() for i in (0,)]) / np.sqrt(2) if len(t) > 1 else np.nan for t in g]; print(f'  {p:3d}% ({len(G)} real hits)  ' + ' | '.join(f'{k} ' + ' '.join(f'{np.abs(L(np.array([one(x, *w) for x in X])) - L(t)).mean():.1f}' for w, t in zip(W3, g)) for k, X in V.items()) + ' | floor ' + ' '.join(f'{v:.1f}' for v in fl))
        for k in ('hands-off', 'benchmark'): d = [L(np.array([one(x, *w) for x in V[k]])) - L(t) for w, t in zip(W3, g)]; j = np.unravel_index(np.argsort(-np.abs(np.array(d)).ravel())[:3], (3, len(FQ))); print(f'        {k:10s} furthest off: ' + ', '.join(f'{d[a][b]:+.0f} dB at {FQ[b]:.0f} Hz {("early", "middle", "late")[a]}' for a, b in zip(*j)))
        if p != 80: continue
        t8 = 10 * np.log10(np.array([one(x, 0, .12) for x in V['hands-off']]) + 1e-12); r8 = 10 * np.log10(np.array([one(x, 0, .12) for x in G]) + 1e-12); print(f'        hit to hit (spread, all bands): recipe {t8.std(0).mean():.1f} dB, real {r8.std(0, ddof=1).mean():.1f}')
