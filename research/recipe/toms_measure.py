"""How real toms change from soft to hard: loudness, tone by band and moment, the main note and its overtones, their fades, the pitch drop, the stick's click.
python toms_measure.py [names, such as "dp hi,rusty 14"]   (bp-venv)   -> prints, and $TMPDIR/tomshats/toms.npz for toms_settings.py
Loudness = the first 80 ms, as in measure.py. Everything is 'extra dB', after that loudness is taken out. The floor of a set comes from the ends of its softest files (long rings would be mistaken for noise otherwise)."""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMBA_NUM_THREADS')})          # one core each, whatever the shell says; before numpy
import sys, warnings, numpy as np; warnings.filterwarnings('ignore')
from toms_sets import *; from bands import *
from scipy.signal import fftconvolve
from scipy.fft import next_fast_len
LT = np.r_[MT, .6, 1., 1.6]; SEC = 1.75          # measure.py's moments and three later ones
WIN = ((.012, .03), (.03, .06), (.06, .1), (.1, .16), (.16, .26), (.26, .42), (.42, .7))
def floor(X, E):
    """power of the background by band, dB: the quietest of the last quarters of the softest hits"""
    o = []
    for x, e in zip(X, E): n = LEAD + int(min(e, SEC) * SR); y = np.r_[np.zeros(LEAD), x[int(n * .8):int(n * .95)]]; o.append(table(y, np.array([0, .8 * (len(y) - LEAD) / SR]))[:, 0])
    return np.min(o, 0)
def line(g, y):
    """slope per dB, its error, what is left over"""
    k = np.isfinite(y)
    if k.sum() < 6 or np.ptp(g[k]) < 7: return np.nan, np.nan, np.full(len(y), np.nan)
    p = np.polyfit(g[k], y[k], 1); c = y - np.polyval(p, g); return p[0], np.nanstd(c) / (g[k].std() * np.sqrt(k.sum())), c
def partials(X, lo=45, hi=1300, most=8):
    """the ringing notes that all louder hits share: peaks of their average spectrum, 40-500 ms"""
    a, b = LEAD + int(.04 * SR), LEAD + int(.5 * SR); N = 1 << 17; w = np.hanning(b - a); P = np.mean([np.abs(np.fft.rfft(x[a:b] * w, N)) ** 2 / (x[LEAD:b] ** 2).sum() for x in X], 0); F = np.arange(len(P)) * SR / N; A = 10 * np.log10(P + 1e-20); o = []
    for i in range(int(lo / F[1]), int(hi / F[1])):
        r = int(.05 * i)
        if A[i] == A[i - r:i + r + 1].max() and A[i] > np.median(A[max(1, int(i * .8)):int(i * 1.25)]) + 6: o.append((A[i], F[i]))
    o.sort(reverse=True); top = o[0][0]; return sorted(f for a_, f in o[:most] if a_ > top - 45), {f: a_ - top for a_, f in o}
def ring(x, f, wide):
    """complex size of one note over time (a bell-shaped band `wide` Hz to each side, done on the spectrum)"""
    n = next_fast_len(len(x) + 8192); F = np.fft.fftfreq(n, 1 / SR); return np.fft.ifft(np.fft.fft(x, n) * 2 * np.exp(-.5 * ((F - f) / wide) ** 2) * (F > 0))[:len(x)]
def follow(x, q, r, wide):
    """the same for a note whose pitch moves: r = its pitch over time as a share of its rest. A fixed narrow band would miss the start of hard hits, where toms are up to three semitones sharp"""
    n = next_fast_len(len(x) + 8192); F = np.fft.fftfreq(n, 1 / SR); return np.fft.ifft(np.fft.fft(x * np.exp(-2j * np.pi * q * np.cumsum(r) / SR), n) * 2 * np.exp(-.5 * (F / wide) ** 2))[:len(x)]
def track(x, f0):
    """pitch of the main note over time against f0, smooth, 1 where it is too weak to tell"""
    z = ring(x, f0, .12 * f0); p = np.abs(z) ** 2; v = np.gradient(np.unwrap(np.angle(z))) * SR / 2 / np.pi; m = 1 << 10; h = np.hanning(m); s = lambda a: fftconvolve(a, h, 'same'); r = s(v * p) / (s(p) + 1e-30) / f0; j = np.flatnonzero(p > p.max() * 10 ** -3.5)[-1]; i = LEAD + 400; r[:i] = r[i]; r[j:] = np.median(r[max(i, j - 4000):j]) if j > i + 10 else 1; return np.clip(r, .94, 1.45), z, v
def fade(e, fl, t0, t1):
    """dB per second of an envelope between two moments, as long as it stands 8 dB over the floor"""
    i = np.arange(LEAD + int(t0 * SR), min(len(e), LEAD + int(t1 * SR)), 220); y = e[i]; low = np.flatnonzero(y < fl + 8); i = i[:low[0]] if len(low) else i
    return -np.polyfit(i / SR, e[i], 1)[0] if len(i) * 220 / SR > .6 * min(t1 - t0, .12) and len(i) > 8 else np.nan
