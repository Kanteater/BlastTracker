"""drumlab: measures what a drum hit does (strike, ringing tones, leftover noise). No AI, plain signal analysis.

Everything is reported relative to the hit itself, so loudness never leaks into the tone measurements.
Values that the recording can't support come back as NaN ("can't tell") rather than a guess.
"""
import numpy as np, soundfile as sf
from math import gcd
from scipy.signal import butter, sosfiltfilt, resample_poly
from scipy.optimize import least_squares

FS = 1000                      # rate used for the ringing tones (20-450 Hz)
T0 = 0.018                     # tones are measured from here on: the beater has left the head by then
BANDS = [(20, 60), (60, 150), (150, 400), (400, 1000), (1000, 2500), (2500, 6000), (6000, 14000)]
SLOTS = [(0, 5), (5, 15), (15, 40), (40, 100), (100, 200), (200, 400)]      # ms after the hit
db = lambda v: 10 * np.log10(np.asarray(v, float) + 1e-20)

def bp(x, sr, lo, hi, n=3):
    if lo <= 0: return sosfiltfilt(butter(n, hi, 'lowpass', fs=sr, output='sos'), x)
    return sosfiltfilt(butter(n, [lo, hi], 'bandpass', fs=sr, output='sos'), x)

def load(path, channel=None):
    x, sr = sf.read(path, always_2d=True)
    return (x.mean(1) if channel is None else x[:, channel]), sr

def align(x, sr, pre=0.02):
    """Start of the hit = last moment before the main peak that is still under 3% of it. Adds silence in front."""
    n = int(pre * sr); m = np.abs(x); pk = int(np.argmax(m[:int(0.25 * sr)]))
    lim = 0.03 * m[pk]; k = max(1, int(0.0015 * sr))
    quiet = np.nonzero(np.convolve(m > lim, np.ones(k), 'full')[:pk + 1] == 0)[0]
    on = int(quiet[-1]) if len(quiet) else 0
    y = np.concatenate([np.zeros(n), x])
    return y[on:], n            # y[n] is the onset

def strike(x, sr, n):
    """First thump: its width at half height, and how long it takes to rise (ms)."""
    y = bp(x, sr, 0, 250, 2); w = y[n:n + int(.04 * sr)]; ext = np.abs(w)
    cand = [i for i in range(1, len(w) - 1) if ext[i] >= ext[i - 1] and ext[i] > ext[i + 1] and ext[i] > .5 * ext.max()]
    if not cand: return dict(thump_ms=np.nan, rise_ms=np.nan)
    p = cand[0]; s = np.sign(w[p]); h = s * y; P = n + p; half = h[P] / 2
    a = P
    while a > 1 and h[a] > half: a -= 1
    b = P
    while b < len(h) - 2 and h[b] > half: b += 1
    fa = a + (half - h[a]) / (h[a + 1] - h[a] + 1e-20); fb = b - (half - h[b]) / (h[b - 1] - h[b] + 1e-20)
    e = np.maximum.accumulate(np.abs(bp(x, sr, 0, 3000, 2))[n:P + 1]); t10 = np.argmax(e > .1 * e[-1]); t90 = np.argmax(e > .9 * e[-1])
    q = np.sqrt((x[int(.7 * len(x)):] ** 2).mean()) * 4 > .1 * np.abs(x[n:P + 1]).max()      # noise would blur the start
    return dict(thump_ms=(fb - fa) / sr * 1e3, rise_ms=np.nan if q else (t90 - t10) / sr * 1e3)

