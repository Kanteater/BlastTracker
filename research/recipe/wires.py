"""Snare wires: finds them in a recipe and plays them as a part of their own.   (modifier-venv)
The strike's own crack comes first; the wires can only answer once the other head has moved, some 10 ms later. Up high, everything from then on is theirs (measured on the same drum with its wires on and off).
They bounce: only every second swing of the drum throws them, so their hiss pulses at half the drum's pitch, at the same moment on every hit. Then they settle and only hiss: after some 40 ms on soft hits, 120 ms on the hardest. The pulse is as deep on soft hits as on hard ones (Dynamic Percussion and Naked Drums)."""
from engine import *
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def stop(s):
    """when the rattle settles (s). s: strength of the hit against one at 80 %, dB"""
    return .087 * 10 ** (.038 * s)
def alive(t, s): return 1 / (1 + (np.maximum(t, 0) / stop(s)) ** 8)
def read(r, x=None, at=80.):
    """r: a recipe. x: its recording, for the rattle. at: how hard the recorded hit was, %. Gives: on = when they start (s), f0 = the drum's note, half = the rattle's pitch, depth and phase of the rattle"""
    f = np.exp(num(r['lf'])); a = np.hypot(*num(r['c']).T) * reach(f, math.exp(float(r['ltau']))) / np.sqrt(np.exp(num(r['ld']))); k = (f > 75) & (f < 450); f0 = float(f[k][np.argmax(a[k])]) if k.any() else 190.
    t = np.arange(.001, .06, .00025); P = 10 * np.log10((10 ** ((num(r['E']) @ interp(t, knots(r['n'])).T) / 10) * swell(t))[FC > 2400].sum(0) + 1e-14); i = np.flatnonzero((t > .003) & (t < .016)); j = i[np.argmin(P[i])]; late = P[j:].max(); on = .009
    if late > P[j] + 2: on = float(t[j:][np.argmax(P[j:] > (P[j] + late) / 2)])          # a dip and a second rise: halfway up it
    w = dict(on=on, f0=f0, half=f0 / 2, depth=0., phase=0.)
    if x is not None:
        from bands import SR as _; n = len(x); F = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(np.fft.rfft(x) * smooth((np.log2(np.maximum(F, 1) / 3000)) / .1 + .5) * smooth(np.log2(12000 / np.maximum(F, 1)) / .1 + .5), n) ** 2; u = lambda v: uniform_filter1d(v, int(.03 * SR)); a, b = LEAD + int(.015 * SR), LEAD + int(.115 * SR); q = (y / (u(u(y)) + 1e-16))[a:b]; h = np.hanning(b - a); q = q / (q * h).sum() * h.sum(); tt = (np.arange(a, b) - LEAD) / SR
        hz = np.linspace(.47, .53, 13) * f0; z = np.array([2 * ((q - 1) * h * np.exp(-2j * math.pi * v * tt)).sum() / h.sum() for v in hz]); j = int(np.argmax(np.abs(z))); d = math.sqrt(max(abs(z[j]) ** 2 - .13 ** 2, 0))          # .13: what plain hiss reads, looking at the best of these pitches
        if d > .1: w.update(half=float(hz[j]), depth=min(.6, d * h.sum() / (h * alive(tt, .21 * (at - 80))).sum()), phase=float(np.angle(z[j])))
        # the moment they start, and the short gap before it, straight from the recording: the noise curves of a recipe are too slow for that
        e = 10 * np.log10(uniform_filter1d(y, 88) + 1e-14); g = lambda s: LEAD + int(s * SR); late = float(np.median(e[g(.016):g(.028)])); half = (e[g(.004):g(.015)].min() + late) / 2; q = np.flatnonzero(e[g(.004):g(.02)] < half); hi = g(.004) + (int(q[-1]) if len(q) else 0); lo = max(g(.004), hi - 176); lo += int(np.argmin(e[lo:hi + 1]))          # the last quiet moment before they go on for good
        if late > e[lo] + 4:
            w['on'] = (hi - LEAD) / SR; k = knots(r['n']); E = num(r['E']); own_ = own(FC)[:, None]; X = np.fft.rfft(x); tone = num(tones(r, n) + push(r, n)); D = np.fft.rfft(x - tone); C = Clock(n); f = np.linspace(0, SR / 2, 8193); unit = weights(f).mean(1); q = np.array([uniform_filter1d(np.fft.irfft(D * C.W[b], n) ** 2, 66) for b in range(len(FC))]) / unit[:, None]
            q = np.array([q[max(0, b - 1):b + 2].mean(0) for b in range(len(FC))]); L = lambda s: 10 * np.log10(q[:, g(s)] + 1e-14); gap = np.minimum(L((lo - LEAD) / SR), E[:, np.searchsorted(k, .005)]); crack = E.copy(); wire = E.copy()
            for i, t_ in enumerate(k):
                if .002 < t_ < (lo - LEAD) / SR: crack[:, i] = np.minimum(E[:, i], L(t_) + 1)
                if t_ >= (lo - LEAD) / SR: crack[:, i] = np.minimum(E[:, i], gap - 400 * (t_ - (lo - LEAD) / SR))
            j = int(np.searchsorted(k, w['on'] + .0015)); wire[:, :j] = E[:, j:j + 1]; w.update(crack=(crack - E) * own_, wire=(wire - E) * own_, gap=float(late - e[lo]))
    return w
