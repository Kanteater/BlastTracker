"""Finds hundreds of steady, fading notes in one recording of a ringing cymbal or open hat.   python bank.py open_dry [...]   (bp-venv)   -> ../out/recipe/hats/<name>_bank.npz
The sound is cut into strips 120 Hz wide. In each one, which fading sines would add up to it? (ESPRIT: Roy & Kailath 1989, in strips as in Laroche 1993, how many by Wax & Kailath 1985.) No recording is kept: every note is pitch, fade, size and phase. What the notes don't explain is measured as noise per band."""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')})
import sys, time, numpy as np
from bands import SR, LEAD
OUT = os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/hats/'; W = 120.; T0 = .03          # strip width, Hz; where listening starts, s: before that the stick is in the way
def strip(X, F, n, c, R):
    """the strip around c, moved down to 0 Hz, at R values a second"""
    m = int(round(n * R / SR)); k = np.round((np.arange(m) - m // 2) + c * n / SR).astype(int); ok = (k >= 0) & (k < len(X)); g = np.clip((1.5 * W / 2 * 1.35 - np.abs(np.arange(m) - m // 2) * SR / n) / (.35 * W), 0, 1); z = np.zeros(m, complex); z[ok] = X[k[ok]]; z *= np.sin(g * np.pi / 2) ** 2
    return np.fft.ifft(np.fft.ifftshift(z)) * m / n * 2, (np.round(c * n / SR)) * SR / n          # its size as a sine's; the exact centre
def esprit(z, most):
    N = len(z); L = N // 2; H = np.lib.stride_tricks.sliding_window_view(z, L).T; u, s, _ = np.linalg.svd(H, full_matrices=False); p = len(s); M = H.shape[1]; l = np.maximum(s ** 2 / M, 1e-30); best = (np.inf, 0)
    for k in range(0, min(most, p - 2)):
        t = l[k:]; q = -(p - k) * M * (np.log(t).mean() - np.log(t.mean())) + .5 * k * (2 * p - k) * np.log(M); best = min(best, (q, k))
    k = best[1]
    if k == 0: return np.zeros(0, complex)
    U = u[:, :k]; return np.linalg.eigvals(np.linalg.lstsq(U[:-1], U[1:], rcond=None)[0])
def find(x, lo=180., hi=17000., most=48, long=2.5):
    n = len(x); X = np.fft.rfft(x); F = np.fft.rfftfreq(n, 1 / SR); R = 300.; out = []
    for c in np.arange(lo + W / 2, hi, W):
        z, c0 = strip(X, F, n, c, R); r = len(z) / (n / SR); i0 = int(np.ceil((LEAD / SR + T0) * r)); y = z[i0:i0 + int(long * r)]; e = np.abs(y) ** 2; cs = np.cumsum(e[::-1])[::-1]; y = y[:max(60, int(np.searchsorted(-cs, -cs[0] * 1e-5)))]          # as long as there is something to hear
        p = esprit(y, most); p = p[(np.abs(p) > 0) & (np.abs(p) < 1.0)]
        if not len(p): continue
        f = c0 + np.angle(p) * r / 2 / np.pi; d = -np.log(np.abs(p)) * r; V = p[None] ** np.arange(len(y))[:, None]; a = np.linalg.lstsq(V, y, rcond=1e-6)[0]; a = a * np.exp(-1j * 2 * np.pi * (f - c0) * 0)          # size and phase at i0
        t = i0 / r - LEAD / SR; k = (np.abs(f - c) <= W / 2) & (d > .3) & (d < 120); a0 = a * np.exp(d * t) * np.exp(-1j * 2 * np.pi * f * t) * np.exp(1j * 2 * np.pi * (f - c0) * 0) * np.exp(1j * 2 * np.pi * c0 * (i0 / r) * 1.) * np.exp(-1j * 0)          # back to the strike
        for q in np.flatnonzero(k): out.append((f[q], d[q], a0[q].real, a0[q].imag, np.abs(a[q])))
    return np.array(out)
import numba
@numba.njit(cache=True)
def _play(f, d, a, b, n, lead, sr):
    y = np.zeros(n)
    for i in range(len(f)):
        w = np.exp(complex(-d[i], 2 * np.pi * f[i]) / sr); z = complex(a[i], b[i])
        for j in range(lead, n): y[j] += z.real; z *= w
    return y
def play(B, n):
    """all notes, from the strike"""
    return _play(B[:, 0].copy(), B[:, 1].copy(), B[:, 2].copy(), B[:, 3].copy(), n, LEAD, float(SR)) if len(B) else np.zeros(n)
def sizes(x, B, long=2.5):
    """sizes and phases of known notes in another recording of the same hat, strip by strip. Pitch and fade stay as they are"""
    n = len(x); X = np.fft.rfft(x); F = np.fft.rfftfreq(n, 1 / SR); B = B[np.argsort(B[:, 0])].copy()
    for c in np.arange(180. + W / 2, 17100., W):
        z, c0 = strip(X, F, n, c, 300.); r = len(z) / (n / SR); i0 = int(np.ceil((LEAD / SR + T0) * r)); y = z[i0:i0 + int(long * r)]; e = np.abs(y) ** 2; cs = np.cumsum(e[::-1])[::-1]; y = y[:max(60, int(np.searchsorted(-cs, -cs[0] * 1e-5)))]; near = np.flatnonzero(np.abs(B[:, 0] - c) < .85 * W)
        if not len(near): continue
        f, d = B[near, 0], B[near, 1]; t = i0 / r - LEAD / SR; p = np.exp((-d + 2j * np.pi * (f - c0)) / r); V = p[None] ** np.arange(len(y))[:, None]; u = np.sqrt((np.abs(V) ** 2).sum(0)); M = V / u; g = M.conj().T @ M; a = np.linalg.solve(g + 1e-3 * np.eye(len(g)), M.conj().T @ y) / u; a0 = a * np.exp(d * t - 2j * np.pi * f * t + 2j * np.pi * c0 * i0 / r); k = np.abs(f - c) <= W / 2
        B[near[k], 2] = a0.real[k]; B[near[k], 3] = a0.imag[k]; B[near[k], 4] = np.abs(a[k])
    return B
def fading(x, seed):
    """plain hiss with the same colour and the same loudness course in every third of an octave: the fair opponent"""
    from bands import SR; n = len(x); r = np.random.default_rng(seed); F = np.fft.rfftfreq(n, 1 / SR); X = np.fft.rfft(x); w = np.hanning(int(.012 * SR)); w /= w.sum(); y = np.zeros(n)
    for c in 25. * 2 ** (np.arange(30) / 3):
        g = np.clip(1 - np.abs(3 * np.log2(np.maximum(F, 1) / c)), 0, 1) ** .5; b = np.fft.irfft(X * g, n); z = np.fft.irfft(np.fft.rfft(r.standard_normal(n)) * g, n); y += z / z.std() * np.sqrt(np.maximum(np.convolve(b ** 2, w, 'same'), 0))
    return y
G = ((200, 700), (700, 1700), (1700, 4500), (4500, 8000), (8000, 16000))
def left(x, y, a, b):
    """what is not explained between two moments, % of the energy per range"""
    s = slice(LEAD + int(a * SR), LEAD + int(b * SR)); w = np.hanning(s.stop - s.start); P = lambda v: np.abs(np.fft.rfft(v[s] * w)) ** 2; F = np.fft.rfftfreq(s.stop - s.start, 1 / SR); p, q = P(x), P(x - y); return [100 * q[(F >= u) & (F < v)].sum() / p[(F >= u) & (F < v)].sum() for u, v in G]
def pair(h):
    """two equally hard hits of one hat, brought to the same start and loudness"""
    from toms_sets import HATS, cut, level
    H = HATS[h]; X = [cut(p, 2.6)[0] for p, *_ in H]; L = np.array([level(x) for x in X]); o = np.argsort(L)[::-1][:8]; i, j = min(((a, b) for a in o for b in o if a < b), key=lambda q: abs(L[q[0]] - L[q[1]])); return X[i] / np.abs(X[i]).max() * .5, X[j] / np.abs(X[i]).max() * .5
if __name__ == '__main__':
    say = lambda v, y: ' | '.join(' '.join(f'{q:4.0f}' for q in left(v, y, *w)) for w in ((.05, .15), (.15, .4), (.4, 1.2))); print('not explained, %, in 200-700, 700-1700, 1700-4500, 4500-8000, 8000-16000 Hz: at 50-150 ms | 150-400 ms | .4-1.2 s')
    for h in sys.argv[2:]:          # python bank.py 8,16 'rusty open' ...
        x, z = pair(h); q = fading(x, 1), fading(z, 2)
        for lab, a, b in ((h, x, z), ('hiss like it', *q)):
            for most in map(int, sys.argv[1].split(',')):
                t = time.time(); B = find(a, most=most); C = sizes(b, B); ya, yb = play(B, len(a)), play(C, len(b)); print(f'{lab:13s} at most {most:2d} a strip: {len(B):4d} notes; the hit itself {say(a, ya)}\n{"":38s}another hit     {say(b, yb)}   {time.time() - t:.0f} s', flush=True)
