"""Step 2 for ANY kick: the ringing tones between 200 and 3200 Hz, on what the thump leaves over.  python ringany.py <thump file> <band 0-6> [one]   -> ../out/kicks/tones_<thump file>_<band>.pkl
Tones are shared by all hits (pitch, fade, bending or not). They build up while the beater pushes. One shared ring that changes gently with force, plus each hit's own departure.
Found on every second repeat, judged on the others. With 'one' the file holds a single hit and there is nothing to judge on."""
import os, sys, pickle, time, numpy as np, core, kicks, noise as nz, engine as E, onepatch, stray
from scipy.optimize import least_squares
from ring_shared import powers
sys.modules['__main__'].Line = onepatch.Line; SR = 44100; LP = 300.; T0 = .003          # the last band is the quiet low tail behind the thump, from 20 ms on
BANDS = [(200, 330, 2205, .22, 16), (310, 520, 2205, .2, 20), (490, 800, 4410, .16, 22), (770, 1250, 4410, .12, 26), (1200, 2000, 8820, .09, 28), (1900, 3200, 8820, .07, 30), (28, 225, 2205, .4, 12)]; CUT = [215, 318, 510, 785, 1225, 1950, 3150]
def data(s, H, name, lo, hi, R, dur):
    T0 = .02 if lo < 100 else .003; P = {(h['layer'], h['rep']): h['p'] for h in H}; D = SR // R; o = []; LV = sorted({h['layer'] for h in H}); bad = stray.known(name)
    for h in nz.real(LV, name):
        if (h['layer'], h['rep']) not in P or (h['layer'], h['rep']) in bad: continue
        p = P[h['layer'], h['rep']]; n = len(h['x']); x = core.bp(h['x'] - nz.tones(s, p, n), SR, lo * .92, hi * 1.08, 4); c = nz.LEAD + p[0] / 1e3; i0 = int((c + T0) * SR); y = x[i0:i0 + int(dur * SR):D]; _, Pf = nz.cols(s, p, n); ph = np.cumsum(Pf - 1) / SR; F, _ = E.pulse(n, SR, c, p[1] / 1e3); up = np.cumsum(F) / SR
        o.append(dict(layer=h['layer'], rep=h['rep'], g=p[2], y=y, fl=np.sqrt((x[-4410:-200] ** 2).mean()), t=(i0 + D * np.arange(len(y))) / SR - c, ph=(ph - ph[int(c * SR)])[i0:i0 + int(dur * SR):D], up=up[i0:i0 + int(dur * SR):D], sh=0.))
    k = np.hanning(int(.012 * R) | 1); k /= k.sum()
    for l in LV:                                                                          # the quiet late ring is weighted up, hiss is ignored
        S = [h for h in o if h['layer'] == l]; e = np.sqrt(np.mean([np.convolve(np.pad(h['y'] ** 2, len(k) // 2, 'edge'), k, 'valid')[:len(S[0]['y'])] for h in S], 0)); fl = np.mean([h['fl'] for h in S])
        for h in S: h['W'] = np.where(e > 2.5 * fl, (e / e.max()) ** -.6, 0); h['W'] = h['W'] * np.convolve(h['W'] > 0, np.ones(9) / 9, 'same'); h['on'] = (h['W'] > 0).sum() > .015 * R; h['y'] = h['y'] * h['W']; h['e'] = np.linalg.norm(h['y']) + 1e-12; h['y'] = h['y'] / h['e']
    return [h for h in o if h['on']]
def basis(h, f, d, b): t = h['t'] + h['sh']; Z = np.exp((-np.asarray(d)[:, None] + 2j * np.pi * np.asarray(f)[:, None]) * t + 2j * np.pi * (np.asarray(b) * f)[:, None] * h['ph']) * (h['W'] * h['up']); return np.concatenate([Z.real, -Z.imag])
def amps(h, f, d, b, lam=1e-3): Q = basis(h, f, d, b); G = Q @ Q.T; c = np.linalg.solve(G + lam * np.diag(np.diag(G)), Q @ h['y']); return c, h['y'] - c @ Q
if __name__ == '__main__':
    t0 = time.time(); name, n = sys.argv[1], int(sys.argv[2]); one = len(sys.argv) > 3; s, H = pickle.load(open(f'{kicks.OUT}/thump_{name}.pkl', 'rb')); s.lp = getattr(s, 'lp', None) or LP; lo, hi, R, dur, kmax = BANDS[n]; X = data(s, H, name.split('_')[0] + '24', lo, hi, R, dur); A = [h for h in X if one or h['rep'] % 2 == 0]; U = [h for h in X if not any(h is q for q in A)]
    if one: kmax = max(6, kmax * 2 // 3) if not (lo < 100 and os.environ.get('LOWTONES')) else int(os.environ['LOWTONES'])          # LOWTONES=24 in the environment: more tones for the low ring (experiment, off by default). No bending tones here: one single hit can't tell which ones bend, unless the bend is a big one with its own fall time
    slow = 1.5 / dur          # no tone may ring much longer than the stretch it was measured on: such tones were hiss, and rang on as a ping
    T = A[::max(1, len(A) // 9)]; F, Dm, Bn = [q.ravel() for q in np.meshgrid(np.arange(np.log(lo), np.log(hi), .006 if lo > 100 else .02), np.array([60, 120, 220, 400, 700, 1200]) * (.4 if lo < 100 else 1.) / 8.686, [0.] if one and not s.fall else [0., 1.], indexing='ij')]; F = np.exp(F); Dm = np.maximum(Dm, slow * 1.02); f, d, b = np.zeros(0), np.zeros(0), np.zeros(0); log = []; pre = []
    for h in T: Q = basis(h, F, Dm, Bn); a, z = Q[:len(F)], Q[len(F):]; pre.append((a, z, (a ** 2).sum(1), (z ** 2).sum(1), (a * z).sum(1)))
    err = lambda S: 100 * np.mean([(amps(h, f, d, b)[1] ** 2).sum() for h in S]) if S else np.nan
    while len(f) < kmax and time.time() - t0 < 30:
        q = 0
        for h, (a, z, rr, ii, ri) in zip(T, pre): r = amps(h, f, d, b)[1] if len(f) else h['y']; u, w = a @ r, z @ r; q = q + (ii * u ** 2 - 2 * ri * u * w + rr * w ** 2) / (rr * ii - ri ** 2 + 1e-9)
        for z in f: q = np.where(np.abs(F / z - 1) < .01, 0, q)
        j = q.argmax(); f, d, b = np.append(f, F[j]), np.append(d, Dm[j]), np.append(b, Bn[j]); K = len(f)
        r = least_squares(lambda x: np.concatenate([amps(h, np.exp(x[:K]), np.exp(x[K:]), b)[1] for h in T]), np.r_[np.log(f), np.log(d)], x_scale=np.r_[np.full(K, .01), np.full(K, .3)], diff_step=1e-5, max_nfev=3, bounds=(np.r_[np.full(K, np.log(lo * .85)), np.full(K, np.log(slow))], np.r_[np.full(K, np.log(hi * 1.15)), np.full(K, 5.4)])); f, d = np.exp(r.x[:K]), np.exp(r.x[K:]); log.append((err(A), err(U)))
    o = np.argsort(f); f, d, b = f[o], d[o], b[o]; K = len(f); g = np.array([h['g'] for h in X]); raw = np.array([core.db((h['e'] / np.linalg.norm(h['W'])) ** 2) for h in X]); kap = np.polyfit(g + 22, raw, 1)[0] if not one else 1.
    for h in X: h['a'] = 10 ** (kap * (h['g'] + 22) / 20); h['u'] = powers(h['g'])
    def shared(S, lam=3e-3):
        G = 0; v = 0
        for h in S: M = np.concatenate([w * basis(h, f, d, b) for w in h['u']]) * h['a'] / h['e']; G = G + M @ M.T; v = v + M @ h['y']
        D = np.diag(G)[:2 * K]; z = np.r_[D, 3 * D, 3 * D] if not one else np.r_[D, 1e9 * D, 1e9 * D]; return np.linalg.solve(G + lam * np.diag(z), v).reshape(3, 2 * K)
    def rest(h, c, dev=0): return h['y'] - (h['u'] @ c + dev) @ basis(h, f, d, b) * h['a'] / h['e']
    def shift(S, c):                                                                       # start times as fine as this band needs them
        for h in S:
            k0 = h['sh']; e = []
            for k in np.linspace(-.25, .25, 21) / 1e3: h['sh'] = k0 + k; e.append((rest(h, c) ** 2).sum())
            h['sh'] = k0 + np.linspace(-.25, .25, 21)[int(np.argmin(e))] / 1e3
    whole = next(h['x'] for h in nz.real((X[0]['layer'],), name.split('_')[0] + '24') if h['rep'] == X[0]['rep']) if one else None
    while one and K > 1:                  # no tone may be more than 30 times louder than the sound it was measured on: such tones fade away before they matter, or cancel each other out, and explode elsewhere
        h = X[0]; z = (h['u'] @ shared(X)).reshape(2, K) * h['a']; z = np.hypot(*z); j = z.argmax(); i = h['W'] > 0
        big = z / (30 * np.abs(h['y'][i] / h['W'][i] * h['e']).max())
        if lo < 100: big = np.maximum(big, [a / (2 * np.abs(core.bp(whole, SR, .75 * q, 1.33 * q, 2)[400:400 + int(.03 * SR)]).max()) for a, q in zip(z, f)])          # the low tail is measured from 20 ms on: at the start it may not be louder than the sample itself is there
        j = big.argmax()
        if big[j] <= 1: break
        print(f'   dropped {f[j]:.0f} Hz, fade {8.686 * d[j]:.0f} dB/s: size {z[j]:.3g}'); f, d, b = [np.delete(q, j) for q in (f, d, b)]; K -= 1
    c = shared(A); e0 = 100 * np.mean([(rest(h, c) ** 2).sum() for h in U]) if U else np.nan
    if not one:
        for _ in range(3): shift(A, c); c = shared(A)
        shift(U, c)
    e1 = 100 * np.mean([(rest(h, c) ** 2).sum() for h in U]) if U else np.nan; c = shared(X); dev = {}
    for h in X:
        M = basis(h, f, d, b) * h['a'] / h['e']; G = M @ M.T; z = np.linalg.solve(G + .05 * np.diag(np.diag(G)), M @ rest(h, c)) if not one else np.zeros(2 * K); dev[h['layer'], h['rep']] = z[:K] + 1j * z[K:]; h['z'] = z
    print(f'{name} {lo}-{hi} Hz, {K} tones, {int(b.sum())} bend, {len(X)} hits | level grows {kap:.2f} dB per dB of force | left over with free sizes, fitted {log[-1][0]:.0f} unseen {log[-1][1]:.0f} | one shared ring on unseen hits {e0:.0f}, starts lined up {e1:.0f} (moved ±{1e3 * np.std([h["sh"] for h in X]):.2f} ms) | with own departures {100 * np.mean([(rest(h, c, h["z"]) ** 2).sum() for h in X]):.0f} % ({time.time() - t0:.0f}s)\n   ' + ' '.join(f'{f[i]:.0f}/{8.686 * d[i]:.0f}{"*" if b[i] else ""}' for i in range(K)))
    pickle.dump(dict(f=f, d=d, b=b, c=c[:, :K] + 1j * c[:, K:], kap=kap, dev=dev, sh={(h['layer'], h['rep']): h['sh'] for h in X}), open(f'{kicks.OUT}/tones_{name}_{n}.pkl', 'wb'))