def own(f):
    """how much of the sound at the pitch f is the wires', once they have started: the same drum with its wires on against off"""
    return 1 / (1 + (1250 / f) ** 8)
def curve(w, name, m):
    """a stored correction, dB (band x knot), made to fit a sound with m knots"""
    v = w.get(name); return 0. if v is None else np.pad(v, ((0, 0), (0, max(0, m - v.shape[1]))), mode='edge')[:, :m]
def gates(r, w, n, rng, s=0., vary=1., loose=1., rattle=1.):
    """volume curves (band x sample) for the rest of the noise and for the wires. s: strength against a hit at 80 %, dB. loose: how much longer they rattle on; their fade itself is changed in fade()"""
    t = (np.arange(n) - LEAD) / SR; on = w['on'] + 4e-4 * vary * rng.standard_normal(); o = own(FC)[:, None] * smooth((t - on) / .002 + .5)[None]; m = min(.95, w['depth'] * rattle * math.exp(.25 * vary * rng.standard_normal())) * alive(t, s); g = np.sqrt(o * (1 + m * np.cos(2 * math.pi * w['half'] * t + w['phase'] + .2 * vary * rng.standard_normal()))[None]); return np.sqrt(1 - o), g
def shut(t, gate, release=.1):
    """dB by which a gate closes the wires from the moment `gate` on (s after the strike; None = never): they hold, then drop quickly instead of fading in a straight line. release: how long they take to drop by 40 dB (s), which is about gone; the longer, the rounder its corner too"""
    return np.zeros_like(t) if gate is None else -np.minimum(3.2 * np.logaddexp(0, (t - gate) / (.08 * release)), 90.)
def grip(r, w, loose, own_=1.):
    """what fade() does to the wires as a whole, dB at the knots, against own_ (how much longer this hit's rattle on anyway)"""
    E = num(r['E']) + curve(w, 'wire', len(knots(r['n']))); P = lambda l: 10 * np.log10((10 ** ((E + fade(r, w, l)) / 10) * own(FC)[:, None]).sum(0) + 1e-30); return P(loose * own_) - P(own_)
def fade(r, w, loose):
    """extra dB at the knots that makes the wires (only them) live longer or shorter"""
    k = knots(r['n']); k1 = np.where(k < w['on'], k, w['on'] + (k - w['on']) / loose); E = num(r['E']); past = np.maximum(k1 - k[-1], 0); j = k > .4 * k[-1]; j[-2:] = True; u = k[j] - k[j].mean(); return E @ interp(k1, k).T + np.minimum((E[:, j] @ u) / (u ** 2).sum(), -120.)[:, None] * past[None] - E
