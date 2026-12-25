"""Step 3 for ANY kick: thump + ring + noise into one playable patch, with its levels matched to a target.   (after thump.py and ringany.py)
python anykick.py full rusty       -> learns sound AND behaviour from all strengths               -> ../out/kicks/any_rusty_full.pkl
python anykick.py one rusty_one [open|muffled] [out]   -> sound from ONE loud hit, behaviour borrowed from a type of kick   -> ../out/kicks/any_rusty_one_<out, else borrowed>.pkl
Behaviour = contact time, level of 13 bands against force, natural variation. The bend's size is part of the sound, its rule is part of the engine."""
import os, sys, pickle, time, numpy as np, core, kicks, noise as nz, render as rd, kick2 as k2, onepatch, ringany, stray
SR = 44100; LEAD = nz.LEAD; LOWB = [(25, 60), (60, 110), (110, 200)]; ALLB = LOWB + nz.NB; MID = np.log([np.sqrt(a * b) for a, b in ALLB]); T = nz.T; EARLY = T[:-1] < .06; NB = len(nz.NB)
class Ring(k2.Ring):
    def __init__(r, name):
        q = [pickle.load(open(f'{kicks.OUT}/tones_{name}_{i}.pkl', 'rb')) for i in range(7)]; C = ringany.CUT; k = [(z['f'] >= C[i]) & (z['f'] < C[i + 1]) if i < 6 else z['f'] < C[0] for i, z in enumerate(q)]; r.f, r.d, r.b = [np.concatenate([z[n][j] for z, j in zip(q, k)]) for n in ('f', 'd', 'b')]
        r.c = np.concatenate([z['c'][:, j] for z, j in zip(q, k)], 1); r.kap = np.concatenate([np.full(j.sum(), z['kap']) for z, j in zip(q, k)]); hs = sorted(set().union(*[z['dev'] for z in q])); r.dev = {h: np.concatenate([z['dev'].get(h, np.zeros(len(j)))[j] for z, j in zip(q, k)]) for h in hs}; r.sh = {h: np.concatenate([np.full(j.sum(), z['sh'].get(h, 0.)) for z, j in zip(q, k)]) for h in hs}; r.wait = (.005, .004);          # hits start almost alike, departures come in after 5 ms
        r.grp = np.clip(np.searchsorted(k2.CUT, r.f, 'right') - 1, 0, 5)
    def mixed(r, g, rng, vary):
        """Variation for a ring known from ONE hit: swap a share of every tone for a random version of itself, total energy kept. Tones closer than about 80 Hz move together. vary 0 = the hit itself."""
        a, _ = r.size(g, 0.); m = vary * np.array([np.interp(g, r.mark, x) for x in r.mix.T])[r.grp]; z = (rng.standard_normal(len(r.pat)) + 1j * rng.standard_normal(len(r.pat))) @ r.pat / np.sqrt(2); return a, a * (np.sqrt(1 - m ** 2) - 1 + m * z)
PART = [(-.0015, .0025), (.003, .011), (.013, .028), (.03, .055), (.06, .11)]; PT = np.array([.0005, .007, .02, .042, .085])          # first click, burst, and three stretches of tail
class Eq:
    """Gain per band and moment against force, dB, for thump, ring and noise: soft hits lose their burst faster than their first click and their tail."""
    def __init__(e, G): e.G = G; e.t = np.zeros((len(G), len(PART), len(ALLB)))
    def at(e, g, t): d = np.array([[np.interp(g, e.G, e.t[:, k, b]) for k in range(len(PART))] for b in range(len(ALLB))]); return np.array([np.interp(np.sqrt(np.maximum(t, 0)), np.sqrt(PT), q) for q in d])
    def __call__(e, y, g):
        n = len(y); f = np.log(np.fft.rfftfreq(n, 1 / SR) + 1e-9); Y = np.fft.rfft(y); W = np.array([np.interp(f, MID, q) for q in np.eye(len(MID))]); return (np.fft.irfft(Y * W, n) * 10 ** (e.at(g, np.arange(n) / SR - LEAD) / 20)).sum(0)
LOWEND = .06          # the two lowest bands are measured from contact to here, s; later for kicks that only get down there later (lows_until)
def lows_until(x):
    """A long pitch drop can take 100 ms to reach the lowest band. If hardly anything of it (under a fifth) arrives in the first 60 ms, measure until 90% is in."""
    e = np.cumsum(core.bp(x, SR, 25, 60, 2)[400:400 + int(.45 * SR)] ** 2); return .06 if e[int(.06 * SR)] > .2 * e[-1] else float(np.searchsorted(e, .9 * e[-1]) / SR)
