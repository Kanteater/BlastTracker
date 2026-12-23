"""The drum's many ringing tones (110-2000 Hz), found band by band. Each tone is shared by all hits (pitch, fade), its strength and phase are free in every hit.
Every candidate competes in two versions: fixed pitch, or bending along with the lowest tone.   python ring.py <band number>   -> ../out/kicks/ring_<n>.pkl
Found on even repeats of strengths 2-5, judged on odd ones. Starts 9 ms after contact. The quiet late ring is weighted up, so slow tones are not drowned by fast ones; anything near the hiss is ignored."""
import sys, pickle, time, numpy as np, core, kicks, noise as nz
from scipy.optimize import least_squares
from scipy.signal import resample_poly
BANDS = [(105, 200, 2205, .45, 16), (190, 330, 2205, .4, 24), (315, 520, 2205, .36, 26), (500, 800, 4410, .28, 26), (770, 1250, 4410, .22, 22), (1200, 2000, 8820, .16, 18)]; T0 = .009
def data(lo, hi, R, dur, layers=(2, 3, 4, 5)):
    s, H = pickle.load(open(f'{kicks.OUT}/full_line.pkl', 'rb')); P = {(h['layer'], h['rep']): h['p'] for h in H}; o = []; D = 44100 // R
    for h in nz.real(layers):
        p = P[h['layer'], h['rep']]; x = core.bp(h['x'], 44100, lo * .92, hi * 1.08, 4); c = nz.LEAD + p[0] / 1e3; i0 = int((c + T0) * 44100); y = x[i0:i0 + int(dur * 44100):D]; _, Pf = nz.cols(s, p, len(x)); ph = np.cumsum(Pf - 1) / 44100
        fl = np.sqrt((x[-4410:-200] ** 2).mean()); o.append(dict(layer=h['layer'], rep=h['rep'], g=p[2], y=y, fl=fl, t=(i0 + D * np.arange(len(y))) / 44100 - c, ph=ph[i0:i0 + int(dur * 44100):D][:len(y)] - ph[int(c * 44100)]))
    k = np.hanning(int(.03 * R) | 1); k /= k.sum()
    for l in layers:                                                                     # weight = 1 / loudness^0.7 at that moment, the same for all repeats of a strength
        S = [h for h in o if h['layer'] == l]; e = np.sqrt(np.mean([np.convolve(np.pad(h['y'] ** 2, len(k) // 2, 'edge'), k, 'valid')[:len(S[0]['y'])] for h in S], 0)); fl = np.mean([h['fl'] for h in S])
        for h in S: h['W'] = np.where(e > 2.5 * fl, (e / e[0]) ** -.85, 0); h['W'] *= np.convolve(h['W'] > 0, np.ones(9) / 9, 'same'); h['y'] = h['y'] * h['W']; h['e'] = np.linalg.norm(h['y']) + 1e-12; h['y'] = h['y'] / h['e']
    return o
def atoms(h, f, d, b): return np.exp((-np.asarray(d)[:, None] + 2j * np.pi * np.asarray(f)[:, None]) * h['t'] + 2j * np.pi * (np.asarray(b) * f)[:, None] * h['ph']).astype(np.complex64) * h['W'].astype(np.float32)
def basis(h, f, d, b): Z = atoms(h, f, d, b); return np.concatenate([Z.real, -Z.imag])
def amps(h, f, d, b, lam=1e-3): Q = basis(h, f, d, b).astype(float); G = Q @ Q.T; c = np.linalg.solve(G + lam * np.diag(np.diag(G)), Q @ h['y']); return c, h['y'] - c @ Q
if __name__ == '__main__':
    t0 = time.time(); n = int(sys.argv[1]); lo, hi, R, dur, kmax = BANDS[n]; X = data(lo, hi, R, dur); A = [h for h in X if h['rep'] % 2 == 0]; U = [h for h in X if h['rep'] % 2]
    F, Dm, Bn = [q.ravel() for q in np.meshgrid(np.arange(np.log(lo), np.log(hi), .0025), np.array([15, 30, 55, 90, 130, 180, 250, 340]) / 8.686, [0., 1.], indexing='ij')]; F = np.exp(F); f, d, b = np.zeros(0), np.zeros(0), np.zeros(0); log = []
    pre = []
    for h in A: Z = atoms(h, F, Dm, Bn); pre.append((Z, (Z.real ** 2).sum(1), (Z.imag ** 2).sum(1), (Z.real * Z.imag).sum(1)))
    err = lambda S: 100 * np.mean([(amps(h, f, d, b)[1] ** 2).sum() for h in S])
    while len(f) < kmax and time.time() - t0 < 45:
        q = 0
        for h, (Z, rr, ii, ri) in zip(A, pre): r = (amps(h, f, d, b)[1] if len(f) else h['y']).astype(np.complex64); v = Z @ r; u, w = v.real, v.imag; q = q + (ii * u ** 2 - 2 * ri * u * w + rr * w ** 2) / (rr * ii - ri ** 2 + 1e-9)
        for z in f: q = np.where(np.abs(F / z - 1) < .006, 0, q)
        j = q.argmax(); f, d, b = np.append(f, F[j]), np.append(d, Dm[j]), np.append(b, Bn[j]); K = len(f)
        S = A if K % 3 == 0 else A[::3]; r = least_squares(lambda x: np.concatenate([amps(h, np.exp(x[:K]), np.exp(x[K:]), b)[1] for h in S]), np.r_[np.log(f), np.log(d)], x_scale=np.r_[np.full(K, .003), np.full(K, .3)], diff_step=1e-5, max_nfev=2); f, d = np.exp(r.x[:K]), np.clip(np.exp(r.x[K:]), 1, 46); log.append((err(A), err(U)))
    flip = []                                                                            # would each tone rather bend, or stay fixed?  (unseen hits, error with the other choice minus error now)
    e0 = err(U)
    for k in range(len(f)): b2 = b.copy(); b2[k] = 1 - b2[k]; flip.append(100 * np.mean([(amps(h, f, d, b2)[1] ** 2).sum() for h in U]) - e0)
    o = np.argsort(f); print(f'{lo}-{hi} Hz, {len(f)} tones, left over on unseen hits by number of tones: ' + ' '.join(f'{v[1]:.0f}' for v in log) + f' % ({time.time() - t0:.0f}s)\n   Hz/fade (* = bends) [what the other choice would cost]: ' + '  '.join(f'{f[i]:.0f}/{8.686 * d[i]:.0f}{"*" if b[i] else ""} [{flip[i]:+.1f}]' for i in o), flush=True)
    X1 = data(lo, hi, R, dur, (1,)); sizes = {}
    for h in X + X1: c = amps(h, f[o], d[o], b[o], 1e-2)[0] * h['e']; sizes[h['layer'], h['rep']] = c[:len(f)] + 1j * c[len(f):]
    pickle.dump(dict(f=f[o], d=d[o], b=b[o], log=log, sizes=sizes), open(f'{kicks.OUT}/ring_{n}.pkl', 'wb'))
