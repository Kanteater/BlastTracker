"""Version 1 of the copy: thump (few bending tones + push) + ring (about 80 tones, each bending or not) + noise for the rest.   python kick2.py fit   -> ../out/kicks/kick2.pkl
Ring tones: one shared ring that changes gently with force, plus random departures learned from the real repeats, with the links between tones kept.
Order: ring.py 0..5, ring_shared.py 0..5, kick2.py fit"""
import sys, pickle, time, copy as cp, numpy as np, core, kicks, noise as nz, render as rd, ring as rg
from scipy.signal import resample_poly, butter, sosfiltfilt
from scipy.optimize import least_squares
from onepatch import Line
from ring_shared import powers
SR = 44100; LEAD = nz.LEAD; NAME = f'{kicks.OUT}/kick2.pkl'; CUT = [105, 180, 318, 510, 785, 1195, 2000]
class Ring:
    def __init__(r):
        q = [pickle.load(open(f'{kicks.OUT}/ring_{i}.pkl', 'rb')) for i in range(6)]; k = [(z['f'] >= CUT[i]) & (z['f'] < CUT[i + 1]) for i, z in enumerate(q)]; r.f, r.d, r.b = [np.concatenate([z[n][j] for z, j in zip(q, k)]) for n in ('f', 'd', 'b')]; r.c = np.concatenate([z['c'][:, j] for z, j in zip(q, k)], 1); r.kap = np.concatenate([np.full(j.sum(), z['kap']) for z, j in zip(q, k)]); r.dev = {h: np.concatenate([z['dev'][h][j] for z, j in zip(q, k)]) for h in q[0]['dev']}
    def size(r, g, dev): a = 10 ** (r.kap * (g + 22) / 20); return powers(g) @ r.c * a, dev * a
    def wave(r, A, p, P, n, sr=SR, bend=True):
        """A = (shared sizes, this hit's departures): complex size of every tone at first contact. The ring builds up while the push lasts;
        departures fade in from 8 to 38 ms, because real repeats start almost alike and drift apart later."""
        c = LEAD + p[0] / 1e3; t = np.arange(n) / sr - c; i = t >= 0; F, _ = rd.E.pulse(n, sr, c, p[1] / 1e3); up = np.cumsum(F)[i] / sr; ph = np.cumsum(P - 1) / sr; ph = (ph - ph[np.argmax(i)])[i] if bend else 0 * t[i]; y = np.zeros(n); late = np.sin(np.pi / 2 * np.clip((t[i] - .008) / .03, 0, 1)) ** 2
        for a in np.array_split(np.arange(len(r.f)), 8):
            Z = np.exp((-r.d[a, None] + 2j * np.pi * r.f[a, None]) * t[i] + 2j * np.pi * (r.b[a] * r.f[a])[:, None] * ph); y[i] += np.real(A[0][a] @ Z) + late * np.real(A[1][a] @ Z)
        y[i] *= up; return y
def low(x): y = resample_poly(np.concatenate([x[:int(.5 * SR)], np.zeros(4410)]), 1, 10)[:2205]; return sosfiltfilt(butter(3, [22, 1000], 'bandpass', fs=4410, output='sos'), y)
def rules(r, layers=(2, 3, 4, 5)):
    """Departures of the real repeats -> linked random patterns (within each strength, so the strength trend is not counted as variation)."""
    E = []
    for l in layers: q = np.array([v for h, v in r.dev.items() if h[0] == l]); E.append((q - q.mean(0)) * np.sqrt(len(q) / (len(q) - 1)))
    E = np.concatenate(E); U, D, V = np.linalg.svd(E / np.sqrt(len(E)), full_matrices=False); r.pat = D[:, None] * V
def draw(r, g, rng, vary=1.):
    q = rng if vary else np.random.default_rng(77); n = len(r.pat); return r.size(g, (vary or 1.) * ((q.standard_normal(n) + 1j * q.standard_normal(n)) / np.sqrt(2)) @ r.pat)          # vary 0 = one frozen hit