def dead_stop(x):
    """A sample cut off while still loud (within 15 dB of its loudest, then gone in under 40 ms): (start, end) of that fall, s. None for sounds that fade out."""
    k = int(.005 * SR); w = core.bp(x, SR, 25, 1000, 2)[400:]; q = np.array([core.db((w[i:i + k] ** 2).mean() + 1e-14) for i in range(0, len(w) - k, k)]); q -= q.max(); a = np.nonzero(q > -15)[0][-1]; b = np.nonzero(q > -32)[0][-1] + 1; return (a * .005, b * .005) if b - a < 8 else None
def parts(x, c, bg=0.):
    """Level of every band in the five moments, dB. The two lowest bands are too slow for that and get one level."""
    e = env13(x); i = lambda t: int(round((c + t) / nz.DT)); q = np.array([e[:, i(a):i(b)].mean(1) for a, b in PART]); q[:, :2] = e[:2, i(0):i(LOWEND)].mean(1); bg = np.reshape(bg, (1, -1)); return np.where(q > 2 * bg, core.db(np.maximum(q - bg, 1e-15)), np.nan)
class Wobble:
    """Natural variation: a few linked patterns plus a little of its own per part. Same interface as render.Var."""
    tone = 1.; band = 1.
    def __init__(v, D, N, mark, sd, keep=6):
        v.n = D.shape[1]; N = np.where(np.isfinite(N), N, 0.); D, N = D - D.mean(0), N - N.mean(0); v.scale = np.r_[np.full(v.n, np.sqrt((D ** 2).mean()) + 1e-12), np.ones(N.shape[1])]; Z = np.concatenate([D, N], 1) / v.scale; u, d, vt = np.linalg.svd(Z / np.sqrt(max(1, len(Z) - 1)), full_matrices=False); v.pat = d[:keep, None] * vt[:keep]; v.rest = np.sqrt(np.maximum((Z ** 2).mean(0) - (v.pat ** 2).sum(0), 0)); v.mark, v.sd = list(mark), list(sd)
    def draw(v, rng): x = (rng.standard_normal(len(v.pat)) @ v.pat + rng.standard_normal(len(v.rest)) * v.rest) * v.scale; return x[:v.n] * v.tone, x[v.n:] * v.band
    def jitter(v, g): return np.interp(g, v.mark, v.sd)
