"""The noisy part and the natural variation.  python noise.py <one_...pkl name> <training strengths> <out>
Noise: 10 bands. Each band's energy is fed by the push (squared) and fades at two speeds; its level is a straight line against force.
Variation: how each real hit departs from the patch (contact time, tone levels, band levels), kept as a few linked patterns."""
import sys, pickle, time, numpy as np, core, kicks, engine as E, repeatable as rp
from scipy.optimize import least_squares
from onepatch import Line; from patch import Patch                       # needed to open saved patches
sys.modules["__main__"].Line = Line; sys.modules["__main__"].Patch = Patch
from scipy.signal import butter, sosfiltfilt
SR = 44100; LOW = butter(3, 1300, fs=SR, output='sos'); LEAD = 400 / SR; NB = [(200, 400), (400, 700), (700, 1200), (1200, 2000), (2000, 3000), (3000, 4200), (4200, 5800), (5800, 8000), (8000, 11000), (11000, 16000)]; HOP = 22; DT = HOP / SR; NE = 1400          # length of the noise envelopes (0.7 s)
T = np.array([0, 1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 22, 30, 40, 55, 75, 100, 140, 200]) / 1e3
_X = np.arange(0, 60, .02); _T = (np.arange(4000) + .5) / 4000; _S = np.sin(np.pi * _T) ** 1.5; _S /= _S.sum(); SLOPE = np.maximum.accumulate(np.abs(np.array([(_S * np.exp(-2j * np.pi * x * _T)).sum() for x in _X]))[::-1])[::-1]          # how much of a tone a push of a given length excites (frequency x contact time), without the push's blind spots
def steady(s, p, Z, n, sr, lead):
    """For a drum known from ONE hit. The push has blind spots, at frequencies that depend on the contact time. A tone that sat near one got a big size to make up for it, and shot up on softer hits, whose contact is longer (a tom-like ring near 200 Hz).
    A smaller pitch bend moves a tone out of a blind spot just the same. So the part of the thump above the push's main range (frequency x contact time over about 1) stays exactly the recorded one while the beater is on the skin, turned down along the push's overall slope.
    After that its pitch glides as much as the softer hit's does. The low tones get the real, longer contact."""
    w0, g0, B0 = s.steady; m = np.clip((s.f * max(p[1], w0) / 1e3 - 1.) / .3, 0, 1)
    if (p[1] == w0 and p[2] == g0) or not (m > 0).any(): return Z
    c = lead + p[0] / 1e3; F, _ = E.pulse(n, sr, c, w0 / 1e3); run = lambda g, B: E.body(F, sr, s.f, s.d, 10 ** (g / 20), B, s.m, 1, s.sh, getattr(s, 'fall', 0.)); Y, P0 = run(g0, B0); P1 = run(p[2], s.B)[1]; d = np.cumsum((P1 - P0) * (np.arange(n) / sr > c + w0 / 1e3)) / sr
    q = np.interp(s.f * p[1] / 1e3, _X, SLOPE) / np.interp(s.f * w0 / 1e3, _X, SLOPE); return (1 - m)[:, None] * Z + (m * q)[:, None] * Y * np.exp(2j * np.pi * (s.f * s.sh)[:, None] * d)
def cols(s, p, n, sr=SR, lead=LEAD):
    t0, w, g = p; F, D = E.pulse(n, sr, lead + t0 / 1e3, w / 1e3); a = 10 ** (g / 20); Z, P = E.body(F, sr, s.f, s.d, a, s.B, s.m, 1, s.sh, getattr(s, 'fall', 0.)); Z = steady(s, p, Z, n, sr, lead) if getattr(s, 'steady', None) else Z
    F, D = [sosfiltfilt(LOW, q) for q in (F, D)]                                  # the push was fitted up to 1 kHz: no treble from its corners
    return a * np.concatenate([Z.real, Z.imag, [F / 300, D / 3e5]]), P
