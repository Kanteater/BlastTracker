"""One-hit copy of a sample that went through a clipper and a low sample rate: thump, ring AND hiss go through that chain together, as they did in the sample.   (after overdrive.py)
python hot.py lift <name> [round]                   -> ../out/one/<name>u.wav: the sample with its flat tops filled in by the model, for ringany.py <name>u_one 0..6 one (round 2 and up: with the ring found so far)
python hot.py learn <name> <open|muffled> <rate Hz> <bits>   -> ../out/kicks/hot_<name>_<kind>.pkl (each setting has its own bend rule, so each learns the hard hit itself): the hiss, adjusted until the OUTPUT of the chain matches the sample per band and moment
python hot.py set <name> <open|muffled>             -> ../out/kicks/any_<name>_hot_<kind>.pkl, playable at every strength"""
import os, sys, time, pickle, numpy as np, soundfile as sf, core, kicks, noise as nz, render as rd, anykick as ak, kick2 as k2, onepatch
sys.modules['__main__'].Line = onepatch.Line; SR = nz.SR; ONE = os.path.join(kicks.HERE, '..', 'out', 'one'); N = int(.45 * SR); M = N // nz.HOP
def start(name):
    """The thump, and the sample moved so that contact is at the usual place."""
    s, H = pickle.load(open(f'{kicks.OUT}/thump_{name}_one.pkl', 'rb')); p = H[0]['p'].copy(); x = nz.real((1,), name + '24')[0]['x']; k = int(round(p[0] * SR / 1e3)); x = np.r_[x[k:], np.zeros(k)][:N]; p[0] = 0.; return s, p, x
def pinned(x, top): m = np.abs(x) > .955 * top; return np.convolve(m, np.ones(5), 'same') > 0
def ring_of(name, s, p): r = ak.Ring(name + 'u_one'); _, P = nz.cols(s, p, N); return r, r.wave(r.size(-17., 0.), p, P, N)
def judge(x, u, m, top):
    """Free moments: how much of the sample below 1 kHz the model misses. Pinned moments: does the model really push past the limit there?"""
    e = core.bp(np.clip(u, -top, top) - x, SR, 25, 1000, 2); w = np.zeros(N, bool); w[int(.003 * SR) + 400:int(.2 * SR)] = True; f = w & ~m; g = w & m; print(f'  model so far: misses {100 * (e[f] ** 2).sum() / (core.bp(x, SR, 25, 1000, 2)[f] ** 2).sum():.1f}% where the wave is free; past the limit in {100 * (np.sign(x[g]) * u[g] > .9 * top).mean():.0f}% of the pinned moments')
def polish(s, r, p, x, lam=2e-3, rounds=12, tail=.01, early=(.5, .8)):
    """All tone sizes at once (thump and ring), straight against the sample: equal to it where the wave is free, at least up to the limit where it is pinned."""
    A0, P = nz.cols(s, p, N); lp = nz.sosfiltfilt(nz.butter(3, s.lp, fs=SR, output='sos'), A0); K = len(r.f); Z = []
    for q in (1., 1j):
        for k in range(K): e = np.zeros(K, complex); e[k] = q; Z.append(r.wave((e, 0 * e), p, P, N))
    A = np.concatenate([lp, Z]); a = r.size(-17., 0.)[0]; c0 = np.r_[s.c[0], a.real, a.imag]; m = pinned(x, s.clip); w = np.interp(np.arange(N) / SR - nz.LEAD, [0, .002, .012, .02, .3, .32], [0, early[0], early[1], 1, 1, 0]); e = np.sqrt(np.convolve(x ** 2, np.hanning(1764) / 882, 'same')); w = w / (e + .02 * e.max()) ** .5
    D = lambda y: np.diff(y, prepend=0, axis=-1) * SR / (2 * np.pi * 250); lo = lambda y: nz.sosfiltfilt(nz.butter(4, 3300, fs=SR, output='sos'), y); B = np.concatenate([A, D(A)], 1).T; y = np.r_[x, D(lo(np.where(m, c0 @ A, x)))]; c = c0.copy()
    t1 = np.nonzero(m)[0][-1] + int(.004 * SR) if m.any() else 400; G2 = 0.; v2 = 0.                       # behind the last flat top nothing is hidden: there every narrow range counts the same, however quiet
    for a, b in ((110, 200), (200, 290), (290, 440), (440, 700), (700, 1100), (1100, 2000)):
        F = lambda z: core.bp(z, SR, a, b, 2)[..., t1:int(.3 * SR)]; X = F(x); g = 1 / (np.sqrt(np.convolve(X ** 2, np.hanning(1323) / 661, 'same')) + 1e-4); Y = (F(A) * g)[:, ::4]; G2 = G2 + Y @ Y.T; v2 = v2 + Y @ (X * g)[::4]
    for i in range(rounds):
        u = c @ A; push = m & (np.sign(x) * u < s.clip); W = np.r_[w * (~m | push), .6 * w * (np.convolve(m, np.ones(31), 'same') < .5)]; y[:N] = np.where(m, np.sign(x) * s.clip * 1.02, x); Q = B * W[:, None]; G = Q.T @ Q + tail * G2; c = np.linalg.solve(G + lam * np.diag(np.diag(G) + 1e-3 * np.diag(G).mean()), Q.T @ (y * W) + tail * v2 + lam * (np.diag(G) + 1e-3 * np.diag(G).mean()) * c0)
    n = len(A0); s.c = np.array([c[:n], 0 * c[:n]]); v = c[n:n + K] + 1j * c[n + K:]; from ring_shared import powers
    r.c = np.zeros_like(r.c); r.c[0] = v / (powers(-17.)[0] * 10 ** (r.kap * 5 / 20)); return c @ A