def env13(x): return np.concatenate([[(lambda y: y[:len(y) // nz.HOP * nz.HOP].reshape(-1, nz.HOP).mean(1))(core.bp(x, SR, lo, hi, 2) ** 2) for lo, hi in LOWB], nz.env(x)])
def early(x, c, bg=0.): q = nz.slots(env13(x), c) - np.reshape(bg, (-1, 1)); return nz.early(np.maximum(q, 1e-15))
def curves(g, E, w=None):
    """Level against force for every band, from all hits: a line with three gentle bends."""
    M = lambda g: np.stack([np.ones(len(g)), g + 22] + [np.maximum(g - a, 0) for a in nz.KNEE], 1); I = np.diag([1e-6, 1e-3, .5, .5, .5]); c = []
    for b in range(E.shape[1]): k = np.isfinite(E[:, b]); A = M(g[k]); c.append(np.linalg.solve(A.T @ A + I, A.T @ E[k, b]))
    c = np.array(c); return lambda g: M(np.atleast_1d(np.asarray(g, float))) @ c.T
def heard(X):
    """Early band levels of real hits (background taken off), NaN where the hiss covers them."""
    for h in X:
        e = env13(h['x']); h['bg'] = e[:, -300:].mean(1); q = nz.slots(e, LEAD + h['p'][0] / 1e3); h['M'] = parts(h['x'], LEAD + h['p'][0] / 1e3, h['bg']); h['E'] = np.where((q > 2 * h['bg'][:, None])[:, EARLY].sum(1) > 5, nz.early(np.maximum(q - h['bg'][:, None], 1e-15)), np.nan)
TAU = np.arange(-4, 900) * nz.DT; CLOSE = np.cos(np.pi / 2 * np.clip((TAU - TAU[-1] + .1) / .1, 0, 1)) ** 2          # the last 100 ms close softly
#                                                 # course of the noise: from 2 ms before contact, every half millisecond
class Course:
    """The noise's measured rise and fall per band, at a few forces, and its level against force. This keeps sharp details such as a double click from the beater."""
    def __init__(o, g, shape, G, lv): o.g, o.shape, o.G, o.t = np.array(g), shape, G, lv
    def __call__(o, g, w=1.):
        i = np.clip(np.interp(g, o.g, np.arange(len(o.g))), 0, len(o.g) - 1); k = min(int(i), max(0, len(o.g) - 2)); f = i - k; S = o.shape[k] if len(o.g) == 1 else (1 - f) * o.shape[k] + f * o.shape[k + 1]; lv = np.array([np.interp(g, o.G, c) for c in o.t.T]); return 10 ** ((S + lv[:, None]) / 10) * (CLOSE if S.shape[1] == len(CLOSE) else 1.)
def left(s, r, h):
    """The recording minus its thump and ring."""
    n = len(h['x']); g = h['p'][2]; _, P = nz.cols(s, h['p'], n); a, d = r.size(g, r.dev.get((h['layer'], h['rep']), 0.)); m = np.exp((-r.d + 2j * np.pi * r.f) * r.sh.get((h['layer'], h['rep']), 0.)); return h['x'] - nz.tones(s, h['p'], n) - r.wave((a * m, d * m + 0 * a), h['p'], P, n)
SLICES = {0: [(200, 250), (250, 320), (320, 400)], 1: [(400, 480), (480, 580), (580, 700)]}          # the two lowest noise bands, in narrower slices: a drum falls off steeply here, and evenly filled bands turned leftover ring into a whoosh above it (standard since 23 Dec 2026; SLICED=0 in front builds a copy the old way)
def slices(x):
    n = len(x); f = np.log(np.fft.rfftfreq(n, 1 / SR) + 1e-9); X = np.fft.rfft(x); ed = lambda a: np.clip((f - np.log(a)) / .1 + .5, 0, 1) * np.pi / 2; return {b: np.array([np.fft.irfft(X * np.sin(ed(lo)) * np.cos(ed(hi)), n) for lo, hi in q]) for b, q in SLICES.items()}
def slice_shares(s, r, h):
    """How the leftover noise of the two lowest bands is spread over their slices, moment by moment: share of the band's level. Never more than the recording itself has in that slice."""
    c = (LEAD + h['p'][0] / 1e3) / nz.DT - .5; W = np.exp(-.5 * ((TAU[:, None] - TAU) / (.0015 + .1 * np.maximum(TAU, 0))[:, None]) ** 2); n = len(h['x']); k = int(.03 * SR); quiet = lambda y: np.r_[y[:-k], y[-k:] * np.cos(np.linspace(0, np.pi / 2, k)), np.zeros(8192)]          # faded and padded: the slicing works in a circle, and an abrupt end would leak back in
    ok = (np.interp(TAU, [(n - k) / SR - LEAD - h['p'][0] / 1e3 - .02] * 2, [1, 0]) > 0); W = W * ok; W /= np.maximum(W.sum(1, keepdims=True), 1e-300); far = np.nonzero(ok)[0][-1]; W[far:] = W[far]
    lv = lambda e: W @ np.interp(TAU / nz.DT + c, np.arange(len(e)), e); en = lambda y: (y[:len(y) // nz.HOP * nz.HOP].reshape(-1, nz.HOP) ** 2).mean(1); q = left(s, r, h); A, B = slices(quiet(q)), slices(quiet(h['x'])); band = nz.env(q); o = {}
    for b in SLICES: full = lv(band[b]); o[b] = np.clip(np.array([np.minimum(np.maximum(lv(en(a)), .03 * lv(en(x))), lv(en(x))) for a, x in zip(A[b], B[b])]) / np.maximum(full, 1e-15), 1e-5, 1.)
    return o
def residual(s, r, h):
    """What thump and ring, with this hit's own departures, leave over -> energy per band every half millisecond around its contact."""
    q = left(s, r, h)
    e = nz.env(q); c = (LEAD + h['p'][0] / 1e3) / nz.DT - .5; return np.array([np.interp(TAU / nz.DT + c, np.arange(e.shape[1]), z) for z in e])
def course_of(s, r, groups, G):
    """groups = lists of hits, soft to hard."""
    W = np.exp(-.5 * ((TAU[:, None] - TAU) / (.0003 + .1 * np.maximum(TAU, 0))[:, None]) ** 2); W /= W.sum(1, keepdims=True); shape = []; lv = []; gs = []; e60 = (TAU < .06)
    for S in groups:
        e = np.mean([residual(s, r, h) for h in S], 0); real = np.mean([[np.interp(TAU / nz.DT + (LEAD + h['p'][0] / 1e3) / nz.DT - .5, np.arange(z.shape[0]), z) for z in nz.env(h['x'])] for h in S], 0); bg = np.mean([h['bg'][3:] for h in S], 0)[:, None]; e = np.maximum(e, .03 * real) @ W.T; q = np.maximum(e - bg, 1e-15); o = np.zeros_like(q)
        for b in range(NB):
            ok = e[b] > 2.5 * bg[b]; last = np.nonzero(ok & (TAU > 0))[0]; last = last[np.argmax(np.r_[np.diff(last) > 12, True])] if len(last) else 0; o[b] = core.db(q[b])
            if last: o[b, last:] = o[b, last] - 250 * (TAU[last:] - TAU[last])
        L = core.db((10 ** (o / 10) * nz.DT)[:, e60].sum(1)); bad = (e > 2.5 * bg)[:, e60].sum(1) < 12; shape.append(np.where(bad[:, None], np.nan, o - L[:, None])); lv.append(np.where(bad, np.nan, L)); gs.append(np.median([h['p'][2] for h in S]))
    for k in range(len(shape) - 2, -1, -1): shape[k] = np.where(np.isfinite(shape[k]), shape[k], shape[k + 1])          # bands hidden by hiss take the next harder shape
    lv = np.array(lv); t = np.array([np.interp(G, np.array(gs)[np.isfinite(c)], c[np.isfinite(c)]) if np.isfinite(c).any() else np.full(len(G), -130.) for c in lv.T]).T; return Course(gs, np.array([np.where(np.isfinite(q), q, -60.) for q in shape]), G, t)
def crush(y, top, rate, bits, g=-17.):
    """An effect on the finished hit, for sounds from old trackers and samplers: hard clipper at 'top', then decimator (rate in Hz, bits), each point held without interpolation. It never changes the drum itself.
    The rounding is as coarse, against the hit, on a soft hit as on the recorded one: as if every strength had been sampled at full level and then turned down. Hits harder than the recorded one push further into the same ceiling."""
    n = len(y); low = rate < SR; y = np.clip(nz.sosfiltfilt(nz.butter(6, .479 * rate, fs=SR, output='sos'), y) if low else y, -top, top)
    if low: y = np.interp(np.arange(int(n * rate / SR)) * SR / rate, np.arange(n), y)
    step = top / 2 ** (bits - 1) * min(1., 10 ** ((g + 17) / 20)); y = np.round(y / step) * step; return y[np.minimum((np.arange(n) * rate / SR).astype(int), len(y) - 1)] if low else y
def hit(s, v, g, rng, vary=1., dur=.6, bend=1., split=False, ring=1., noise=1.):
    """One hit from a patch: thump + ring + noise. g = force (dB), vary = amount of natural variation, bend = amount of pitch bend."""
    g = g + getattr(s, 'up', 0.); n = int(dur * SR); dc, nb = v.draw(rng) if vary else (np.zeros(v.n), np.zeros(NB)); w = float(s.width(g)); p = (0., w, g); keep = s.B; s.B = keep * bend * 10 ** (-s.m * ((max(g + 17., 0.) if getattr(s, 'hold', False) else 0.) + (1. - getattr(s, 'follow', 1.)) * min(g + 17., 0.)) / 10); y = nz.tones(s, p, n, dc=vary * dc, raw=True); _, P = nz.cols(s, p, n); s.B = keep; q = s.ring.wave(k2.draw(s.ring, g, rng, vary), p, P, n, bend=bend > 0); y, q = s.eq(y, g), s.eq(q, g); y = np.clip(y, -s.clip, s.clip) if getattr(s, 'clip', 0) else y
    e = s.course(g); e = e * (1. if hasattr(s, 'old') else 10 ** (s.eq.at(g, TAU[:e.shape[1]])[3:] / 10)); t = np.arange(n) / SR - LEAD; white = rng.standard_normal(n); F = rd.bands(white); sh = getattr(s, 'shares', None); z = sum(f * np.sqrt(np.interp(t, TAU[:len(k)], k, left=0, right=0)) * 10 ** (vary * a / 20) for b, (f, k, a) in enumerate(zip(F, e, nb)) if not (sh and b in sh))
    if sh:
        Q = slices(white)
        for b, m in sh.items(): z = z + sum(f / np.sqrt((f ** 2).mean()) * np.sqrt(np.interp(t, TAU[:len(e[b])], e[b] * w[:len(e[b])], left=0, right=0)) for f, w in zip(Q[b], m)) * 10 ** (vary * nb[b] / 20) 
    if getattr(s, 'stop', None): k = np.cos(np.pi / 2 * np.clip((t - s.stop[0]) / (s.stop[1] - s.stop[0]), 0, 1)) ** 2; y, q, z = y * k, q * k, z * k
    return (y, q, z) if split else crush(y + ring * q + noise * z, *s.crush, g=g) if getattr(s, 'crush', None) else y + ring * q + noise * z
def match(s, v, G, want, rounds=6, n=6):
    """Renders copies over the whole force range and corrects thump, ring and noise together, per band and moment, until the levels land on 'want' [force, moment, band]."""
    keep = v.band; v.band = 0.; s.eq = Eq(G)
    for i in range(rounds):
        rng = np.random.default_rng(100 + i); e = np.array([core.db(np.mean([10 ** (parts(hit(s, v, g, rng, 1., max(.25, LOWEND + .03)), LEAD) / 10) for _ in range(n)], 0)) for g in G]) - want; e = np.where(np.isfinite(e), e, 0.); s.eq.t = np.clip(s.eq.t - (.9 if i < rounds - 2 else .6) * e, -40, 25)
    v.band = keep; print('  levels off target after matching, dB by band: ' + ' '.join(f'{q:.1f}' for q in np.sqrt((e ** 2).mean((0, 1)))) + ' | by moment: ' + ' '.join(f'{q:.1f}' for q in np.sqrt((e ** 2).mean((0, 2)))))
def moments(X, g, fill=False):
    """Level of every band and moment against force, from real hits."""
    M = np.array([np.where(np.isfinite(h['M']), h['M'], core.db(h['bg'])[None] - 6) if fill else h['M'] for h in X]); c = curves(g, M.reshape(len(M), -1)); return lambda q: c(q).reshape(-1, len(PART), len(ALLB))
def hiss_of(name):
    Q = []; F = sorted(kicks.SETS[name](), key=lambda p: p[1])
    for p, l, r in F[:max(1, len(F) // 2)]: x, _ = core.load(p); q = x[-4410:]; Q.append(np.abs(np.fft.rfft((q - q.mean()) * np.hanning(4410))) ** 2)
    return np.sqrt(np.median(Q, 0) / .7 / (np.hanning(4410) ** 2).sum())
def ring_wobble(r, dev, g):
    """Each hit's departure from the shared ring -> linked patterns, with their size by force and range."""
    E = np.array(dev); k = np.array_split(np.argsort(g), 4); r.mark = tuple(np.mean(g[j]) for j in k); r.grp = np.clip(np.searchsorted(k2.CUT, r.f, 'right') - 1, 0, 5); pool = np.array([np.sqrt((np.abs(E[:, r.grp == q]) ** 2).mean()) if (r.grp == q).any() else 1. for q in range(6)]); r.amt = np.array([[np.sqrt((np.abs(E[j][:, r.grp == q]) ** 2).mean()) / pool[q] if (r.grp == q).any() else 1. for q in range(6)] for j in k])
    Z = np.array([e / np.array([np.interp(gi, r.mark, a) for a in r.amt.T])[r.grp] for e, gi in zip(E, g)]); U, D, V = np.linalg.svd(Z / np.sqrt(len(Z)), full_matrices=False); r.pat = D[:, None] * V
def trend(D):
    """Only the smooth part of a behaviour across the bands (a gentle curve over pitch, per force and moment). The bumps in single bands belong to one drum, not to kicks in general.
    The two lowest bands are the thump itself and keep their own behaviour."""
    x = (MID[2:] - MID[2:].mean()) / MID[2:].std(); A = np.stack([x ** 0, x, x ** 2], 1); return np.concatenate([D[..., :2], D[..., 2:] @ (A @ np.linalg.pinv(A)).T], -1)
def full(name):
    t = time.time(); src = name.split('_')[0] + '24'; s, H = pickle.load(open(f'{kicks.OUT}/thump_{name}.pkl', 'rb')); s.lp = getattr(s, 'lp', None) or ringany.LP; r = Ring(name); P = {(h['layer'], h['rep']): h['p'] for h in H}; LV = sorted({h['layer'] for h in H}); bad = stray.known(src); X = [h for h in nz.real(LV, src) if (h['layer'], h['rep']) not in bad]
    for h in X: h['p'] = P[h['layer'], h['rep']]
    heard(X); g = np.array([h['p'][2] for h in X]); L = np.array([h['layer'] for h in X]); ring_wobble(r, [r.dev[h['layer'], h['rep']] for h in X if (h['layer'], h['rep']) in r.dev], np.array([h['p'][2] for h in X if (h['layer'], h['rep']) in r.dev])); s.ring = r; s.hiss = hiss_of(src)
    for h in X:                                                                           # how each hit's thump departs from the patch
        n = len(h['x']); C, _ = nz.cols(s, h['p'], n); C = core.bp(C[:, ::10], SR / 10, 25, ringany.LP, 2); q = core.bp(h['x'] - nz.tones(s, h['p'], n), SR, 25, ringany.LP, 2)[::10]; Q = C @ C.T; h['dc'] = np.linalg.solve(Q + 1e-2 * np.trace(Q) / len(Q) * np.eye(len(Q)), C @ q)
    E = np.array([h['E'] for h in X]); want = curves(g, E); mark = [np.median(g[L == l]) for l in LV]; sd = [g[L == l].std(ddof=1) for l in LV]; v = Wobble(np.array([h['dc'] for h in X]), (E - want(g))[:, 3:], mark, sd); G = np.linspace(min(mark), max(mark) + .5, 9)
    s.course = course_of(s, r, [[h for h in X if h['layer'] in q] for q in np.array_split(LV, 5)], G); print(f'{len(s.f)} thump tones, {len(r.f)} ring tones, noise measured ({time.time() - t:.0f}s)', flush=True); target = moments(X, g, True)(G); match(s, v, G, target)
    own = np.std([early(hit(s, v, -20., np.random.default_rng(q), 0., .25), LEAD)[3:] for q in range(8)], 0, ddof=1); tot = np.sqrt((v.pat[:, v.n:] ** 2).sum(0) + v.rest[v.n:] ** 2); v.band = np.sqrt(np.clip(tot ** 2 - own ** 2, 0, None)) / np.maximum(tot, 1e-9)          # noise varies a little by itself: don't count that twice
    pickle.dump((s, v, dict(name=src, G=G, want=want(G))), open(f'{kicks.OUT}/any_{name}_full.pkl', 'wb')); print(f'spread of the band levels around the curve, dB: ' + ' '.join(f'{q:.1f}' for q in np.nanstd(E - want(g), 0)) + f' ({time.time() - t:.0f}s)')
def borrow(kind='open'):
    """The behaviour of a TYPE of kick, with the sound left out: contact time, band levels, bend curve and natural variation, all against force.   open = the ringing anechoic kick, muffled = the dampened Big Rusty.
    Variation always comes from the first kick: Big Rusty's takes were picked to be nearly alike. Made once, then read from ../out/kicks/behaviour_<kind>.pkl"""
    file = f'{kicks.OUT}/behaviour_{kind}.pkl'
    if os.path.exists(file): return pickle.load(open(file, 'rb'))
    if kind == 'open':
        a, H, _ = k2.load(); P = {(h['layer'], h['rep']): h['p'] for h in H}; X = nz.real()
        for h in X: h['p'] = P[h['layer'], h['rep']]
        heard(X); g = np.array([h['p'][2] for h in X]); E = np.array([h['E'] for h in X]); want = curves(g, E); r = k2.RING; L = np.array([h['layer'] for h in X]); C = [(r.f >= x) & (r.f < y) for x, y in zip(k2.CUT[:-1], k2.CUT[1:])]
        from ring_shared import powers
        rho = np.array([[np.sqrt((np.abs(np.array([r.dev[h['layer'], h['rep']][k] for h in X if h['layer'] == l])) ** 2).mean() / (np.abs(powers(np.median(g[L == l])) @ r.c[:, k]) ** 2).mean()) for k in C] for l in (2, 3, 4, 5)])
        o = dict(rho=rho, mark=k2.MARK, sd=[g[L == l].std(ddof=1) for l in range(1, 6)], marks=[np.median(g[L == l]) for l in range(1, 6)], off=E - want(g), curve=.74)
    else:
        src = dict(muffled='rusty')[kind]; a, H = pickle.load(open(f'{kicks.OUT}/thump_{src}.pkl', 'rb')); P = {(h['layer'], h['rep']): h['p'] for h in H}; bad = stray.known(src + '24'); X = [h for h in nz.real(sorted({h['layer'] for h in H}), src + '24') if (h['layer'], h['rep']) not in bad]
        for h in X: h['p'] = P[h['layer'], h['rep']]
        heard(X); g = np.array([h['p'][2] for h in X]); want = curves(g, np.array([h['E'] for h in X])); v = borrow('open'); o = {k: v[k] for k in ('rho', 'mark', 'sd', 'marks', 'off')}; o['curve'] = a.m
    G = np.linspace(-40, -14, 53); m = moments(X, g)(G); w = want(G); o.update(kind=kind, G=G, rule=list(a.rule), w17=float(a.width(-17.)), M=m - moments(X, g)(-17.), W=w - want(-17.)); pickle.dump(o, open(file, 'wb')); return o
def change(b, key, g):
    """Level change against the hard hit (force -17), dB."""
    q = b[key]; i = np.clip((np.atleast_1d(np.asarray(g, float)) - b['G'][0]) / (b['G'][1] - b['G'][0]), 0, len(q) - 1.001); k = i.astype(int); f = (i - k).reshape((-1,) + (1,) * (q.ndim - 1)); return (1 - f) * q[k] + f * q[k + 1]
def swap_curve(s, m, w):
    """A bend with its own fall time: put in another rule for how it shrinks with force, without changing the hard hit (force -17, contact w ms)."""
    if not s.fall: return
    F, _ = nz.E.pulse(4410, SR, .002, w / 1e3); peak = lambda fall: (nz.E.body(F, SR, np.array([50.]), np.array([10.]), 10 ** (-17 / 20), 1., 1., 1, np.ones(1), fall)[1] ** 2 - 1).max(); fall = s.fall * s.m / m
    s.B, s.fall, s.m = s.B * peak(s.fall) ** s.m / peak(fall) ** m, fall, m
def share(c, much):
    """Only a share of a behaviour's change of TONE: how far every band moves against the lowest one. The change of loudness stays."""
    return c if much == 1 else c[..., :1] + much * (c - c[..., :1])
HIGH = np.arange(len(ALLB)) > 2
def harder(s, v, G, rise, rounds=6, n=6):
    """Hits above a recorded hit whose thump already sits at the ceiling: the DRUM gets louder and brighter, as if there were no ceiling, and then runs further into it.
    (Matching what comes out of the clipper can't work there: the thump can't get louder, so the ringing tones were blown up instead and the pitch went wrong.)
    Below 200 Hz nothing is corrected: the thump grows with force by itself. The bend is held at the recorded hit's own amount ('hold'): the low ringing tones were learned around that
    exact pitch drop, and with a stronger one they stop fitting, swell by 11 dB and drown the thump."""
    s.hold = True; top, band = s.clip, v.band; s.clip = 0; v.band = 0.; k0 = int(np.argmin(np.abs(G + 17.))); look = lambda g, seed: core.db(np.mean([10 ** (parts(hit(s, v, g, np.random.default_rng(seed + j), 1., .25), LEAD) / 10) for j in range(n)], 0)); base = look(G[k0], 500)
    for k in np.nonzero(G > -17. + 1e-6)[0]:
        want = base + rise(G[k:k + 1])[0]; s.eq.t[k] = s.eq.t[k0]
        for i in range(rounds): e = look(G[k], 500 + 10 * i) - want; s.eq.t[k] = np.clip(s.eq.t[k] - (.9 if i < rounds - 2 else .6) * np.where(np.isfinite(e), e, 0.) * HIGH, -40, 25)
        print(f'  {G[k] + 17:+.1f} dB above the recorded hit, before the ceiling: levels above 200 Hz off target {np.sqrt(np.nanmean(e[:, 3:] ** 2)):.1f} dB')
    s.clip, v.band = top, band
HOWMUCH = dict(muffled=.5)          # Big Rusty changes about twice as much as two other muffled kicks, and half sounded more natural to the user (placing_a_sample.md). Open is untested, so it stays at 1
def one(name, kind='open', out='borrowed', wobble=1., up=0., much=None, follow=1.):
    """One recorded hit -> a drum for every strength. up = how far below the hardest that hit was, in dB of force (0 = it is the hardest; the whole range is about 21 dB, so 80% is about 4).   much = how strongly its tone follows force, against the drum the setting came from (1 = the same, .5 = half as much; drums differ here; left out = the kind's own starting value).
    follow = how much the pitch drop shrinks on hits softer than the recorded one (1 = as on a real drum, 0 = the same drop at every strength, as on a drum machine).
    Inside, the recorded hit always keeps force -17 and the scale runs on above it; hit() moves the caller's force along, so that -17 from outside is always the hardest hit."""
    t = time.time(); up = float(up); wobble = float(wobble); ref = -17. - up; much = HOWMUCH.get(kind, 1.) if much is None else float(much); ch = lambda key, g: share(change(b, key, np.asarray(g) - up) - (change(b, key, ref) if up else 0.), much); src = name.split('_')[0] + '24'; s, H = pickle.load(open(f'{kicks.OUT}/thump_{name}.pkl', 'rb')); s.lp = getattr(s, 'lp', None) or ringany.LP; r = Ring(name); b = borrow(kind); q = H[0]; X = [h for h in nz.real((q['layer'],), src) if h['rep'] == q['rep']]; X[0]['p'] = q['p']; global LOWEND; LOWEND = lows_until(X[0]['x']); s.stop = dead_stop(X[0]['x']); heard(X); h = X[0]; g0 = q['p'][2]
    if s.stop:          # the thump lasts to the cut: there is no quiet low tail behind it, and what was found there is the clipper's overtones, which would hum on by themselves on soft hits
        k = r.f >= ringany.CUT[0]; r.f, r.d, r.b, r.c, r.kap = r.f[k], r.d[k], r.b[k], r.c[:, k], r.kap[k]; r.dev = {a: z[k] for a, z in r.dev.items()}; r.sh = {a: z[k] for a, z in r.sh.items()}; r.grp = r.grp[k]
    wide = b['rule'][0] + b['rule'][1] * 10 ** (-ref / 20) if up else b['w17']; s.rule = np.array(b['rule']) * [1., 10 ** (up / 20)] * q['p'][1] / wide; swap_curve(s, b['curve'], q['p'][1]); s.steady = (q['p'][1], q['p'][2], s.B) if os.environ.get('STEADY') else None; print(f'borrowed behaviour ready; contact {s.width(-37.):.1f} soft to {s.width(-17.):.1f} ms hard ({time.time() - t:.0f}s)', flush=True)
    r.mark = np.asarray(b['mark']) + up; r.grp = np.clip(np.searchsorted(k2.CUT, r.f, 'right') - 1, 0, 5); r.wait = (.008, .03); r.mix = np.sqrt(b['rho'] ** 2 / (1 + b['rho'] ** 2)) * wobble; w_, V_ = np.linalg.eigh(np.exp(-.5 * ((r.f[:, None] - r.f) / 80.) ** 2)); r.pat = np.sqrt(np.maximum(w_, 0))[:, None] * V_.T; print('  share of the ring that changes from hit to hit, % by range (hard hits): ' + ' '.join(f'{100 * q ** 2:.0f}' for q in r.mix[-1])); s.ring = r; s.hiss = hiss_of(src); s.follow = float(follow); s.lowend = LOWEND; print(f'  lows measured up to {1e3 * LOWEND:.0f} ms' + (f', sample stops dead at {1e3 * s.stop[0]:.0f}-{1e3 * s.stop[1]:.0f} ms' if s.stop else ''));
    rng = np.random.default_rng(8); K = len(s.f); D = []; c = s.c[0]
    for o in b['off']:                                                                    # a hit's low-band departures -> gain and phase of every thump tone
        d = np.interp(np.log(s.f), MID[:4], np.nan_to_num(o[:4])); ph = np.interp(np.log(s.f), MID[:4], rng.standard_normal(4) * np.nanstd(b['off'][:, :4], 0) * .115); z = (c[:K] - 1j * c[K:2 * K]) * 10 ** (d / 20) * np.exp(1j * ph); D.append(np.r_[z.real, -z.imag, c[2 * K:] * 10 ** (np.nan_to_num(o[1]) / 20)] - c)
    v = Wobble(np.array(D) * wobble, b['off'][:, 3:] * wobble, np.asarray(b['marks']) + up, b['sd']); G = np.linspace(-38., -16.5, 9) + up; G = np.unique(np.r_[G, -17.]) if up or s.steady else G; floor = core.db(h['bg'] * .06) - 6; e0 = np.where(np.isfinite(h['E']), h['E'], floor); want = lambda g: np.maximum(e0 + trend(ch('W', g)), floor); s.course = course_of(s, r, [X], G); s.shares = slice_shares(s, r, h) if os.environ.get('SLICED', '1') != '0' else None; low = core.db(h['bg'])[None] - 14; match(s, v, G, np.maximum(np.where(np.isfinite(h['M']), h['M'], low) + trend(ch('M', G)), low))
    if up and getattr(s, 'clip', 0): harder(s, v, G, lambda g: trend(ch('M', g)))
    v.band = .7; s.up = up
    pickle.dump((s, v, dict(name=src, G=G, want=want(G), hit=(h['layer'], h['rep']), kind=kind, up=up, much=much)), open(f'{kicks.OUT}/any_{name}_{out}.pkl', 'wb')); print(f'{K} thump tones, {len(r.f)} ring tones ({time.time() - t:.0f}s)')
def load(file):
    s, v, i = pickle.load(open(f'{kicks.OUT}/any_{file}.pkl', 'rb'))
    global LOWEND; LOWEND = getattr(s, 'lowend', .06)
    if s.eq.t.ndim == 2: s.eq.t = np.repeat(s.eq.t[:, None], len(PART), 1); s.old = True
    return s, v, i
if __name__ == '__main__':
    import anykick; getattr(anykick, sys.argv[1])(*sys.argv[2:])
