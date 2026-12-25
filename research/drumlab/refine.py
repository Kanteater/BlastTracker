"""Continue the one-patch fit: add tones that help ALL hits with shared gains, then polish.  python refine.py <add> <out>   (fitted on even repeats only)"""
import sys, pickle, time, numpy as np, core, kicks, engine as E
from patch import Patch
from copy_tones import PRE, R, N, LEAD
def add_tone(s, H, grid):
    K = 2 * len(s.f) + 2; AA = np.zeros((K, K)); AV = np.zeros((len(grid), K, 2)); VV = np.zeros((len(grid), 2, 2)); Vr = np.zeros((len(grid), 2))
    for h in H:
        t0, w, g = h['p']; A = s.A(h['p']) / h['rms']; r = s.res(h, h['p']); F, _ = E.pulse(N, R, LEAD + t0 / 1e3, w / 1e3); a = 10 ** (g / 20)
        Z, _ = E.body(F, R, np.r_[s.f[:1], grid[:, 0]], np.r_[s.d[:1], grid[:, 1]], a, s.B, s.m, 2, np.ones(len(grid) + 1)); Z = PRE(Z[1:]) * a / h['rms']; V = np.stack([Z.real, Z.imag], 2)
        AA += A.T @ A; AV += np.einsum('nk,jnv->jkv', A, V); VV += np.einsum('jnu,jnv->juv', V, V); Vr += np.einsum('jnv,n->jv', V, r)
    I = np.linalg.inv(AA + 1e-6 * np.trace(AA) / K * np.eye(K)); S = VV - np.einsum('jku,kl,jlv->juv', AV, I, AV); S += 1e-3 * np.trace(VV, axis1=1, axis2=2)[:, None, None] * np.eye(2)
    q = np.einsum('ju,juv,jv->j', Vr, np.linalg.inv(S), Vr); return q
if __name__ == '__main__':
    t = time.time(); n = int(sys.argv[1]); s, H = pickle.load(open(f'{kicks.OUT}/patch_all.pkl', 'rb')); A = [h for h in H if h['rep'] % 2 == 0]; U = [h for h in H if h['rep'] % 2]
    e1 = lambda S: ' '.join(f"{100 * np.mean([(s.res(h, h['p']) ** 2).sum() for h in S if h['layer'] == l]):5.1f}" for l in range(1, 6))
    grid = np.array([(a, b) for a in np.geomspace(45, 1000, 80) for b in (5, 15, 40, 100, 250)])
    for i in range(n):
        q = add_tone(s, A, grid); j = q.argmax(); s.f, s.d, s.sh = np.append(s.f, grid[j, 0]), np.append(s.d, grid[j, 1]), np.append(s.sh, 1.); s.gains(A)
        if i % 3 == 2:
            for h in A: s.hit(h, 3)
            s.gains(A)
    while time.time() - t < 38:
        s.shared(A[::2] if n > 6 else A, 1)
        for h in A: s.hit(h, 4)
        s.gains(A)
    for h in U: s.hit(h, 10)
    print(f'{len(s.f)} tones | fitted {e1(A)} | unseen {e1(U)} | ({time.time() - t:.0f}s)'); o = np.argsort(s.f); print('   ' + ' '.join(f'{s.f[i]:.0f}/{8.686 * s.d[i]:.0f}' for i in o))
    pickle.dump((s, H), open(f'{kicks.OUT}/patch_{sys.argv[2]}.pkl', 'wb'))
