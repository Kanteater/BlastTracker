"""Render hits from a fitted patch. Everything follows from one number, the force (dB), plus natural variation.
hit(s, var, g, rng, vary=1) -> audio at 44.1 kHz.   Variation = linked patterns learned from how real repeats depart from the patch."""
import pickle, sys, numpy as np, core, kicks, noise as nz, engine as E
from scipy.optimize import nnls
SR = nz.SR; LEAD = nz.LEAD
class Var:
    """Linked variation: contact time, tone levels and noise band levels move together the way they did in the real repeats."""
    def __init__(v, s, H, layers=(2, 3, 4, 5), keep=5):
        V = []; W = []
        for l in layers:
            S = [h for h in H if h['layer'] == l]; w = np.array([np.log(h['p'][1] / s.width(h['p'][2])) for h in S]) if not hasattr(s, 'w_free') else 0 * np.arange(len(S))
            R = np.array([np.r_[h['dc'], np.where(np.isfinite(h['nb']), h['nb'], np.nan)] for h in S]); R = R - np.nanmean(R, 0); R = np.where(np.isfinite(R), R, 0) * np.sqrt(len(S) / (len(S) - 1)); V.append(R)
        V = np.concatenate(V); n = len(s.c[0]); c = s.c[0]; v.n = n; v.scale = np.r_[np.full(n, np.sqrt((V[:, :n] ** 2).mean())), np.full(V.shape[1] - n, 1.)]; Z = V / v.scale
        Z[:, n:] /= 1.2; u, d, vt = np.linalg.svd(Z / np.sqrt(len(Z)), full_matrices=False); v.pat = (d[:keep, None] * vt[:keep]); v.pat[:, n:] *= 1.2; v.rest = np.sqrt(np.maximum((Z ** 2).mean(0) - ((d[:keep, None] * vt[:keep]) ** 2).sum(0), 0)); v.rest[n:] *= 1.2; v.explained = (d[:keep] ** 2).sum() / (d ** 2).sum()
        g = [np.array([h['p'][2] for h in H if h['layer'] == l]) for l in range(1, 6)]; v.mark = [np.median(q) for q in g]; v.force = np.mean([q.std(ddof=1) for q in g[1:]])
    tone = 1.; band = 1.
    def draw(v, rng): x = (rng.standard_normal(len(v.pat)) @ v.pat + rng.standard_normal(len(v.rest)) * v.rest) * v.scale; return x[:v.n] * v.tone, x[v.n:] * v.band
def bands(white):
    """White noise split into the noise bands with sharp edges (in the plugin: ready-made noise tables)."""
    n = len(white); f = np.fft.rfftfreq(n, 1 / SR); W = np.fft.rfft(white); o = []
    for lo, hi in nz.NB: up = np.clip((np.log(f + 1e-9) - np.log(lo)) / .1 + .5, 0, 1); dn = np.clip((np.log(hi) - np.log(f + 1e-9)) / .1 + .5, 0, 1); m = np.sin(np.pi / 2 * up) * np.sin(np.pi / 2 * dn); o.append(np.fft.irfft(W * m, n) / np.sqrt((m ** 2).mean()))
    return np.array(o)
_B = bands(np.random.default_rng(1).standard_normal(4 * SR)); SPILL = np.array([nz.env(q).mean(1) for q in _B]).T                    # [measured band, made band]
SOFT = np.hanning(25)[1:-1]; SOFT /= SOFT.sum()                              # half a millisecond of softening, so the tick has no hard edge
def hit(s, v, g, rng, vary=1., dur=.6, parts=False, bend=1., tex=0):
    n = int(dur * SR); dc, nb = v.draw(rng) if vary else (np.zeros(v.n), np.zeros(len(nz.NB))); w = float(s.width(g)); keep = s.B; s.B = keep * bend
    y = nz.tones(s, (0., w, g), n, dc=vary * dc); s.B = keep; z = np.zeros(n); FX = bands(np.random.default_rng(1000 + tex).standard_normal(n)); FR = bands(rng.standard_normal(n)); i0 = int(LEAD * SR); t = np.arange(n - i0) / SR
    for b, q in enumerate(s.noise):
        e = np.sqrt(np.interp(t, (np.arange(420) + .5) * nz.DT, nz.band(q, g, w / 1e3), right=0)) * 10 ** (vary * nb[b] / 20); e = np.convolve(e, SOFT)[:len(e)]; r = s.fixed[b]
        a = np.sqrt(r) * FX[b] + np.sqrt(1 - r) * FR[b]; z[i0:] += a[i0:] * e
    return (y, z) if parts else y + z