def study(n, H, show=True):
    C = [cut(p, SEC) for p, *_ in H]; X = [c[0] for c in C]; lay = np.array([h[1] for h in H]); L = np.array([level(x) for x in X]); nat = n.split()[0] != 'naked'; g = L - np.sort(L)[-3:].mean() if nat else (lay - lay.max()) * 8.          # Naked Drums is levelled: 8 dB a layer is a guess, only its direction counts
    E = np.array([min(c[1], SEC) for c in C]); lt = LT[LT <= E.min() - .02]; T = np.array([table(x, lt) for x in X]); fl = floor([X[i] for i in np.argsort(L)[:4]], [E[i] for i in np.argsort(L)[:4]])[None, :, None] if nat else np.array([floor([x], [e]) for x, e in zip(X, E)])[:, :, None]
    ok = T > fl + 6; Y = np.where(ok, T - L[:, None, None], np.nan); use = g > -40; S = np.full(T.shape[1:], np.nan); er = S.copy()
    for b in range(S.shape[0]):
        for m in range(S.shape[1]): S[b, m], er[b, m], _ = line(g[use], Y[use, b, m])
    loud = [x for x, q in zip(X, g) if q > -12]; f, size = partials(loud); f0 = max((q for q in f if q < 260), key=lambda q: size[q]); hz = np.array(f); W = np.array(WIN); lev = np.full((len(X), len(f), len(W)), np.nan); dec = np.full((len(X), len(f), 2), np.nan); bend = np.full((len(X), len(W)), np.nan); now = bend.copy()
    for i, x in enumerate(X):
        rt, z, fi = track(x, f0)
        for j, q in enumerate(f):
            e = 20 * np.log10(np.abs(follow(x, q, rt, .06 * q if q == f0 else max(6., .025 * q))) + 1e-9); nf = e[LEAD + int((E[i] - .3) * SR):LEAD + int((E[i] - .05) * SR)].min() if E[i] > .9 else -120.; nf = min(nf, e.max() - 50)
            for k, (a, b) in enumerate(WIN):
                if b < E[i]: v = e[LEAD + int(a * SR):LEAD + int(b * SR)].mean(); lev[i, j, k] = v - L[i] if v > nf + 6 else np.nan
            dec[i, j] = fade(e, nf, .05, .25), fade(e, nf, .25, 1.)
        p = np.abs(z) ** 2
        for k, (a, b) in enumerate(WIN):
            s = slice(LEAD + int(a * SR), LEAD + int(b * SR))
            if b < E[i]: q = (fi[s] * p[s]).sum() / p[s].sum(); now[i, k] = 10 * np.log10(p[s].mean()); bend[i, k] = q if abs(np.log2(q / f0)) < .4 else np.nan
    out = dict(g=g, L=L, lay=lay, take=np.array([h[2] for h in H]), T=T, Y=Y, S=S, er=er, f=hz, size=np.array([size[q] for q in f]), f0=f0, lev=lev, dec=dec, bend=bend, now=now, lt=lt, fl=fl)
    if not show: return out
    d = lambda y: line(g[use], y[use]); hd = g > -5; sf = (g < -9) & (g > -22)
    print(f'\n=== {n}: {len(X)} hits, {len(set(lay))} layers, {np.ptp(g):.0f} dB' + ('' if nat else ' (guessed)') + f', main note {f0:.0f} Hz')
    print('  bands, extra dB per 10 dB SOFTER, by moment ' + ' '.join(f'{int(a * 1e3)}-{int(b * 1e3)}'.rjust(9) for a, b in zip(lt[:-1], lt[1:])))
    for b in range(len(FM)): print(f'   {EB[b]:5.0f}-{EB[b + 1]:<5.0f}'.ljust(45) + ' '.join('        .' if np.isnan(v) else f'{-10 * v:5.1f}±{10 * q:<3.1f}' for v, q in zip(S[b], er[b])) + '  | hard hits, dB under loudness ' + ' '.join('  .' if np.isnan(v) else f'{v:3.0f}' for v in np.nanmean(Y[hd, b], 0)))
    print('  notes: Hz (dB under the biggest) | level 60-100 ms, extra per 10 dB softer; at 260-420 ms | fade dB/s hard hits 50-250, 250-1000 ms -> soft hits | change of fade per 10 dB softer, %')
    for j, q in enumerate(f):
        r = [d(lev[:, j, k])[0] for k in (2, 5)]; q0 = [np.nanmedian(dec[hd, j, k]) for k in (0, 1)]; q1 = [np.nanmedian(dec[sf, j, k]) for k in (0, 1)]; c = [d(20 * np.log10(np.where(dec[:, j, k] > 0, dec[:, j, k], np.nan)))[0] for k in (0, 1)]
        print(f'   {q:6.1f} x{q / f0:4.2f} ({size[q]:4.0f}) | {-10 * r[0]:5.1f} {-10 * r[1]:5.1f} | {q0[0]:5.0f} {q0[1]:5.0f} -> {q1[0]:5.0f} {q1[1]:5.0f} | {100 * (10 ** (-10 * c[0] / 20) - 1):5.0f} {100 * (10 ** (-10 * c[1] / 20) - 1):5.0f}')
    rest = np.nanmedian(bend[:, 5:]); print(f'  pitch of the main note, cents over its rest ({rest:.1f} Hz), at ' + ' '.join(f'{int(a * 1e3)}-{int(b * 1e3)}' for a, b in WIN) + ' ms')
    for lab, k in (('loudest', g > -2.5), ('-3..-7', (g < -3) & (g > -7)), ('-8..-13', (g < -8) & (g > -13)), ('-14..-22', (g < -14) & (g > -22)), ('under -23', g < -23)):
        if k.sum() > 1: print(f'   {lab:10s} x{k.sum():<3d}' + ' '.join(f'{1200 * np.log2(v / rest):6.0f}' for v in np.nanmedian(bend[k], 0)))
    return out
if __name__ == '__main__':
    only = sys.argv[1].split(',') if len(sys.argv) > 1 else list(TOMS); f = TMP + '/toms_' + (only[0].replace(' ', '') if len(sys.argv) > 1 else 'all') + '.npz'; A = {}
    for n in only:
        for k, v in study(n, TOMS[n]).items(): A[n + '|' + k] = v
    np.savez(f, **A)
