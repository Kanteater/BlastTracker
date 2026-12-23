"""Fit the engine's tones to real hits (25-1000 Hz).  Finds shared tones greedily, then refines."""
import sys, pickle, numpy as np, core, kicks, repeatable as rp
from scipy.signal import resample_poly, butter, sosfiltfilt
from scipy.optimize import least_squares
import engine as E
R = 4410; N = int(.5 * R); LEAD = 400 / 44100
PRE = lambda y: np.diff(y, prepend=0, axis=-1) * R / (2 * np.pi * 100)                # weight rising with pitch, so the small high tones count too
def load(name='anechoic', layers=(1, 2, 3, 4, 5)):
    H = []
    for l in layers:
        X, sr = rp.hits(name, l); X, _ = rp.lineup(X, sr)
        for r, x in enumerate(X):
            y = resample_poly(np.concatenate([x, np.zeros(4410)]), 1, 10)[:N]; y = sosfiltfilt(butter(3, [22, 1000], 'bandpass', fs=R, output='sos'), y); H.append(dict(layer=l, rep=r, y=y, rms=np.sqrt((PRE(y) ** 2).sum())))
    return H
def cols(p, f, d, B, m, sh=None, fall=0.):
    t0, w, g = p; F, D = E.pulse(N, R, LEAD + t0 / 1e3, w / 1e3); Z, P = E.body(F, R, f, d, 10 ** (g / 20), B, m, 2, np.ones(len(f)) if sh is None else sh, fall)
    A = np.concatenate([Z.real, Z.imag, [F / 300, D / 3e5]]); return A, P
def solve(h, A, ridge=1e-5):
    Q = PRE(A).T; y = PRE(h['y']); G = Q.T @ Q; c = np.linalg.solve(G + ridge * np.trace(G) / len(G) * np.eye(len(G)), Q.T @ y); r = (y - Q @ c) / h['rms']; return c, r
def fit_hit(h, p, f, d, B, m, n=12):
    r = least_squares(lambda q: solve(h, cols(q, f, d, B, m)[0])[1], p, x_scale=(.3, 1, 2), diff_step=1e-3, max_nfev=n, bounds=((-6, 2, -90), (6, 25, 10))); return r.x, 2 * r.cost
if __name__ == '__main__':
    LY = tuple(int(c) for c in sys.argv[1]) if len(sys.argv) > 1 else (1, 2, 3, 4, 5); H = load(layers=LY); T = [h for h in H if h['rep'] in (1, 4)]                             # two hits per strength while searching for the tones
    B, m, f0 = 1., .76, 40.7; law = pickle.load(open(f'{kicks.OUT}/compare.pkl', 'rb'))['law']['anechoic'][1]; print('bend law', law)
    f, d = np.array([f0]), np.array([3.]); pk = lambda h: core.db((core.bp(h['y'], R, 28, 58)[int(.05 * R):int(.12 * R)] ** 2).mean() * 2)
    B, m = 10 ** law[1], law[0]; P0 = {1: 14., 2: 12., 3: 10., 4: 8., 5: 6.}
    for h in T: h['p'] = np.array([0., P0[h['layer']], pk(h) + 3])
    grid = np.array([(a, b) for a in np.geomspace(45, 1000, 90) for b in (4, 10, 25, 60, 140)])
    for it in range(16):
        gain = np.zeros(len(grid))
        for h in T:
            A, _ = cols(h['p'], f, d, B, m); c, r = solve(h, A); Q = PRE(A).T; U, _ = np.linalg.qr(Q); F, _ = E.pulse(N, R, LEAD + h['p'][0] / 1e3, h['p'][1] / 1e3)
            Z, _ = E.body(F, R, np.concatenate([f[:1], grid[:, 0]]), np.concatenate([d[:1], grid[:, 1]]), 10 ** (h['p'][2] / 20), B, m, 2, np.ones(len(grid) + 1)); Z = PRE(Z[1:])
            for j in range(len(grid)): V = np.stack([Z[j].real, Z[j].imag], 1); V -= U @ (U.T @ V); V, _ = np.linalg.qr(V); gain[j] += ((V.T @ r) ** 2).sum()
        j = gain.argmax(); f, d = np.append(f, grid[j, 0]), np.append(d, grid[j, 1])
        if it % 3 == 2 or it == 15:
            for h in T: h['p'], h['e'] = fit_hit(h, h['p'], f, d, B, m, 6)
            u = lambda v: (f[0] * 2 ** (v[0] / 12), )                                # shared refinement of pitches and fades
            K = len(f); x = np.concatenate([np.log(f), np.log(d)]); J = lambda x: np.concatenate([solve(h, cols(h['p'], np.exp(x[:K]), np.exp(x[K:]), B, m)[0])[1] for h in T])
            s = least_squares(J, x, x_scale=np.r_[np.full(K, .02), np.full(K, .3)], diff_step=1e-4, max_nfev=5, bounds=(np.r_[np.full(K, 3.), np.full(K, 0.)], np.r_[np.full(K, 7.), np.full(K, 6.2)])); f, d = np.exp(s.x[:K]), np.exp(s.x[K:])
            e = {l: 100 * np.mean([(solve(h, cols(h['p'], f, d, B, m)[0])[1] ** 2).sum() for h in T if h['layer'] == l]) for l in LY}
            print(f'{K:2d} tones, left over by strength: ' + ' '.join(f'{v:5.1f}%' for v in e.values()), flush=True)
    o = np.argsort(f); print('tones Hz/fade dB per s: ' + ' '.join(f'{f[i]:.0f}/{8.686 * d[i]:.0f}' for i in o)); print('per hit (start ms, width ms, ring level dB):', [(h['layer'], *np.round(h['p'], 1)) for h in T])
    pickle.dump(dict(f=f, d=d, B=B, m=m, p={(h['layer'], h['rep']): h['p'] for h in T}), open(f'{kicks.OUT}/engine_tones' + ('' if len(LY) == 5 else '_' + sys.argv[1]) + '.pkl', 'wb'))
