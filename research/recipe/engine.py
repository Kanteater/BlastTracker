"""The recipe engine (version 1, offline): any sound from TONES + NOISE + a STRIKE. Nothing in here knows what a drum is; how a sound changes with velocity comes from a behaviour (behave.py).

A recipe is a dict of numbers, no audio:
  tones   lf, ld  log of pitch (Hz) and of fade speed (1/s)        c  size and phase (cos, sin)        sh  how much of the bend each one follows (logit)
          G       a freely drawn volume curve on top of the plain fade, dB at the times KT
  noise   E       loudness of 30 overlapping bands (a third of an octave each, 25 Hz - 20 kHz), dB at the times KT; made fresh for every hit
  strike  ltau    log of the push's length: a lopsided bump, t * exp(-t / tau), quick to rise and slower to let go. Its spectrum falls smoothly, 1 / (1 + (2 pi f tau)^2): no blind spots
          push    how much of the push itself is heard (its shape, its slope)
  bend    lB, lk  pitch factor sqrt(1 + B * exp(-k t)): highest at the hit, then falling
"""
from scipy.ndimage import maximum_filter1d, uniform_filter1d
import os, numpy as np, torch, math
DEV = os.environ.get('DEV', 'cpu'); DT = torch.float32 if DEV == 'mps' else torch.float64; torch.set_default_dtype(DT)          # DEV=mps: the Mac's GPU, 32-bit only, and only from the Terminal panel
def T(a): return torch.tensor(np.asarray(a, np.float32 if DEV == 'mps' else np.float64), device=DEV)
def num(v): return v.detach().cpu().numpy().astype(np.float64)
SR = 44100; LEAD = 441; FC = 25. * 2 ** (np.arange(30) / 3)
KT = np.array([0, 1, 2, 3.5, 5, 7.5, 11, 16, 23, 33, 47, 67, 95, 135, 190, 270, 380, 540, 760, 1080, 1530, 2200, 3100, 4400, 6200]) / 1e3; X0 = .002
def knots(n): m = int(np.searchsorted(KT, (n - LEAD) / SR)) + 1; return KT[:min(m, len(KT))]
def interp(t, kt):
    """matrix that turns values at the knots into a curve at the times t (straight lines over log time)"""
    x = np.log(np.maximum(t, 0) + X0); k = np.log(kt + X0); i = np.clip(np.searchsorted(k, x) - 1, 0, len(k) - 2); w = np.clip((x - k[i]) / (k[i + 1] - k[i]), 0, 1); M = np.zeros((len(t), len(k))); r = np.arange(len(t)); M[r, i] = 1 - w; M[r, i + 1] += w; return M
def weights(F):
    """power share of each noise band at the frequencies F; they add up to 1"""
    k = np.clip(3 * np.log2(np.maximum(F, 1e-3) / FC[0]), 0, len(FC) - 1); return np.maximum(0, 1 - np.abs(k[None] - np.arange(len(FC))[:, None]))
def swell(t):
    """a noise band can't start at once: the narrower (deeper) it is, the longer it takes to build up. Power, 0-1, every band at the times t"""
    bw = FC * (2 ** (1 / 6) - 2 ** (-1 / 6)); return (1 - np.exp(-np.maximum(t, 0)[None] * bw[:, None] / .35)) ** 2
class Clock:
    """everything that only depends on the length of the sound"""
    _all = {}
    def __new__(cls, n):
        if n in cls._all: return cls._all[n]
        o = super().__new__(cls); cls._all[n] = o; o.n = n; t = (np.arange(n) - LEAD) / SR; o.kt = knots(n); o.t = T(np.maximum(t, 0)); o.on = T((t >= 0) * 1.); o.In = interp(t, o.kt).T; o.I = T(o.In); o.onn = np.sqrt(swell(t)) * (t >= 0); o.W = np.sqrt(weights(np.fft.rfftfreq(n, 1 / SR))); return o
def share(r): return torch.sigmoid(r['sh'])
def fall(r, C):
    """the pitch drop: a plain exponential one, as on a drum head (lB, lk), times a freely drawn curve (b, at the knots) for everything that falls in another way. In tension, so pitch = sqrt(1 + fall)"""
    return torch.exp(r['lB'] - torch.exp(r['lk']) * C.t + (r['b'] @ C.I if 'b' in r else 0.))