def bandmap(x, sr, n):
    """Power in each band and time slot, with the background noise taken off. NaN where it is within 6 dB of noise."""
    M = np.full((len(BANDS), len(SLOTS)), np.nan); N = np.zeros(len(BANDS)); m0 = int(.7 * len(x))
    for i, (lo, hi) in enumerate(BANDS):
        y = bp(x, sr, lo, min(hi, .45 * sr), 2) ** 2
        q = y[m0:-int(.02 * sr)]; q = q[:len(q) // 8 * 8].reshape(8, -1).mean(1); N[i] = np.median(q)
        for j, (a, b) in enumerate(SLOTS):
            s = y[n + int(a * sr / 1e3):n + int(b * sr / 1e3)]
            if len(s) and s.mean() > 4 * N[i]: M[i, j] = s.mean() - N[i]
    return M, N

def centroid(x, sr, n, a, b):
    """Brightness as the energy-balanced middle frequency in octaves (returned in Hz), 40 Hz-14 kHz, noise taken off."""
    m = int(b * sr / 1e3) - int(a * sr / 1e3); w = np.hanning(2 * m)[m:] if a == 0 else np.hanning(m)
    spec = lambda i: np.abs(np.fft.rfft(x[i:i + m] * w, 8192)) ** 2; P = spec(n + int(a * sr / 1e3))
    f = np.fft.rfftfreq(8192, 1 / sr); k = (f > 40) & (f < 14000); i0 = max(int(.7 * len(x)), n + int(.3 * sr))
    Q = np.mean([spec(i) for i in np.linspace(i0, len(x) - m - int(.02 * sr), 12).astype(int)], 0)
    if Q[k].sum() * 30 > P[k].sum(): return np.nan                    # noise within 15 dB: can't tell
    P = P - Q                                                         # may go below zero in places, which cancels out on average
    return float(2 ** ((P[k] * np.log2(f[k])).sum() / P[k].sum()))

# ---- ringing tones ---------------------------------------------------------------------------------------------------
def slow(x, sr, n):
    """20-450 Hz part at 1 kHz, starting exactly at the onset."""
    y = bp(x, sr, 18, 450, 2)[n:]; g = gcd(int(sr), FS)
    return resample_poly(y, FS // g, int(sr) // g)

def shared_tones(S, kmax=6, a=.05, b=.45):
    """One set of ringing pitches for the whole drum, found from all its hits together (ESPRIT on the late ring)."""
    i0, i1 = int(a * FS), int(b * FS); L = (i1 - i0) // 3; R = 0
    for y in S:
        s = y[i0:i1]
        if len(s) < i1 - i0: continue
        s = s / (np.linalg.norm(s) + 1e-12); H = np.lib.stride_tricks.sliding_window_view(s, L); R = R + H.T @ H
    w, V = np.linalg.eigh(R); w = w[::-1]; V = V[:, ::-1]
    best = {}
    for K in range(1, kmax + 1):
        U = V[:, :2 * K]; z = np.linalg.eigvals(np.linalg.lstsq(U[:-1], U[1:], rcond=None)[0]); z = z[np.imag(z) > 0]
        f = np.angle(z) * FS / 2 / np.pi; d = -np.log(np.abs(z)) * FS * 8.686
        k = (f > 22) & (f < 420) & (d > 3) & (d < 500); best[K] = sorted(zip(f[k], d[k]))
    return best

def _basis(p, f, t, glide):
    K = len(f); d = np.exp(p[:K]) / 8.686
    if glide: g, tau = p[K], np.exp(p[K + 1]); ph = 2 * np.pi * (t + g * tau * (1 - np.exp(-t / tau)))
    else: ph = 2 * np.pi * t
    E = np.exp(-np.outer(t, d)); A = np.outer(ph, f)
    return np.concatenate([E * np.cos(A), E * np.sin(A)], 1)

def fit_hit(y, f, noise_rms, glide=True, tmax=.5, d0=None):
    """Level, fade and pitch bend of every shared tone in one hit. t = 0 is the onset; only t > T0 is used."""
    i0 = int(T0 * FS); y = y[i0:int(tmax * FS)]; t = np.arange(len(y)) / FS + T0; K = len(f)
    e = np.sqrt(np.convolve(y ** 2, np.ones(25) / 25, 'same')); stop = np.nonzero(e > 3 * noise_rms)[0]
    if len(stop) == 0 or stop[-1] < 60: return None
    y, t = y[:stop[-1] + 1], t[:stop[-1] + 1]; f = np.asarray(f); D0 = np.log(d0 if d0 is not None else np.full(K, 60.))
    def solve(g, p0):
        def res(p):
            B = _basis(p, f, t, g); c = np.linalg.lstsq(B.T @ B + 1e-9 * np.eye(2 * K) * np.trace(B.T @ B), B.T @ y, rcond=None)[0]
            r = (y - B @ c) / np.linalg.norm(y)
            return np.concatenate([r, .01 * (p[:K] - D0), [.02 * p[K] / .1, .02 * (p[K + 1] - np.log(.05))] if g else []])
        lo = [np.log(4)] * K + ([-.3, np.log(.012)] if g else []); hi = [np.log(900)] * K + ([.8, np.log(.3)] if g else [])
        q = least_squares(res, p0, bounds=(lo, hi), x_scale=[.5] * K + ([.05, .5] if g else []), max_nfev=60)
        B = _basis(q.x, f, t, g); c = np.linalg.lstsq(B, y, rcond=None)[0]; r = y - B @ c
        return q.x, c, float((r ** 2).sum() / (y ** 2).sum())
    P0 = np.clip(D0, np.log(5), np.log(800)); p, c, e0 = solve(False, P0); out = dict(err0=e0, err=e0, bend=np.nan, tau=np.nan)
    if glide:
        T = [solve(True, np.concatenate([p, [g0, np.log(tt)]])) for g0 in (.02, .15) for tt in (.03, .09)]
        pg, cg, e1 = min(T, key=lambda q: q[2]); out['err'] = e1; out['bend_raw'] = 1200 * np.log2(1 + pg[K] * np.exp(-T0 / np.exp(pg[K + 1]))); out['tau'] = float(np.exp(pg[K + 1]))
        # a bend-free drum already explains the hit -> no bend worth the name (smaller than about 40 cents);
        # otherwise believe the bend only if it explains at least half of what was missing; else "can't tell"
        if e0 < .025: out['bend'] = 0.
        elif e1 < .5 * e0: p, c = pg, cg; out['bend'] = out['bend_raw']
    B = _basis(p, f, t, len(p) > K); part = np.array([((B[:, [k, K + k]] @ c[[k, K + k]]) ** 2).sum() for k in range(K)]) / (y ** 2).sum()
    fade = np.exp(p[:K]); sure = (part > 3 * out['err0' if len(p) == K else 'err']) & (part > .01) & (fade < 700)
    out.update(fade=np.where(sure, fade, np.nan), share=part, amp=np.hypot(c[:K], c[K:]), p=p, c=c, n=len(y))
    return out

def tones_wave(fit, f, sr, length, n):
    """The fitted tones as audio, silent before T0, for subtracting from the recording."""
    t = np.arange(length - n) / sr; g = len(fit['p']) > len(f); B = _basis(fit['p'], np.asarray(f), t, g); y = np.zeros(length)
    w = np.clip((t - T0) / .004, 0, 1); y[n:] = (B @ fit['c']) * w * np.clip(((fit['n'] / FS + T0) - t) / .05, 0, 1); return y

# ---- one hit, everything ---------------------------------------------------------------------------------------------
def basics(path=None, x=None, sr=None):
    if path is not None: x, sr = load(path)
    pk = np.abs(x).max(); clip = int((np.abs(x) >= .999).sum()); x, n = align(x, sr); M, N = bandmap(x, sr, n)
    r = dict(peak=20 * np.log10(pk + 1e-12), clip=clip, M=M, N=N, **strike(x, sr, n))
    r['level'] = float(db((x[n:n + int(.2 * sr)] ** 2).mean()))
    r['bright_hit'] = centroid(x, sr, n, 0, 20); r['bright_ring'] = centroid(x, sr, n, 30, 150)
    r['slow'] = slow(x, sr, n); r['noise_rms'] = float(np.sqrt(N[:3].sum())); r['sr'] = sr
    return r
def features(r):
    """Loudness-free summary numbers (dB values are relative to the hit's own low end)."""
    M = r['M']; ms = np.array([b - a for a, b in SLOTS]); low = np.nansum(M[:3] * ms) ; o = {k: r[k] for k in ('level', 'peak', 'clip', 'thump_ms', 'rise_ms', 'bright_hit', 'bright_ring')}
    e = lambda b, s: float(db(np.sum(M[b][:, s] * ms[s]) / low)) if np.isfinite(M[b][:, s]).all() else np.nan
    first = np.arange(3); o['mid_hit'] = e(np.array([3]), first); o['click'] = e(np.array([4, 5]), first); o['sizzle'] = e(np.array([6]), np.arange(2))
    o['ring'] = float(db(np.nansum(M[:3, 3:5] * ms[3:5]) / low))      # 40-200 ms compared with the whole hit
    return o
