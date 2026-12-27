"""An open hat from one hit: hundreds of steady notes (bank.py) + a little noise.   (bp-venv, numpy only)
python hats_open.py "rusty open" ...  -> how far a new hit is from the real ones, against how far real equal hits are from each other
Every note keeps its pitch and fade; how loud it gets is dealt anew on every hit, as on real hats (3 dB and more, each note by itself). Above 700 Hz so is its phase."""
from bank import *
FC = 25. * 2 ** (np.arange(30) / 3); BW = FC * (2 ** (1 / 6) - 2 ** (-1 / 6)); KT = np.array([0, 1, 2, 3.5, 5, 7.5, 11, 16, 23, 33, 47, 67, 95, 135, 190, 270, 380, 540, 760, 1080, 1530, 2200, 3100, 4400, 6200]) / 1e3
def shares(F): k = np.clip(3 * np.log2(np.maximum(F, 1e-3) / FC[0]), 0, 29); return np.maximum(0, 1 - np.abs(k[None] - np.arange(30)[:, None]))          # as in engine.py
def curve(v, n):
    """values at the knots -> a curve, straight lines over log time"""
    t = np.maximum(np.arange(n) - LEAD, 0) / SR; k = np.log(KT[:v.shape[1]] + .002); return np.array([np.interp(np.log(t + .002), k, q) for q in v])
