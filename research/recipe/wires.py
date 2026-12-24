"""Snare wires: finds them in a recipe and plays them as a part of their own.   (modifier-venv)
The strike's own crack comes first; the wires can only answer once the other head has moved, some 10 ms later. Up high, everything from then on is theirs (measured on the same drum with its wires on and off).
They bounce: on hard hits only every second swing of the drum throws them, so their hiss pulses at half the drum's pitch, at the same moment on every hit."""
from engine import *
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def read(r, x=None):
    """r: a recipe. x: its recording, for the rattle. Gives: on = when they start (s), f0 = the drum's note, half = the rattle's pitch, depth and phase of the rattle"""
    f = np.exp(num(r['lf'])); a = np.hypot(*num(r['c']).T) * reach(f, math.exp(float(r['ltau']))) / np.sqrt(np.exp(num(r['ld']))); k = (f > 110) & (f < 450); f0 = float(f[k][np.argmax(a[k])]) if k.any() else 190.
    t = np.arange(.001, .06, .00025); P = 10 * np.log10((10 ** ((num(r['E']) @ interp(t, knots(r['n'])).T) / 10) * swell(t))[FC > 2400].sum(0) + 1e-14); i = np.flatnonzero((t > .003) & (t < .016)); j = i[np.argmin(P[i])]; late = P[j:].max(); on = .009
    if late > P[j] + 2: on = float(t[j:][np.argmax(P[j:] > (P[j] + late) / 2)])          # a dip and a second rise: halfway up it
    w = dict(on=on, f0=f0, half=f0 / 2, depth=0., phase=0.)
    if x is not None:
        from bands import SR as _; n = len(x); F = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(np.fft.rfft(x) * smooth((np.log2(np.maximum(F, 1) / 3000)) / .1 + .5) * smooth(np.log2(12000 / np.maximum(F, 1)) / .1 + .5), n) ** 2; u = lambda v: uniform_filter1d(v, int(.03 * SR)); a, b = LEAD + int(.015 * SR), LEAD + int(.115 * SR); q = (y / (u(u(y)) + 1e-16))[a:b]; h = np.hanning(b - a); q = q / (q * h).sum() * h.sum(); tt = (np.arange(a, b) - LEAD) / SR
        hz = np.linspace(.47, .53, 13) * f0; z = np.array([2 * ((q - 1) * h * np.exp(-2j * math.pi * v * tt)).sum() / h.sum() for v in hz]); j = int(np.argmax(np.abs(z))); d = math.sqrt(max(abs(z[j]) ** 2 - .13 ** 2, 0))          # .13: what plain hiss reads, looking at the best of these pitches
        if d > .1: w.update(half=float(hz[j]), depth=d, phase=float(np.angle(z[j])))
    return w
def own(f):
    """how much of the sound at the pitch f is the wires', once they have started: the same drum with its wires on against off"""
    return 1 / (1 + (1250 / f) ** 8)
def gates(r, w, n, rng, d=0., vary=1., loose=1., rattle=1.):
    """volume curves (band x sample) for the rest of the noise and for the wires. loose: how much longer they rattle on; their fade itself is changed in fade()"""
    t = (np.arange(n) - LEAD) / SR; on = w['on'] + 4e-4 * vary * rng.standard_normal(); o = own(FC)[:, None] * smooth((t - on) / .003 + .5)[None]; m = min(.95, w['depth'] * rattle * 10 ** (.045 * d) * math.exp(.25 * vary * rng.standard_normal())); g = np.sqrt(o * (1 + m * np.cos(2 * math.pi * w['half'] * t + w['phase'] + .2 * vary * rng.standard_normal()))[None]); return np.sqrt(1 - o), g
def fade(r, w, loose):
    """extra dB at the knots that makes the wires (only them) live longer or shorter"""
    k = knots(r['n']); k1 = np.where(k < w['on'], k, w['on'] + (k - w['on']) / loose); E = num(r['E']); past = np.maximum(k1 - k[-1], 0); j = k > .4 * k[-1]; j[-2:] = True; u = k[j] - k[j].mean(); return E @ interp(k1, k).T + np.minimum((E[:, j] @ u) / (u ** 2).sum(), -120.)[:, None] * past[None] - E