WIDE = lambda t: .0010 + .13 * np.maximum(t, 0); TM = (np.arange(M) + .5) * nz.DT - nz.LEAD; K = np.exp(-.5 * ((TM[:, None] - TM) / WIDE(TM)[:, None]) ** 2); K /= K.sum(1, keepdims=True); smooth = lambda e: e @ K.T
def learn(name, kind, rate, bits, rounds=14, n=8):
    t0 = time.time(); rate, bits = float(rate), int(bits); s, p, x = start(name); ak.swap_curve(s, ak.borrow(kind)['curve'], p[1]); r, q = ring_of(name, s, p); judge(x, nz.tones(s, p, N, raw=True) + q, pinned(x, s.clip), s.clip); low = polish(s, r, p, x); low = nz.tones(s, p, N, raw=True) + r.wave(r.size(-17., 0.), p, nz.cols(s, p, N)[1], N); judge(x, low, pinned(x, s.clip), s.clip); s.lofi = (rate, bits); s.ring = r; s.hiss = ak.hiss_of(name + '24'); X = smooth(nz.env(x)[:, :M]); hush = X[:, -120:].mean(1)[:, None]
    free = ~pinned(x, s.clip); w = free[:M * nz.HOP].reshape(M, nz.HOP).mean(1); e = nz.env(x - low)[:, :M]; C = core.db(np.maximum((e * w) @ K.T / np.maximum(w @ K.T, .02), 1e-12)); C = np.minimum(C, core.db(X) + 14); dead = np.array([lo > rate / 2 for lo, hi in nz.NB]); deep = np.array([hi <= 700 for lo, hi in nz.NB]); t = np.arange(N) / SR - nz.LEAD; late = TM > (np.nonzero(~free)[0][-1] / SR - nz.LEAD + .045 if (~free).any() else .1); aim = core.db(X) - 3. * deep[:, None]          # below 700 Hz the many tones work alone at first (a broad hiss band there would cover the sample's dip and rise), a little hiss joins them late in the fade
    shut = dead[:, None] | (deep[:, None] & ~late); C[shut] = -120.
    def out(C, seed): F = rd.bands(np.random.default_rng(seed).standard_normal(N)); return ak.lofi(low + sum(f * np.sqrt(np.interp(t, TM, 10 ** (c / 10))) for f, c in zip(F, C)), s.clip, *s.lofi)
    for i in range(rounds):
        E = np.mean([smooth(nz.env(out(C, 100 * i + j))[:, :M]) for j in range(n)], 0); d = aim - core.db(E); loud = (X > 1.5 * hush) & (TM > -.002); step = np.clip(d, -6, 6) * (.8 if i < rounds - 4 else .45); C = np.where(loud, np.clip(C + step, -110, core.db(X.max()) + 6), C); C[shut] = -120.
        if i in (0, 4, rounds - 1): print(f'  round {i + 1}: hiss bands off by, dB: ' + ' '.join(f'{np.sqrt((d[b][loud[b]] ** 2).mean()):.1f}' if loud[b].any() else '-' for b in range(len(C))) + f' ({time.time() - t0:.0f}s)', flush=True)
    end = np.array([np.nonzero(l)[0][-1] if l.any() else 0 for l in loud]);
    for b in range(len(C)): C[b, end[b]:] = C[b, end[b]] - 250 * (TM[end[b]:] - TM[end[b]]); C[b, TM < -.002] = -120.
    s.C = np.array([np.interp(ak.TAU, TM, c) for c in C]); pickle.dump((s, r, p), open(f'{kicks.OUT}/hot_{name}_{kind}.pkl', 'wb'))