def levels(x, p): return nz.slots(nz.env(x), LEAD + p[0] / 1e3)
def fit_noise(s, r, X, layers=(2, 3, 4, 5)):
    """Noise = the energy the thump and the ring don't cover, per band and moment (never less than 3% of the real energy)."""
    rng = np.random.default_rng(3); D = {}
    for l in (1,) + tuple(layers):
        S = [h for h in X if h['layer'] == l]; g = np.median([h['p'][2] for h in S]); w = float(s.width(g)); p = (0., w, g); n = len(S[0]['x']); C, P = nz.cols(s, p, n); y = (s.c[0] + s.u(p) * s.c[1]) @ C; L = np.array([levels(h['x'], h['p']) for h in S]); real = L.mean(0); bg = np.mean([h['bg'] for h in S], 0); mod = np.mean([levels(y + r.wave(draw(r, g, rng), p, P, n), p) for _ in range(8)], 0)
        D[l] = (g, w / 1e3, np.maximum(real - bg[:, None] - mod, .03 * real) + bg[:, None], bg, mod / real); T_ = nz.T[:-1] < .06
        for h, q in zip(S, L): h['dev'] = np.array([nz.early(np.maximum(q[b] - bg[b], 1e-13)) - nz.early(np.maximum(real[b] - bg[b], 1e-13)) if (real[b] > 2 * bg[b])[T_].sum() > 5 else np.nan for b in range(len(nz.NB))])
    s.share = {l: v[4] for l, v in D.items()}; fit = []
    for b, (lo, hi) in enumerate(nz.NB):
        slow = np.log(60 if hi <= 2000 else 8)                                                         # where the ring does its job, noise may not linger
        def res(q): return np.concatenate([(core.db(nz.slots(nz.band(q, g, w), 0) + bg[b]) - core.db(S[b])) * (S[b] > 1.6 * bg[b]) * (1 if l > 1 else .5) for l, (g, w, S, bg, _) in D.items()] + [[.3 * q[5], .3 * (q[7] - q[1])]])
        c = [least_squares(res, [-38, 2., np.log(r1), max(np.log(r2), slow + .1), -12, 0., -52, 2.], x_scale=[3, .3, .5, .5, 4, .2, 3, .3], loss='soft_l1', f_scale=3, max_nfev=40, bounds=([-140, 0, np.log(60), slow, -45, -1, -140, 0], [20, 6, np.log(2500), np.log(300), 3, 1, 0, 6])) for r1, r2 in ((400, 40), (150, 25))]; fit.append(min(c, key=lambda v: v.cost).x)
    s.noise = np.array(fit)
    for l, (g, w, S, bg, _) in D.items():
        off = np.array([nz.early(np.maximum(S[b] - bg[b], 1e-13)) - nz.early(nz.slots(nz.band(s.noise[b], g, w), 0)) if (S[b] > 2 * bg[b])[T_].sum() > 5 else np.nan for b in range(len(nz.NB))])
        for h in X:
            if h['layer'] == l: h['nb'] = h['dev'] + off
    v = [[(lambda Y: (lambda C: (C.sum() - len(C)) / (len(C) * (len(C) - 1)))(Y @ Y.T))((lambda Y: Y / np.linalg.norm(Y, axis=1)[:, None])(np.array([core.bp(h['r'], SR, lo, hi, 2)[int(LEAD * SR):int((LEAD + .06) * SR)] for h in X if h['layer'] == l]))) for l in (3, 4, 5)] for lo, hi in nz.NB]; s.fixed = np.maximum(0, np.mean(v, 1))
