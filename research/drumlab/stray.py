"""Finds takes with stray noises (beater bounce, rattles): moments in the fade that one take has and its sister takes don't.  python stray.py rusty24   -> ../out/kicks/stray_rusty24.pkl
Compared with the MIDDLE of the other takes at the same strength, in 20 ms steps from 40 to 500 ms, only where the take is clearly above its own hiss.
Left out: two or more moments over 9 dB, or one over 12 dB. The fitting scripts skip these takes."""
import sys, pickle, os, numpy as np, core, kicks, noise as nz
SR = nz.SR; B = [(250, 500), (500, 1000), (1000, 2000), (2000, 5000)]; T = np.arange(.04, .5, .02); LIMIT = 9.
def fade(x, c): return np.array([[core.db((e[int((c + a) * SR):int((c + a + .02) * SR)]).mean() + 1e-16) for a in T] for e in [core.bp(x, SR, lo, hi, 3) ** 2 for lo, hi in B]])
def onset(x): e = core.bp(x, SR, 40, 200, 2) ** 2; return np.argmax(e > .1 * e.max()) / SR
def known(name): f = f'{kicks.OUT}/stray_{name}.pkl'; return pickle.load(open(f, 'rb')) if os.path.exists(f) else set()
if __name__ == '__main__':
    name = sys.argv[1]; X = nz.real(sorted({p[1] for p in kicks.SETS[name]()}), name); out = set(); worst = []
    for l in sorted({h['layer'] for h in X}):
        S = [h for h in X if h['layer'] == l]; F = np.array([fade(h['x'], onset(h['x'])) for h in S])
        for i, h in enumerate(S):
            others = np.median(np.delete(F, i, 0), 0); d = F[i] - others; bg = np.median(F[i][:, -6:], 1)[:, None]; d = np.where(F[i] > np.minimum(bg, others[:, -6:].max(1)[:, None]) + 6, d, 0); n = int((d > LIMIT).sum()); b, t = np.unravel_index(d.argmax(), d.shape); worst.append((d.max(), n, l, h['rep'], B[b], T[t]))
            if n >= 2 or d.max() > 12: out.add((l, h['rep']))
    for w in sorted(worst, reverse=True)[:12]: print(f'  strength {w[2]} take {w[3] + 1}: up to {w[0]:+.0f} dB over its sisters ({w[4][0]}-{w[4][1]} Hz, {1e3 * w[5]:.0f} ms), {w[1]} moments over {LIMIT:.0f} dB' + ('   LEFT OUT' if (w[2], w[3]) in out else ''))
    pickle.dump(out, open(f'{kicks.OUT}/stray_{name}.pkl', 'wb')); print(f'{name}: {len(X)} takes, left out {sorted((a, b + 1) for a, b in out)} (strength, take)')