def setting(name, kind, wobble=1.):
    """Same steps as anykick.one, but the levels at full strength are the copy's own: that hit is already matched."""
    t0 = time.time(); s, r, p = pickle.load(open(f'{kicks.OUT}/hot_{name}_{kind}.pkl', 'rb')); b = ak.borrow(kind); s.rule = np.array(b['rule']) * p[1] / b['w17'];
    r.mark = b['mark']; r.wait = (.008, .03); r.mix = np.sqrt(b['rho'] ** 2 / (1 + b['rho'] ** 2)) * wobble; w, V = np.linalg.eigh(np.exp(-.5 * ((r.f[:, None] - r.f) / 80.) ** 2)); r.pat = np.sqrt(np.maximum(w, 0))[:, None] * V.T; s.ring = r
    rng = np.random.default_rng(8); k = len(s.f); D = []; c = s.c[0]
    for o in b['off']:
        d = np.interp(np.log(s.f), ak.MID[:4], np.nan_to_num(o[:4])); ph = np.interp(np.log(s.f), ak.MID[:4], rng.standard_normal(4) * np.nanstd(b['off'][:, :4], 0) * .115); z = (c[:k] - 1j * c[k:2 * k]) * 10 ** (d / 20) * np.exp(1j * ph); D.append(np.r_[z.real, -z.imag, c[2 * k:] * 10 ** (np.nan_to_num(o[1]) / 20)] - c)
    v = ak.Wobble(np.array(D) * wobble, b['off'][:, 3:] * wobble, b['marks'], b['sd']); G = np.r_[np.linspace(-38, -19, 8), -17.]; s.course = ak.Course([-17.], s.C[None], G, np.zeros((len(G), len(s.C)))); s.eq = ak.Eq(G); v.band = 0.
    own = core.db(np.mean([10 ** (ak.parts(ak.hit(s, v, -17., np.random.default_rng(q), 0., .25), nz.LEAD) / 10) for q in range(12)], 0)); want = own + ak.trend(ak.change(b, 'M', G)); want = np.maximum(want, want.max((1, 2), keepdims=True) - 75)
    for i in range(6):
        rng = np.random.default_rng(100 + i); e = np.array([core.db(np.mean([10 ** (ak.parts(ak.hit(s, v, g, rng, 1., .25), nz.LEAD) / 10) for _ in range(5)], 0)) for g in G[:-1]]) - want[:-1]; s.eq.t[:-1] = np.clip(s.eq.t[:-1] - (.9 if i < 4 else .6) * np.where(np.isfinite(e), e, 0.), -40, 15)          # the hard hit itself stays as learned
    v.band = .7; near = want[:-1] > want[:-1].max((1, 2), keepdims=True) - 45; print(f'{kind}: softer hits off what the setting asks for, dB by strength: ' + ' '.join(f'{np.sqrt((q[m] ** 2).mean()):.1f}' for q, m in zip(e, near)) + f' ({time.time() - t0:.0f}s)'); pickle.dump((s, v, dict(name=name + '24', G=G, want=None, hit=(1, 0), kind=kind)), open(f'{kicks.OUT}/any_{name}_hot_{kind}.pkl', 'wb'))
if __name__ == '__main__':
    do, name = sys.argv[1:3]
    if do == 'judge': s, p, x = start(name); judge(x, nz.tones(s, p, N, raw=True) + ring_of(name, s, p)[1], pinned(x, s.clip), s.clip)
    elif do == 'lift':
        s, p, x = start(name); raw = nz.tones(s, p, N, raw=True); u = raw + (ring_of(name, s, p)[1] if len(sys.argv) > 3 else 0.); m = pinned(x, s.clip); judge(x, u, m, s.clip); y = np.where(m, u, x); y[-2000:] = x[-2000:]; f = f'{ONE}/{name}u.wav'; sf.write(f, np.r_[y[nz.LEAD.__mul__(SR).__int__():], np.random.default_rng(2).standard_normal(SR // 2) * 5e-4], SR, 'FLOAT'); z = nz.real((1,), name + 'u24')[0]['x'][:N]; k = min(range(-300, 301), key=lambda k: ((np.roll(z, k) - y)[600:9000] ** 2).sum()); p[0] = -k / SR * 1e3; s.clip = 0; pickle.dump((s, [dict(layer=1, rep=0, p=p)]), open(f'{kicks.OUT}/thump_{name}u_one.pkl', 'wb')); print(f'flat for {100 * m[400:3800].mean():.0f}% of the first 77 ms, filled in; moved {1e3 * k / SR:.2f} ms; peak {np.abs(y).max() / np.abs(x).max():.1f} x the sample')
    elif do == 'learn': learn(name, *sys.argv[3:6])
    else: setting(name, sys.argv[3])