_hit = rd.hit; RING = None
def hit(s, v, g, rng, vary=1., dur=.6, parts=False, bend=1., tex=0, ring=1., noise=1., split=False):
    """Same call as render.hit, with the ring added. ring / noise = volume of those parts."""
    y, z = _hit(s, v, g, rng, vary, dur, True, bend, tex); n = len(y); p = (0., float(s.width(g)), g); B = s.B; s.B = B * bend; _, P = nz.cols(s, p, n); s.B = B
    q = RING.wave(draw(RING, g, rng, vary), p, P, n, bend=bend > 0)
    return (y, q, z) if split else (y + ring * q, noise * z) if parts else y + ring * q + noise * z
def load(layers=(2, 3, 4, 5), tone=.65):
    """Opens the fitted kick and makes render, judge and the pages use this version."""
    global RING
    sys.modules['__main__'].Ring = Ring; s, RING, H = pickle.load(open(NAME, 'rb')); rd.hit = hit; v = rd.Var(s, H, layers); v.tone = tone; rd.tune(s, H, v, (1,) + tuple(layers)); return s, H, v
if __name__ == '__main__':
    t0 = time.time(); old, H = pickle.load(open(f'{kicks.OUT}/full_line.pkl', 'rb')); s, _ = pickle.load(open(f'{kicks.OUT}/one_line.pkl', 'rb')); r = Ring(); X = nz.real(); P = {(h['layer'], h['rep']): h['p'] for h in H}
    k = (s.f < 105) | (s.d > 150 / 8.686); s.f, s.d, s.sh = s.f[k], s.d[k], s.sh[k]; print(f'{k.sum()} thump tones kept, {len(r.f)} ring tones, {int(r.b.sum())} of them bend')
    for h in X: h['p'] = P[h['layer'], h['rep']]; h['A'] = r.size(h['p'][2], r.dev[h['layer'], h['rep']])
    import copy_tones as ct; A = [h for h in X if h['rep'] % 2 == 0]
    for it in range(2):
        for h in X: _, Pf = nz.cols(s, h['p'], len(h['x'])); h['ring'] = r.wave(h['A'], h['p'], Pf, len(h['x'])); h['y'] = low(h['x'] - h['ring']); h['rms'] = np.sqrt((ct.PRE(low(h['x'])) ** 2).sum())
        s.gains(A); t = time.time()
        while time.time() - t < 8: s.shared(A[::2], 1); s.gains(A)
        e = lambda S: ' '.join(f"{100 * np.mean([(s.res(h, h['p']) ** 2).sum() for h in S if h['layer'] == l]):5.1f}" for l in range(1, 6)); print(f'  whole low end (25-1000 Hz), left over %: fitted {e(A)} | unseen {e([h for h in X if h["rep"] % 2])} ({time.time() - t0:.0f}s)', flush=True)
    for h in X:
        n = len(h['x']); C, Pf = nz.cols(s, h['p'], n); y = (s.c[0] + s.u(h['p']) * s.c[1]) @ C; q = h['x'] - y - h['ring']
        Q = core.bp(C[:, ::10], SR / 10, 25, 300, 2); z = core.bp(q, SR, 25, 300, 2)[::10]; G = Q @ Q.T; h['dc'] = np.linalg.solve(G + 1e-2 * np.trace(G) / len(G) * np.eye(len(G)), Q @ z); h['r'] = q - h['dc'] @ C; h['bg'] = nz.env(h['x'])[:, -200:].mean(1); h['knock'] = nz.knock(h['x'], LEAD + h['p'][0] / 1e3)
    rules(r); fit_noise(s, r, X); s.bg = old.bg; s.hiss = old.hiss; o = lambda a: ' '.join(f'{v:.0f}' for v in a)
    print('noise fades dB/s ' + o(8.686 / 2 * np.exp(s.noise[:, 3])) + ' | noise same every time % ' + o(100 * s.fixed)); pickle.dump((s, r, [{k: h[k] for k in ('layer', 'rep', 'p', 'dc', 'nb', 'bg', 'knock', 'A')} for h in X]), open(NAME, 'wb')); print(f'({time.time() - t0:.0f}s)')