def hiss(s, n, rng):
    """Background noise like the recording's, so that hiss alone can't give the copy away."""
    f = np.fft.rfftfreq(n, 1 / SR); m = np.interp(f, np.fft.rfftfreq(4410, 1 / SR), s.hiss); return np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * m, n)
def blev(s, z, g, w):
    """Level of each noise band against the patch, dB, over the first 60 ms (same sum as in noise.py)."""
    e = nz.slots(nz.env(z), LEAD); k = nz.T[:-1] < .06; return np.array([np.mean(core.db(e[b][k]) - core.db(nz.slots(nz.band(q, g, w / 1e3), 0)[k])) for b, q in enumerate(s.noise)])
def tune(s, H, v, layers=(2, 3, 4, 5), n=10):
    """Measured band levels -> levels to make, undoing the spill between bands; then one straight line per band.  Also takes the noise's own randomness off the variation."""
    rng = np.random.default_rng(9); g = np.array([v.mark[l - 1] for l in layers]); q = s.noise; T0 = q[:, 0] + q[:, 1] * (g[:, None] + 22); seen = np.array([[sum(np.isfinite(h['nb'][b]) for h in H if h['layer'] == l) >= 4 for b in range(len(q))] for l in layers])
    want = T0 + np.nan_to_num(np.array([np.nanmean([h['nb'] for h in H if h['layer'] == l], 0) for l in layers])); make = np.array([core.db(np.maximum(nnls(SPILL / 10 ** (t[:, None] / 10), np.ones(len(t)))[0], 10 ** (t / 10) * .01)) for t in want]); s.noise = q.copy()
    for b in range(len(q)):
        i = seen[:, b]; k = np.polyfit(g[i] + 22, make[i, b], 1) if i.sum() > 1 else [q[b, 1], make[-1, b] - q[b, 1] * (g[-1] + 22)]; s.noise[b, 0], s.noise[b, 1] = k[1], k[0]; s.noise[b, 6] += k[1] - q[b, 0]; s.noise[b, 7] += k[0] - q[b, 1]
    for _ in range(3):                                                              # knock (400-1100 Hz): tones plus noise together must carry the real energy, early and late
        d = np.mean([np.median([h['knock'] for h in H if h['layer'] == l], 0) - np.mean([nz.knock(hit(s, v, gl, rng, 0.), LEAD) for _ in range(6)], 0) for l, gl in zip(layers, g)], 0); s.noise[1:3, 0] += 1.2 * d.mean(); s.noise[1:3, 6] += 1.2 * d.mean()
    s.knock_left = d
    sd = []
    for l, gl in zip(layers, g): w = float(s.width(gl)); L = np.array([blev(s, hit(s, v, gl, rng, 0., parts=True)[1], gl, w) for _ in range(n)]); sd.append(np.stack([np.nanstd([h['nb'] for h in H if h['layer'] == l], 0, ddof=1), L.std(0, ddof=1)]))
    sd = np.where(seen[:, None], np.array(sd), np.nan); m = np.nan_to_num(np.sqrt(np.nanmean(sd ** 2, 0)), nan=1.); v.band = np.sqrt(np.clip(m[0] ** 2 - m[1] ** 2, 0, None)) / m[0]; s.miss = np.where(seen, s.noise[:, 0] + s.noise[:, 1] * (g[:, None] + 22) - make, np.nan)
def load(name, layers=(2, 3, 4, 5), tone=.65): s, H = pickle.load(open(f'{kicks.OUT}/full_{name}.pkl', 'rb')); v = Var(s, H, layers); v.tone = tone; tune(s, H, v, layers); return s, H, v
