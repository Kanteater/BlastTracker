"""A cymbal from two real hits, a hard and a soft one; every strength between is worked out.   (bp-venv; sets.json from cymbals.py)
python cymbals_two.py try <name> ...   -> how close to the real hits between, which it never saw      python cymbals_two.py page -> ../listen/Soft cymbals.html
How it works: hats_two.py. Tried and taken out: holding every band at the halfway loudness in the middle. No closer."""
import warnings; warnings.filterwarnings('ignore')
import sys, os, numpy as np, hats_open as O, cymbals as Q, toms_sets as TS
from bands import SR, LEAD, level; from toms_sets import cut
from hats_two import two, between, cutto
def load(n):
    if n in Q.SETS: X, L, i = Q.real(n)
    else: X = [cut(p, 5.)[0] for p, _, _ in TS.HATS[n]]; L = np.array([level(x) for x in X]); o = np.argsort(L)[::-1]; i = o[len(o) // 6]
    R = L - L[i]; return X, R, i, int(np.argmin(np.where(R > -21, R, 99)))          # the softest hit within the plugin's range (0 to 100 % = 21 dB); softer ones pull the middle the wrong way
def learn(x): return O.learn(cutto(x))
def even(y): return y * 10 ** (-level(y) / 20)
# how close: sixths of an octave at four moments, loudness evened out; and how much of a hit is its 12 strongest notes
_N = 1 << 16; _F = np.fft.rfftfreq(_N, 1 / SR); _E = 200 * 2 ** np.arange(0, 6.51, 1 / 6); _I = [(_F >= a) & (_F < b) for a, b in zip(_E[:-1], _E[1:])]
def sp(y, a, b): s = y[LEAD + int(a * SR):LEAD + int(b * SR)]; s = np.pad(s, (0, max(0, int((b - a) * SR) - len(s)))); w = np.hanning(len(s)); return np.abs(np.fft.rfft(s * w, _N)) ** 2 / (w ** 2).sum()
def prof(y): P = np.array([[10 * np.log10(S[k].sum() + 1e-16) for k in _I] for S in (sp(y, a, b) for a, b in ((.03, .33), (.3, .7), (.8, 1.3), (1.5, 2.)))]); return P - 10 * np.log10((10 ** (P[0] / 10)).sum())
def off(a, b): A, B = prof(a), prof(b); return np.abs(A - B)[B > B.max() - 40].mean()
def ringing(y, n=12):
    s = sp(y, .03, .53); s[(_F < 200) | (_F > 18000)] = 0; t = s.sum(); o = 0
    for _ in range(n): m = np.abs(_F - _F[s.argmax()]) < 6; o += s[m].sum(); s[m] = 0
    return 100 * o / t
if __name__ == '__main__' and sys.argv[1] == 'try':
    for n in sys.argv[2:]:
        X, R, i, j = load(n); h = learn(X[i]); lo = R[j]; mid = [k for k in np.argsort(R)[::-1] if k not in (i, j) and -21 < R[k] < -3]; mid = [mid[k] for k in sorted(set(np.linspace(0, len(mid) - 1, 5).astype(int)))]
        say = [f'today {np.mean([off(O.hit(h, R[k], 3), X[k]) for k in mid]):.1f}', f'volume only {np.mean([off(X[i], X[k]) for k in mid]):.1f}']
        r = two(X[i], X[j]); say.append(f'two hits {np.mean([off(between(r, R[k] / lo, 3), X[k]) for k in mid]):.1f}')
        Y = [between(r, R[k] / lo, 3) for k in mid]; print(f'{n}: {r["both"]} in both, {len(r["N"])} kept | hits between: ' + ', '.join(say) + f' | softest {off(between(r, 1, 3), X[j]):.1f}, hard {off(between(r, 0, 3), X[i]):.1f} | ringing at ' + ', '.join(f'{R[k]:.0f} dB: real {ringing(X[k]):.0f} ours {ringing(y):.0f}' for k, y in zip(mid, Y)) + f', {lo:.0f} dB: real {ringing(X[j]):.0f} ours {ringing(between(r, 1, 3)):.0f}', flush=True)
if __name__ == '__main__' and sys.argv[1] == 'page':
    import shell as W; from shell import clip, row, B, card, save, wav; from slap import kweight
    NAME = dict(splash='Splash', ride='Ride, 22 inch', crash='Crash, 17 inch'); MID = dict(splash=-9., ride=-12., crash=-7.); D = {}
    def fade(y, sec): y = y[:LEAD + int(sec * SR)].copy(); m = min(len(y), int(.4 * SR)); y[-m:] *= np.linspace(1, 0, m) ** 1.5; return y
    for n in NAME:
        X, R, i, j = load(n); D[n] = (X, R, i, j, learn(X[i]), two(X[i], X[j]))
    def voices(n):
        X, R, i, j, h, r = D[n]; near = lambda d: int(np.argmin(np.abs(R - d) + 99 * (R > 1)))
        return dict(x=lambda d, k=1: X[near(d)], y=lambda d, k=1: between(r, R[near(d)] / R[j], k), b=lambda d, k=1: O.hit(h, R[near(d)], k), v=lambda d, k=1: X[i]), near
    T = dict(x='Real', y='From two hits', b='From one hit (plugin now)', v='Recording, volume only')
    for n in NAME:
        X, R, i, j, h, r = D[n]; f, near = voices(n); one = lambda sec, d, w: row(sec, NAME[n], *[B(T[v], clip(f'{n}:{v}:{near(d)}', f[v](d), R[near(d)])) for v in w])
        one('soft', R[j], 'xyb'); one('mid', MID[n], 'xyb'); one('hard', 0., 'xyb'); steps = np.linspace(0, R[j], 5); print(n, 'levels', [round(R[near(d)]) for d in steps])
        row('run', NAME[n], *[B(T[v], [clip(f'{n}:{v}:{near(d)}:s', fade(f[v](d), 1.6), R[near(d)]) for d in steps], 1.3) for v in 'xybv'])
    kick, sn = np.load(W.OUT + 'groove.npy'), np.load(W.OUT + 'snare.npy'); unit = lambda x: x[LEAD - 90:] / kweight(np.r_[x[LEAD - 90:], np.zeros(20000)]); st = 60 / 92 / 4; LO = {}
    ride = [(q, 'ride', -4 if q % 8 == 0 else -21 if q % 2 else -12) for q in range(32) if q % 2 == 0 or q % 8 == 3]; swell = [(q, 'crash', -12 + 12 * q / 15) for q in range(0, 16, 2)] + [(16, 'crash', 0.), (22, 'splash', -20.), (24, 'splash', -16.), (26, 'splash', -9.), (28, 'splash', 0.)]
    for q, C, kk, ss in (('ride', ride, [(0, 1), (7, .6), (10, .8), (16, 1), (26, .8)], [(4, .9), (12, 1), (20, .9), (28, 1)]), ('swell', swell, [(0, .5), (16, 1.1)], [])):
        V = []
        for v in 'yxb':
            N = int(32 * st * SR); y = np.zeros(N)
            for a, w in [(a, 1.5 * g * unit(kick)) for a, g in kk] + [(a, 1.3 * g * unit(sn)) for a, g in ss] + [(a, .9 * 10 ** (d * .6 / 20) * unit(voices(n)[0][v](d, 10 + z))) for z, (a, n, d) in enumerate(C)]: k = int(a * st * SR); np.add.at(y, np.arange(k, k + len(w)) % N, w)
            V.append(y)
        m = max(np.abs(y).max() for y in V); LO[q] = [wav(y / m * .9) for y in V]
    save('Soft cymbals', f'''<h1>Soft cymbals</h1><p class="u">BlastTracker, lab version. Not in the plugin yet. Use headphones, and start quiet.</p>
<p><b>From two hits</b> learned one hard and one soft real hit; no recording plays. <b>From one hit</b> is how the plugin works now.</p>
<p><label><input type="radio" name="g" value="0" checked> Same loudness, to compare the sound</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. The softest hit</h2><p>It learned from this one.</p>{card('soft')}
<h2>2. In between</h2><p>It has never heard these. This is the real test.</p>{card('mid')}
<h2>3. Hard to soft</h2><p>Five hits each.</p>{card('run')}
<h2>4. In a beat</h2><div class="card"><div class="row"><b>Play</b><button data-l="ride">Ride with accents</button><button data-l="swell">Crash swell, then splashes</button></div><div class="row"><b>Cymbals</b><button data-w="0" aria-pressed="true" class="pick">From two hits</button><button data-w="1" aria-pressed="false">Real</button><button data-w="2" aria-pressed="false">From one hit</button><button id="halt">Stop</button></div><p class="u">Change it while it plays. The soft hits are turned up a bit so you can hear them.</p></div>
<h2>5. The hard hit</h2>{card('hard')}
''', LO)
