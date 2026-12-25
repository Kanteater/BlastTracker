"""The stick's click: the first millisecond of a hit.   (modifier-venv)
Real snares start with one very short pulse, nearly the same in every take. Hiss can't do that: a band of noise needs time to build up, and comes out different every time. So the click is a part of its own:
a pulse made from ten loudness values over pitch (700 Hz - 16 kHz), as tight as those values allow (minimum phase). The hiss of the crack only does what comes after it."""
from engine import *
CF = 700. * 2 ** (np.arange(10) / 2); NF = 2048; _F = np.fft.rfftfreq(NF, 1 / SR); WIN = int(.0024 * SR)
def pulse(db):
    """ten loudness values (dB) -> the pulse, and where its peak is"""
    v = np.interp(np.log2(np.maximum(_F, 1)), np.log2(CF), db) - 24 * np.clip(np.log2(CF[0] / np.maximum(_F, 1)), 0, 8) - 30 * np.clip(np.log2(np.maximum(_F, 1) / CF[-1]), 0, 2); L = np.maximum(v, v.max() - 90) * math.log(10) / 20; c = np.fft.irfft(L, NF); c[1:NF // 2] *= 2; c[NF // 2 + 1:] = 0; p = np.fft.irfft(np.exp(np.fft.rfft(c)), NF); return p, int(np.argmax(np.abs(p[:200])))
def _seg(y, a): h = np.hanning(WIN); return np.abs(np.fft.rfft(y[a - WIN // 2:a - WIN // 2 + WIN] * h, NF)) ** 2
def _band(S): return np.array([S[(_F > c * 2 ** -.25) & (_F < c * 2 ** .25)].mean() for c in CF])
def read(r, x, w=None):
    """from a recipe and its recording: at = when the click comes (s), db = its ten values, bed = what is taken off the hiss under it (dB, band x knot)"""
    n = len(x); D = x - num(tones(r, n) + push(r, n)); F = np.fft.rfftfreq(n, 1 / SR); hp = lambda q: np.fft.irfft(np.fft.rfft(q) * np.clip(np.log2(np.maximum(F, 1) / 1000) + .5, 0, 1), n); e = uniform_filter1d(hp(x) ** 2, 13); a = LEAD - 20 + int(np.argmax(e[LEAD - 20:LEAD + 220])); at = (a - LEAD) / SR
    after = np.mean([_band(_seg(D, a + int(s * SR))) for s in (.0024, .003, .0036)], 0); mine = _band(_seg(D, a)); db = 10 * np.log10(np.maximum(mine - after, mine * .05) + 1e-16)
    p, k = pulse(db); q = np.zeros(n); q[a - k:a - k + 400] = p[:400]; db = db + np.clip(10 * np.log10(np.maximum(mine - after, mine * .05) / (_band(_seg(q, a)) + 1e-30)), -8, 25); db = np.convolve(np.pad(db, 1, mode='edge'), [.25, .5, .25], 'valid')          # what the window eats is put back; no deep holes
    C = Clock(n); kt = knots(n); E = num(r['E']); unit = weights(np.linspace(0, SR / 2, 8193)).mean(1); f = np.fft.rfft(D); lev = np.array([10 * np.log10((np.fft.irfft(f * C.W[b], n)[a + int(.0016 * SR):a + int(.0042 * SR)] ** 2).mean() / unit[b] + 1e-14) for b in range(len(FC))])
    k0 = kt <= at + .0015; own = np.clip(np.log2(FC / 800) + .5, 0, 1)[:, None]; bed = np.where(k0[None], np.minimum(lev[:, None] - E, 0), 0) * own - np.where(kt < at - .0004, 6, 0)[None] * own; return dict(at=at, db=db, bed=bed)
def play(c, n, gain=0., t0=0.):
    """gain: dB at the ten pitches. The click is lined up by the peak it has without them: a pulse with two peaks nearly the same height would jump about otherwise"""
    p = pulse(c['db'] + gain)[0]; k = pulse(c['db'])[1]; y = np.zeros(n); a = LEAD + int(round((c['at'] + t0) * SR)) - k; m = min(400, n - a); fade = np.r_[np.ones(300), np.linspace(1, 0, 100)]; y[max(a, 0):a + m] = (p[:400] * fade)[max(0, -a):m]; return y

EDGE = [1000, 2000, 4000, 8000, 16000]
def attack(X):
    """the strike of some takes in half-ms steps, for four octaves: how high the spike is, how loud it is 1 - 4 ms later (dB against each take's own loudness). The spike is looked for within half a millisecond only: later on the wires can be louder than the stick"""
    o = np.zeros((4, 24)); st = (np.arange(24) * .0005 - .002) * SR
    for x in X:
        x = np.asarray(x, float); x = x / np.sqrt((x[LEAD:LEAD + int(.08 * SR)] ** 2).mean()); y = x[:LEAD + 1500] * np.r_[np.ones(LEAD + 1300), np.linspace(1, 0, 200)]; Y = np.fft.rfft(y, 4096); F = np.fft.rfftfreq(4096, 1 / SR)
        for b in range(4): e = np.convolve(np.fft.irfft(Y * ((F > EDGE[b]) & (F < EDGE[b + 1])), 4096) ** 2, np.ones(22) / 22, 'same'); a = LEAD - 60 + int(np.argmax(e[LEAD - 60:LEAD + 260])); o[b] += e[(a + st).astype(int)]
    o /= len(X); return 10 * np.log10(o[:, 3:6].max(1) + 1e-12), 10 * np.log10(o[:, 6:13].mean(1) + 1e-12)
def tune(c, takes, play_hits, rounds=8):
    """turns the click and the hiss right after it up and down until the strike is as sharp as in the recordings. play_hits(c) gives some hits of the recipe with this click"""
    want = attack(takes); c = dict(c); lo = c['db'].max() - 45; bed0 = c['bed'].copy(); aft = np.zeros(4); mid = np.log2(np.sqrt(np.array(EDGE[1:]) * EDGE[:-1])); best = (1e9, c)
    for k in range(rounds + 1):
        got = attack(play_hits(c)); up, low = want[0] - got[0], want[1] - got[1]; miss = np.abs(up).mean() + .5 * np.abs(low).mean()
        if miss < best[0]: best = (miss, dict(c), up, low)
        if k == rounds: break
        c['db'] = np.maximum(c['db'] + np.interp(np.log2(CF), mid, np.clip(.8 * up, -4, 4)), lo); aft = np.clip(aft + np.clip(.7 * low, -3, 3), -12, 12); kt = KT[:c['bed'].shape[1]] - c['at']; w = np.interp(kt, [0, .001, .0045, .009], [0, 1, 1, 0]); c['bed'] = bed0 + np.interp(np.log2(FC), mid, aft)[:, None] * w[None] * np.clip(np.log2(FC / 800) + .5, 0, 1)[:, None]
    return best