def tones(s, p, n, dc=0., raw=False, **k):          # raw: before the clipper (samples recorded too hot, overdrive.py)
    A, _ = cols(s, p, n, **k); y = (s.c[0] + s.u(p) * s.c[1] + dc) @ A; lp = getattr(s, 'lp', None); y = sosfiltfilt(butter(3, lp, fs=SR, output='sos'), y) if lp else y; return y if raw or not getattr(s, 'clip', 0) else np.clip(y, -s.clip, s.clip)          # lp: the thump only answers for what is below this
def env(x): o = []; [o.append((lambda y: y[:len(y) // HOP * HOP].reshape(-1, HOP).mean(1))(core.bp(x, SR, lo, hi, 4) ** 2)) for lo, hi in NB]; return np.array(o)
def slots(e, c0): c = c0 / DT; return np.array([e[..., int(c + a / DT):max(int(c + a / DT) + 1, int(c + b / DT))].mean(-1) for a, b in zip(T[:-1], T[1:])]).T
def shape(w, r1, r2, mix, n=NE):
    """Band energy over time after contact: push squared -> two fades. w in s, rates in 1/s."""
    t = np.arange(n) * DT; F = np.where(t < w, np.sin(np.pi * np.clip(t / w, 0, 1)) ** 3, 0); F /= F.sum(); k = np.exp(-r1 * t) + mix * np.exp(-r2 * t); m = int(.03 / DT); return np.convolve(F[:m], k)[:n]
TICK = np.exp(-np.arange(NE) * DT / .0007)                                     # the beater's surface touching first
def early(e): return core.db((e * np.diff(T))[..., T[:-1] < .06].sum(-1))                     # energy of the first 60 ms, dB
KNEE = (-31, -25, -19)
def curve(q, g): return sum(k * max(g - a, 0) for k, a in zip(q[8:11], KNEE)) if len(q) > 10 else q[8] * np.clip(g + 22, -21, 6) ** 2 if len(q) > 8 else 0.        # optional bends on top of the straight line (9 numbers: first try's curve)
def band(q, g, w): return 10 ** ((q[0] + curve(q, g) + q[1] * (g + 22)) / 10) * shape(w, np.exp(q[2]), np.exp(q[3] + q[5] * (g + 22) / 10), 10 ** ((q[4] + (q[11] * max(g + 22, -12) if len(q) > 11 else 0)) / 10)) + 10 ** ((q[6] + curve(q, g) + q[7] * (g + 22)) / 10) * TICK
def knock(x, c): y = core.bp(x, SR, 400, 1100, 3) ** 2; i = int(c * SR); return core.db(np.array([y[i:i + int(.012 * SR)].mean(), y[i + int(.012 * SR):i + int(.05 * SR)].mean()]))
def real(layers=(1, 2, 3, 4, 5), name='anechoic'):
    R = []
    for l in layers:
        X, sr = rp.hits(name, l, int(.6 * SR)); X, _ = rp.lineup(X, sr); R += [dict(layer=l, rep=i, x=x) for i, x in enumerate(X)]
    return R
if __name__ == '__main__':
    t0 = time.time(); s, H = pickle.load(open(f'{kicks.OUT}/one_{sys.argv[1]}.pkl', 'rb')); tr = [int(c) for c in sys.argv[2]]; X = real(); P = {(h['layer'], h['rep']): h['p'] for h in H}
    for h in X:
        h['p'] = P[h['layer'], h['rep']]; A, _ = cols(s, h['p'], len(h['x'])); y = (s.c[0] + s.u(h['p']) * s.c[1]) @ A; r = h['x'] - y; Q = core.bp(A[:, ::10], SR / 10, 25, 1000, 2); q = core.bp(r, SR, 25, 1000, 2)[::10]; G = Q @ Q.T
        h['dc'] = np.linalg.solve(G + 3e-3 * np.trace(G) / len(G) * np.eye(len(G)), Q @ q); h['r'] = r - h['dc'] @ A; h['knock'] = knock(h['x'], LEAD + h['p'][0] / 1e3)
        e = env(h['r']); e[1:] = env(r)[1:]; h['bg'] = e[:, -200:].mean(1); h['S'] = slots(e, LEAD + h['p'][0] / 1e3)
    fit = []; tr_ = [h for h in X if h['layer'] in tr and h['rep'] % 2 == 0]
    for b in range(len(NB)):
        D = []
        for l in tr: S = [h for h in tr_ if h['layer'] == l]; D.append((np.median([h['p'][2] for h in S]), np.median([h['p'][1] for h in S]) / 1e3, np.mean([h['S'][b] for h in S], 0), np.mean([h['bg'][b] for h in S])))
        def res(q):
            o = [];
            for g, w, S, bg in D: m = slots(band(q, g, w), 0) + bg; o.append((core.db(m) - core.db(S)) * (S > 1.6 * bg))
            return np.concatenate(o + [[.3 * q[5], .3 * (q[7] - q[1])]])
        c = [least_squares(res, [-35, sl, np.log(r1), np.log(r2), -12, 0., -52, sl], x_scale=[3, .3, .5, .5, 4, .2, 3, .3], loss='soft_l1', f_scale=3, max_nfev=60, bounds=([-120, 0, np.log(60), np.log(8), -45, -1, -120, 0], [20, 6, np.log(2500), np.log(300), 3, 1, 0, 6])) for sl in (2.,) for r1, r2 in ((400, 40), (150, 25))]; q = min(c, key=lambda v: v.cost).x; fit.append(q); e = res(q)[:-2]
        print(f'{NB[b][0]:6d}-{NB[b][1]:<6d} gains {q[1]:.2f} dB per dB of force, tick {q[6]:.0f} dB, fades {8.686 / 2 * np.exp(q[2]):.0f} then {8.686 / 2 * np.exp(q[3]):.0f} dB/s, typical miss {np.sqrt((e[e != 0] ** 2).mean()):.1f} dB')
    s.noise = np.array(fit)
    # departures of every hit from the patch
    V = []
    for h in X:
        g, w = h['p'][2], h['p'][1] / 1e3; o = []
        for b in range(len(NB)): m = slots(band(s.noise[b], g, w), 0) + h['bg'][b]; k = (h['S'][b] > 2 * h['bg'][b]) & (T[:-1] < .06); o.append(np.average(core.db(h['S'][b][k]) - core.db(m[k])) if k.sum() > 2 else np.nan)
        h['nb'] = np.array(o)
    for l in range(1, 6): Q = [h['nb'] for h in X if h['layer'] == l]; print(f'  strength {l}{"" if l in tr else " (left out)"}: band level against the patch, dB: ' + ' '.join(f'{v:+5.1f}' for v in np.nanmean(Q, 0)) + '   spread: ' + ' '.join(f'{v:4.1f}' for v in np.nanstd(Q, 0)))
    # how much of the leftover is the same every time (the drum's own fixed texture)?
    rep = []
    for b, (lo, hi) in enumerate(NB):
        v = []
        for l in (3, 4, 5):
            Y = np.array([core.bp(h['r'], SR, lo, hi, 2)[int(LEAD * SR):int((LEAD + .06) * SR)] for h in X if h['layer'] == l]); Y /= np.linalg.norm(Y, axis=1)[:, None]; C = Y @ Y.T; v.append((C.sum() - len(C)) / (len(C) * (len(C) - 1)))
        rep.append(max(0, np.mean(v)))
    s.fixed = np.array(rep); print('  same every time, share by band: ' + ' '.join(f'{100 * v:.0f}%' for v in rep)); s.bg = np.mean([h['bg'] for h in X], 0)
    Q = []
    for p, l, r in kicks.SETS['anechoic']():                                          # background hiss: the last 0.1 s of the soft files, long after the ring
        if l <= 2: x, _ = core.load(p); Q.append(np.abs(np.fft.rfft((x[-4410:] - x[-4410:].mean()) * np.hanning(4410))) ** 2)
    s.hiss = np.sqrt(np.median(Q, 0) / .7 / (np.hanning(4410) ** 2).sum())
    pickle.dump((s, [{k: h[k] for k in ('layer', 'rep', 'p', 'dc', 'nb', 'bg', 'knock')} for h in X]), open(f'{kicks.OUT}/full_{sys.argv[3]}.pkl', 'wb')); print(f'  ({time.time() - t0:.0f}s)')