def power(x, m):
    n = len(x); W_ = np.sqrt(shares(np.fft.rfftfreq(n, 1 / SR))); X = np.fft.rfft(x); o = []; at = np.minimum(LEAD + (KT[:m] * SR).astype(int), n - 1)
    for b in range(30):
        y = np.fft.irfft(X * W_[b], n) ** 2; w = max(33, int(1.2 / BW[b] * SR)) | 1; cs = np.r_[0, np.cumsum(y)]; lo = np.maximum(at - w // 2, LEAD if w < 2000 else 0); hi = np.minimum(np.maximum(at + w // 2, lo + 33), n); o.append((cs[hi] - cs[lo]) / (hi - lo))
    return np.array(o)
def steady(x, m):
    """as power(), but every reading looks as long as the knots are apart. A short look at a high band is mostly chance"""
    n = len(x); W_ = np.sqrt(shares(np.fft.rfftfreq(n, 1 / SR))); X = np.fft.rfft(x); o = []; at = np.minimum(LEAD + (KT[:m] * SR).astype(int), n - 1); e = np.r_[0, KT[1] / 2, np.sqrt(KT[2:m] * KT[1:m - 1]), KT[m - 1] * np.sqrt(KT[m - 1] / KT[m - 2])]; a, b = LEAD + (e[:-1] * SR).astype(int), LEAD + (e[1:] * SR).astype(int)
    for k in range(30): y = np.fft.irfft(X * W_[k], n) ** 2; w = max(33, int(1.2 / BW[k] * SR)) | 1; cs = np.r_[0, np.cumsum(y)]; hi = np.minimum(np.maximum(b, at + w // 2), n); lo = np.minimum(np.minimum(a, np.maximum(at - w // 2, LEAD if w < 2000 else 0)), hi - 33); o.append((cs[hi] - cs[lo]) / (hi - lo))
    return np.array(o)
def smooth(v, knots, bands=0):
    """v: bands x knots, evened out over the knots and over neighbouring bands, so many times"""
    one = lambda q: np.convolve(np.pad(q, 1, 'edge'), (.25, .5, .25), 'valid')
    for _ in range(knots): v = np.array([one(q) for q in v])
    for _ in range(bands): v = np.array([one(q) for q in v.T]).T
    return v
_w = shares(np.fft.rfftfreq(16384, 1 / SR)); SPILL = _w @ _w.T / _w.shape[1] / _w.mean(1)[None]          # what band b hears when only band c plays (columns: c, at power 1)
def unspill(P):
    """loudness the bands need so that together they give P: they overlap, and next to a loud band a quiet one would be counted twice"""
    E = P.copy()
    for _ in range(300): E *= (SPILL.T @ (P / (SPILL @ E + 1e-20))) / SPILL.sum(0)[:, None]
    return E
def droop(x):
    """does the hat fade faster and faster (a pedal that keeps closing)? -> dB per s^2, 0 or less. Steady notes can fade slower and slower by themselves, but never this way"""
    F = np.fft.rfftfreq(len(x), 1 / SR); y = np.fft.irfft(np.fft.rfft(x) * (F > 200), len(x)) ** 2; w = int(.1 * SR); t = np.arange(.1, (len(x) - LEAD) / SR - .06, .05); L = np.array([10 * np.log10(y[LEAD + int(q * SR) - w // 2:LEAD + int(q * SR) + w // 2].mean() + 1e-14) for q in t]); k = L > L.max() - 45
    return min(0., float(np.polyfit(t[k], L[k], 2)[0])) if k.sum() > 6 else 0.
def droops(c, n): return 10 ** (c * (np.maximum(np.arange(n) - LEAD, 0) / SR) ** 2 / 20)
def onward(v, X, m):
    """one knot past the end of the recording, fading on as fast as the hat itself did; otherwise the last level would simply stay (that was the hiss that trailed on)"""
    k = min(4, m - 1); s = np.minimum(0, (X[:, m - 1] - X[:, m - 1 - k]) / (KT[m - 1] - KT[m - 1 - k])); return np.c_[v, v[:, m - 1] + s * (KT[m] - KT[m - 1])] if m < len(KT) else v
def most_heard(B, X, keep):
    """the notes that matter most: their energy after 50 ms, against what their band holds. Past the loudest 500 hats hardly change, only the driest one gets noisier"""
    if len(B) <= keep: return B
    e = (B[:, 2] ** 2 + B[:, 3] ** 2) * np.exp(-.1 * B[:, 1]) / (2 * B[:, 1]) / (X[np.clip(np.round(3 * np.log2(B[:, 0] / FC[0])), 0, 29).astype(int)].mean(1) + 1e-20); return B[np.sort(np.argsort(-e)[:keep])]
def learn(x, most=None, bend=True, old=False, up=2., keep=1000, stops=False):
    """stops: the sample was cut off while it still sounded. most: notes to look for per strip; in a short sample more of them pays off, less is left over for the noise"""
    most = most or (48 if len(x) - LEAD < SR else 20)
    c = droop(x) if bend else 0.; g = droops(c, len(x)); m = int(np.searchsorted(KT, (len(x) - LEAD) / SR)); X = power(x, m); B = find(x / g, most=most)
    if not len(B): raise ValueError('nothing in this sound rings')
    return around(x, most_heard(sizes(x / g, B), X, keep), c, X, m, old, up, stops)
def around(x, B, c, X=None, m=None, old=False, up=2., stops=False):
    """the notes B are settled: how loud they are over time, and the noise that fills up the rest"""
    g = droops(c, len(x)); m = m or int(np.searchsorted(KT, (len(x) - LEAD) / SR)); X = power(x, m) if X is None else X; y = play(B, len(x)) * g; Y = power(y, m); early = KT[:m] < T0          # before the notes were measured they may be too loud
    if old: duck = np.where(early, np.minimum(1, X / np.maximum(Y, 1e-20)), 1.); N = np.where(early, np.maximum(X - duck * Y, .02 * X), np.minimum(power(x - y, m), X))
    else:          # the noise only fills up what the notes leave open, and how much of the sound it is may only change slowly: filling every gap exactly switched it on and off band by band, a whoosh. Where the notes ring too long they are turned down, where they fall short they come up by 3 dB at most
        X, Y = steady(x, m), steady(y, m); soft = lambda P: np.where(early, P, np.exp(smooth(np.log(P + 1e-20), 1))); Xs, Ys = soft(X), soft(Y); share = np.exp(smooth(np.log(np.clip(1 - np.minimum(1, Ys * np.where(early, 1, up ** .5) / (Xs + 1e-20)), .005, 1)), 3, 1)); duck = np.minimum(up, (1 - share) * Xs / np.maximum(Ys, 1e-20)); N = np.maximum(Xs - duck * Ys, share * Xs)
    D = 10 * np.log10(duck + 1e-9); E = 10 * np.log10(unspill(N) + 1e-16)
    if not old: E = onward(E, 10 * np.log10(Xs + 1e-16), m)
    if stops and E.shape[1] + 2 <= len(KT): D = np.pad(D, ((0, 0), (0, E.shape[1] - D.shape[1])), mode='edge'); D, E = (np.c_[v, v[:, -1:] + [-36., -90.]] for v in (D, E))          # it doesn't ring on much past the end of the sample
    return dict(B=B, duck=D, E=E, n=len(x), own=level(x), silent=X.max() * 1e-9, droop=c)
from bands import level, table
import numba
@numba.njit(cache=True)
def ring(f, d, c, band, D, n, lead, sr):
    y = np.zeros(n)
    for i in range(len(f)):
        w = np.exp(complex(-d[i], 2 * np.pi * f[i]) / sr); z = c[i]; g = D[band[i]]; m = min(n, lead + int(12 / d[i] * sr))
        for j in range(lead, m): y[j] += z.real * g[j]; z *= w
    return y
WN = shares(np.fft.rfftfreq(16384, 1 / SR)).mean(1)
def hit(r, d=0., seed=0, vary=1., spread=2., bright=2., turn=.25, parts=False):
    """d: dB under or over the hit it learned from. bright: how many dB more than the rest 8-16 kHz loses per 10 dB softer"""
    g = np.random.default_rng(seed); n = r['n']; B = r['B'].copy(); f = B[:, 0]; a = d + d * bright / 10 * np.clip(np.log2(f / 6000), 0, 1); z = 1.7 * np.tanh(g.standard_normal(len(f)) / 1.7); a = a + vary * spread * z * np.clip(np.log2(f / 300) / 1.5, .2, 1)
    turn = vary * turn * np.pi * np.clip(np.log2(f / 350), 0, 1) * g.uniform(-1, 1, len(f)); c = (B[:, 2] + 1j * B[:, 3]) * 10 ** (a / 20) * np.exp(1j * turn); band = np.clip(np.round(3 * np.log2(f / FC[0])), 0, 29).astype(int); D = curve(r['duck'], n)
    y = ring(f, B[:, 1], c, band, 10 ** (D / 20), n, LEAD, float(SR)) * droops(float(r.get('droop', 0.)), n)
    E = r['E'] + d + (d * bright / 10 * np.clip(np.log2(FC / 6000), 0, 1))[:, None]; C = curve(E, n); W_ = np.sqrt(shares(np.fft.rfftfreq(n, 1 / SR))); s = np.zeros(n)
    for b in range(30):
        if E[b].max() > -110: s += np.fft.irfft(np.fft.rfft(g.standard_normal(n)) * W_[b], n) / np.sqrt(WN[b]) * 10 ** (C[b] / 20) * (np.arange(n) >= LEAD)
    return (y, s) if parts else y + s
if __name__ == '__main__':
    from toms_sets import HATS, cut
    for h in sys.argv[1:]:
        H = HATS[h]; X = [cut(p, 4.)[0] for p, *_ in H]; L = np.array([level(x) for x in X]); o = np.argsort(L)[::-1]; i = o[len(o) // 6]; t = time.time(); r = learn(X[i]); T = [table(x) - level(x) for x in X]; own = hit(r, 0., 0, 0.); dt = time.time() - t; loud = table(X[i]) > table(X[i]).max() - 45
        near = [j for j in o if j != i and abs(L[j] - L[i]) < 3]; soft = [j for j in o if L[j] < L[i] - 9]; dist = lambda a, b: np.abs(a - b)[loud].mean(); tab = lambda y: table(y) - level(y); M = lambda J: np.mean([T[j] for j in J], 0)
        a = np.mean([dist(T[j], M([k for k in near + [i] if k != j])) for j in near]); b = np.mean([dist(tab(hit(r, 0., s)), M(near)) for s in range(4)]); c = np.mean([dist(tab(hit(r, L[j] - L[i], 9 + j)), T[j]) for j in soft[:5]]); e = np.mean([dist(T[i], T[j]) for j in soft[:5]]); q = hit(r, 0., 1, parts=True)
        print(f'{h}: {len(r["B"])} notes, {dt:.0f} s. The hit rebuilt: {dist(tab(own), T[i]):.1f} dB off by band and moment. A new equal hit against the real ones {b:.1f} (a real one {a:.1f}). Soft hits: {c:.1f} (recording, volume only {e:.1f}). Noise after 100 ms: {100 * (q[1][LEAD + 4410:] ** 2).sum() / ((q[0] + q[1])[LEAD + 4410:] ** 2).sum():.0f} % of the energy', flush=True)
        np.savez(OUT + h.replace(' ', '_') + '_hat.npz', **r)
