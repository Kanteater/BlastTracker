"""One drum patch for every strength: tones, fades, gains, bend are shared by all hits. Each hit only has a start time, a pulse width and a force.
Fitted on half of the repeats, judged on the other half.   python patch.py <variant>"""
import sys, pickle, time, numpy as np, core, kicks
from scipy.optimize import least_squares
from copy_tones import load, cols, PRE, R, N, LEAD
VAR = dict(none=0, first=1, all=2, each=3)
def err_pairs(H):                                       # yardstick: how far apart are two real repeats (best gain and shift)?
    o = {}
    for l in sorted({h['layer'] for h in H}):
        Y = [PRE(h['y']) for h in H if h['layer'] == l]; e = []
        for i in range(len(Y)):
            for j in range(len(Y)):
                if i != j: b = [(lambda q: 1 - (Y[i] @ q) ** 2 / (q @ q) / (Y[i] @ Y[i]))(np.roll(Y[j], k)) for k in range(-4, 5)]; e.append(min(b))
        o[l] = 100 * np.median(e)
    return o
class Patch:
    fall = 0.          # > 0: the bend fades by itself (engine.body)
    def __init__(s, T, mode): s.f, s.d, s.B, s.m = T['f'].copy(), T['d'].copy(), T['B'], T['m']; s.mode = mode; s.sh = dict(none=np.zeros, first=lambda K: np.eye(1, K)[0], all=np.ones, each=np.ones)[mode](len(s.f)); s.c = None
    def A(s, p): return PRE(cols(p, s.f, s.d, s.B if s.mode != 'none' else 0., s.m, s.sh, s.fall)[0] * 10 ** (p[2] / 20)).T
    def res(s, h, p): return (PRE(h['y']) - s.A(p) @ s.c) / h['rms']
    def gains(s, H, lam=1e-6):
        G = 0; b = 0
        for h in H: A = s.A(h['p']) / h['rms']; G = G + A.T @ A; b = b + A.T @ (PRE(h['y']) / h['rms'])
        s.c = np.linalg.solve(G + lam * np.trace(G) / len(G) * np.eye(len(G)), b)
    def hit(s, h, n=8): r = least_squares(lambda q: s.res(h, q), h['p'], x_scale=(.2, 1, 1), diff_step=1e-3, max_nfev=n, bounds=((-8, 2, -90), (8, 25, 20))); h['p'] = r.x; return 2 * r.cost
    def shared(s, H, n=3):
        K = len(s.f); each = s.mode == 'each'; own = s.fall > 0; x = np.concatenate([np.log(s.f), np.log(s.d), [np.log(max(s.B, 1e-6)), s.m], s.sh[1:] if each else [], [np.log(s.fall)] if own else []])
        def put(x):
            s.f, s.d, s.B, s.m = np.exp(x[:K]), np.exp(x[K:2 * K]), np.exp(x[2 * K]), x[2 * K + 1]
            if each: s.sh = np.r_[1., x[2 * K + 2:3 * K + 1]]
            if own: s.fall = np.exp(x[-1])
        def J(x): put(x); s.gains(H); return np.concatenate([s.res(h, h['p']) for h in H])
        lo = np.r_[np.full(K, 3.), np.full(K, 0.), -9, .3, np.full(K - 1 if each else 0, -.5), [2.] * own]; hi = np.r_[np.full(K, 7.1), np.full(K, 6.6), 9, 1.5, np.full(K - 1 if each else 0, 2.), [6.5] * own]
        if getattr(s, 'mlock', None): lo[2 * K + 1], hi[2 * K + 1] = s.mlock - .01, s.mlock + .01          # one single hit can't tell how the bend fades: use a known drum's curve
        r = least_squares(J, np.clip(x, lo + 1e-6, hi - 1e-6), x_scale=np.r_[np.full(K, .02), np.full(K, .3), .2, .1, np.full(K - 1 if each else 0, .3), [.3] * own], diff_step=1e-4, max_nfev=n, bounds=(lo, hi)); put(r.x); s.gains(H)
if __name__ == '__main__':
    t = time.time(); v = sys.argv[1]; H = load(); T = pickle.load(open(f'{kicks.OUT}/engine_tones.pkl', 'rb')); P0 = {1: 13., 2: 11., 3: 9., 4: 7.5, 5: 6.5}
    pk = lambda h: float(core.db((core.bp(h['y'], R, 28, 58)[int((LEAD + .05) * R):int((LEAD + .09) * R)] ** 2).mean() * 2)) + 2
    for h in H: h['p'] = np.array([0., P0[h['layer']], pk(h)])
    A, Bt = [h for h in H if h['rep'] % 2 == 0], [h for h in H if h['rep'] % 2]; s = Patch(T, v); s.gains(A)
    e1 = lambda S: ' '.join(f"{100 * np.mean([(s.res(h, h['p']) ** 2).sum() for h in S if h['layer'] == l]):5.1f}" for l in range(1, 6)); o = ''
    for it in range(4):
        for h in A: s.hit(h, 5)
        s.gains(A); s.shared(A if it > 1 else A[::2], 2)
        if time.time() - t > 150: break
    for h in A: s.hit(h, 10)
    for h in Bt: s.hit(h, 14)
    y = err_pairs(H); print(f'bend on {v:6s} left over % by strength | fitted hits {e1(A)} | unseen hits {e1(Bt)} | two real repeats ' + ' '.join(f'{q:5.1f}' for q in y.values()) + f' | B {s.B:.2f} m {s.m:.2f} f0 {s.f[0]:.2f} ({time.time() - t:.0f}s)')
    pickle.dump((s, H), open(f'{kicks.OUT}/patch_{v}.pkl', 'wb'))
