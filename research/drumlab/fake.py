"""Fake drums with known answers, for testing core.py. Also a first rough sketch of the synth engine."""
import numpy as np
from scipy.signal import butter, sosfilt
def hit(s, rng, sr=44100, dur=1.2, f=(48, 78, 126), fade=(45, 70, 110), lev=(1, .5, .3), width=(9., 5.), bend=(0, 0), tau=.05,
        click=(-34., -14.), direct=.6, floor=-80., drive_db=35., jitter=0., air=-45.):
    """s = 0 (softest) .. 1 (hardest). Pairs are (soft, hard). bend in cents. Returns audio and the true values."""
    s0 = s; s = np.clip(s + jitter * rng.standard_normal(), 0, 1.1); N = int(dur * sr); t = np.arange(N) / sr; mix = lambda p: p[0] + (p[1] - p[0]) * s
    w = mix(width) / 1e3; F = np.where(t < w, np.sin(np.pi * np.clip(t / w, 0, 1)) ** 1.5, 0); F /= F.sum()
    b = 2 ** (mix(bend) * s / 1200) - 1 if any(bend) else 0.
    y = np.zeros(N); m = int(.05 * sr)
    for fk, dk, a in zip(f, fade, lev):
        L = np.cumsum((-dk / 8.686 + 2j * np.pi * fk * (1 + b * np.exp(-t / tau))) / sr); E = np.exp(L)
        z = np.cumsum(np.where(t < w, F / E, 0)) * E; y += a * np.imag(z)
    y /= np.abs(y).max(); y += direct * F / F.max()
    nz = lambda lo, hi, d: sosfilt(butter(2, [lo, hi], 'bandpass', fs=sr, output='sos'), rng.standard_normal(N)) * np.exp(-t / d)
    c = nz(1000, 6000, .004); c *= np.sqrt((y ** 2).sum() / (c ** 2).sum()) * 10 ** (mix(click) / 20)
    a = nz(300, 3000, .06); a *= np.sqrt((y ** 2).sum() / (a ** 2).sum()) * 10 ** (air / 20)
    g = 10 ** (drive_db * (s - 1) / 20); x = .5 * g * (y + c + a); lead = int(.006 * sr)
    x = np.concatenate([np.zeros(lead), x]) + 10 ** (floor / 20) * rng.standard_normal(N + lead)
    return x, sr, dict(s=s0, width=mix(width), bend=mix(bend) * s * 1. if any(bend) else 0., click=mix(click))