def bend(r, C, B=1.): return torch.sqrt(1 + B * fall(r, C)) - 1
def reach(f, tau): return 1 / (1 + (2 * math.pi * f * tau) ** 2)                    # how much of a tone a push of this length sets off
def rise(C, tau): x = C.t / tau; return (1 - torch.exp(-x) * (1 + x)) * C.on
def tones(r, n, dG=None, tau=None, B=1., each=False, glide=None):
    """glide: (how much for every tone, speed 1/s): a slow slide down in pitch on top of the bend, as a share of the pitch. dG: extra dB per tone at the knots (behaviour, variation, handles). tau: another push length (only its softness; what it does to the levels is up to the caller)."""
    C = Clock(n); f = torch.exp(r['lf']); d = torch.exp(r['ld']); t0 = torch.exp(r['ltau']) if tau is None else tau; Q = torch.cumsum(bend(r, C, B), 0) / SR; g = r['G'] if dG is None else r['G'] + dG
    a = torch.exp((g @ C.I) * (math.log(10) / 20) - d[:, None] * C.t) * rise(C, t0); ph = 2 * math.pi * f[:, None] * (C.t + share(r)[:, None] * Q + (0. if glide is None else glide[0][:, None] * ((1 - torch.exp(-glide[1] * C.t)) / glide[1]))); y = a * (r['c'][:, :1] * torch.cos(ph) - r['c'][:, 1:] * torch.sin(ph)); return y if each else y.sum(0)
def push(r, n, tau=None):
    """the strike itself, as far as it can be heard. Another length keeps the same blow, only spread over more or less time; otherwise a soft beater would turn into an inaudible rumble"""
    C = Clock(n); own = torch.exp(r['ltau']); t0 = own if tau is None else tau; x = C.t / t0; e = torch.exp(-x) * C.on * math.e * (own / t0); return r['push'][0] * x * e + r['push'][1] * (1 - x) * e
def noise(r, n, rng, dE=None, gate=None):
    """fresh noise with the recipe's loudness curves; every band gets its own, or neighbours would add up too loud. gate: extra volume curve per band (band x sample)"""
    C = Clock(n); E = num(r['E']); E = E if dE is None else E + dE; env = 10 ** (np.einsum('bk,kn->bn', E, C.In) / 20) * C.onn * (1. if gate is None else gate); y = np.zeros(n)
    for b in range(len(FC)):
        z = rng.standard_normal(n)
        if env[b].max() > 1e-6: y += np.fft.irfft(np.fft.rfft(z) * C.W[b], n) * env[b]
    return y
FIN = ('top', 'rate', 'bits')          # the finish, the last thing a hit goes through, put on after the fit and never part of it: ceiling, sampler rate, sampler bits. Without 'top' there is none
def finish(r, y, d=0.):
    """an old sampler: steps, a hard ceiling, rounding. Then whatever sits under 5 Hz goes, because lopsided clipping leaves an offset. d: strength in dB, so that soft hits are rounded as finely as loud ones. For the same reason the rounding gets finer as the sound fades: its fizz would stay at one level otherwise, and ring on when the sound is long gone"""
    if 'top' not in r: return y
    n = len(y); top = float(r['top']); q = float(r['rate']) if 'rate' in r else 0; F = np.fft.rfftfreq(2 * n, 1 / SR); clip = lambda v: v / (1 + (np.abs(v) / top) ** 20) ** (1 / 20.)
    if q:
        s = SR / q; o = LEAD % s; p = o + np.arange(int((n - 2 - o) / s) + 1) * s; z = np.interp(p, np.arange(n), np.fft.irfft(np.fft.rfft(y, 2 * n) * np.clip((.48 * q - F) / (.02 * q), 0, 1))[:n]); z = clip(z)
        if 'bits' in r: w = int(.018 * q); v = uniform_filter1d(maximum_filter1d(np.abs(z), 2 * w + 1), w); e = np.maximum(top / 2 ** (float(r['bits']) - 1) * min(1., 10 ** (d / 20)) * v / (v.max() + 1e-12), 1e-9); z = np.round(z / e) * e
        u = (np.arange(n) + .5 - o) / s; j = np.floor(u).astype(int); w = np.clip(1 - (u - j) * s, 0, 1); m = len(p) - 1; z = z[np.clip(j, 0, m)] * (1 - w) + z[np.clip(j - 1, 0, m)] * w          # every point is held until the next one
    else:
        z = np.fft.irfft(np.fft.rfft(y, 2 * n), 8 * n)[:4 * n] * 4; z = np.fft.irfft(np.fft.rfft(clip(z), 8 * n)[:n + 1], 2 * n)[:n] / 4          # clipped at four times the rate, so it can't alias
    x = 1j * F / 5.; return np.fft.irfft(np.fft.rfft(z, 2 * n) * x / (1 + x))[:n]
def finished(r, a, b, d=0., parts=False):
    """a (tones and strike) and b (noise) through the finish together; parts: what the noise adds"""
    if 'top' not in r: return (a, b) if parts else a + b
    y = finish(r, a + b, d); x = finish(r, a, d) if parts else 0; return (x, y - x) if parts else y
def play(r, n=None, seed=0, parts=False):
    n = n or r['n']
    with torch.no_grad(): a = num(tones(r, n) + push(r, n))
    return finished(r, a, noise(r, n, np.random.default_rng(seed)), parts=parts)
def save(r, f): np.savez(f, **{k: (num(v) if torch.is_tensor(v) else v) for k, v in r.items()})
def load(f): d = np.load(f); return {k: (int(d[k]) if k == 'n' else T(d[k])) for k in d.files}
