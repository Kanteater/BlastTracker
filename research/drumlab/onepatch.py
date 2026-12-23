"""One patch, tone levels on a straight line soft to hard, contact time from force by one rule.   python onepatch.py <flat|line> <training strengths, e.g. 12345 or 135> <out>
Fitted on even repeats of the training strengths; everything else is unseen. 12345 starts from patch_q1.5, others from tones found without the left-out strengths."""
import sys, pickle, time, numpy as np, kicks
from scipy.optimize import least_squares
from patch import Patch
from copy_tones import PRE, load, cols
class Line(Patch):
    line = True; rule = None
    def u(s, p): return np.clip((p[2] + 25) / 10, -1.5, 1.2) if s.line else 0.
    def res(s, h, p): c = s.c[0] + s.u(p) * s.c[1]; return (PRE(h['y']) - s.A(p) @ c) / h['rms']
    def gains(s, H, lam=1e-5):
        G = 0; b = 0
        for h in H: A = s.A(h['p']); A = np.hstack([A, s.u(h['p']) * A]) / h['rms']; G = G + A.T @ A; b = b + A.T @ (PRE(h['y']) / h['rms'])
        n = len(G) // 2; t = np.trace(G[:n, :n]) / n; L = np.r_[np.full(n, lam * t), np.full(n, (30 * lam if s.line else 1e6) * t)]; s.c = np.linalg.solve(G + np.diag(L), b).reshape(2, n)
    def width(s, g): return np.clip(s.rule[0] + s.rule[1] * 10 ** (-np.asarray(g) / 20), 4, 24)
    def fit_rule(s, H): g = np.array([h['p'][2] for h in H]); w = np.array([h['p'][1] for h in H]); A = np.stack([np.ones(len(g)), 10 ** (-g / 20)], 1); W = 1 / w; s.rule = np.linalg.lstsq(A * W[:, None], w * W, rcond=None)[0]
    def ruled(s, h, n=8):                                                       # only start time and force are free, contact time follows the rule
        b = []
        for d in (0., -1.5, 1.5):
            r = least_squares(lambda q: s.res(h, [q[0], s.width(q[1]), q[1]]), [np.clip(h['p'][0] + d, -7.9, 7.9), h['p'][2]], x_scale=(.2, 1), diff_step=1e-3, max_nfev=n, bounds=((-8, -60), (8, 0))); b.append((r.cost, r.x))
        x = min(b, key=lambda v: v[0])[1]; h['p'] = np.array([x[0], s.width(x[1]), x[1]])
if __name__ == '__main__':
    t = time.time(); kind, tr, out = sys.argv[1:4]; tr = [int(c) for c in tr]
    if len(tr) == 5: s0, H, _ = pickle.load(open(f'{kicks.OUT}/patch_q1.5.pkl', 'rb'))
    else:
        T = pickle.load(open(f'{kicks.OUT}/engine_tones_{sys.argv[2]}.pkl', 'rb')); s0 = Patch(T, 'all'); H = load(); m = {1: (16.4, -36), 2: (9.7, -27), 3: (8.2, -23), 4: (7.7, -19), 5: (7.1, -17)}
        for h in H: h['p'] = np.array([0., *m[h['layer']]])
    s = Line(dict(f=s0.f, d=s0.d, B=s0.B, m=s0.m), 'all'); s.line = kind == 'line'; A = [h for h in H if h['rep'] % 2 == 0 and h['layer'] in tr]; s.gains(A); lim = 30 if len(tr) == 5 else 60
    while time.time() - t < lim:
        for h in A: s.hit(h, 4)
        s.gains(A); s.shared(A[::2], 1)
    e = lambda S: ' '.join(f"{100 * np.mean([(s.res(h, h['p']) ** 2).sum() for h in S if h['layer'] == l]):5.1f}" if any(h['layer'] == l for h in S) else '    -' for l in range(1, 6))
    s.fit_rule(A)
    for _ in range(2):
        for h in A: s.ruled(h, 5)
        s.gains(A)
    for h in H:
        if h not in A if False else not any(h is a for a in A): s.ruled(h, 6)
    print(f'{kind} {tr}: {len(s.f)} tones, contact = {s.rule[0]:.1f} + {s.rule[1]:.3f}/force ms, bend {s.B:.1f} curve {s.m:.2f} | fitted {e(A)} | unseen {e([h for h in H if not any(h is a for a in A)])} ({time.time() - t:.0f}s)', flush=True)
    pickle.dump((s, H), open(f'{kicks.OUT}/one_{out}.pkl', 'wb'))
