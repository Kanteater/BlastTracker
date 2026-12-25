"""The kick engine (version 0, offline). A strike pulse drives ringing tones; their pitch follows how loud the body is ringing right now."""
import numpy as np
from numba import njit
@njit(cache=True, fastmath=True)
def body(F, sr, f, d, drive, B, m, sub, share, fall=0.):
    """Tones driven by the pulse F. f in Hz, d in 1/s. drive = loudness of the lowest tone (sets the bend), B = bend amount, m = bend curve,
    share = how much of the lowest tone's bend each tone follows (1 = all of it, 0 = none).
    fall = 0: the pitch follows how loud the lowest tone rings (real drums). fall > 0: the bend fades by itself at this speed, 1/s (808s, processed samples), still set off by the push.
    Returns the complex tones (unit gain) and the pitch factor over time."""
    n, K = len(F), len(f); Z = np.zeros((K, n), np.complex128); P = np.ones(n); z = np.zeros(K, np.complex128); h = 1. / (sr * sub); p = 1.; q = 0.
    for i in range(n):
        for _ in range(sub):
            e = drive * drive * (q * q if fall > 0 else z[0].real ** 2 + z[0].imag ** 2); q += (F[i] - fall * q) * h; p = np.sqrt(1. + B * e ** m) if B > 0 else 1.
            for k in range(K): z[k] = z[k] * np.exp((-d[k] + 2j * np.pi * f[k] * (1. + share[k] * (p - 1.))) * h) + F[i] * h
        for k in range(K): Z[k, i] = z[k]
        P[i] = p
    return Z, P
def pulse(n, sr, t0, w, q=1.5):
    """Beater push: smooth bump of width w (s) starting at t0 (s), area 1. Also returns its slope."""
    t = (np.arange(n) / sr - t0) / w; i = (t > 0) & (t < 1); F = np.zeros(n); s = np.sin(np.pi * t[i]); F[i] = s ** q; a = F.sum() / sr
    D = np.zeros(n); D[i] = q * s ** (q - 1) * np.cos(np.pi * t[i]) * np.pi / w; return F / a, D / a
