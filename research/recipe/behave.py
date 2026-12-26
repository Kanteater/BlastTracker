"""Plays a recipe like a drum: velocity, natural variation and handles. All of it works on the recipe's numbers; the sound is then made from scratch.   (modifier-venv)
hit(r, kind, d, seed): d = dB of strike force above (+) or below (-) the hit the recipe was fitted to. kind = a setting from measure.py, or None = only louder or softer"""
import os, numpy as np
from engine import *
from bands import FM, MM, EB
import wires as W, tick as K, ring
OUT = os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/'; _B = dict(np.load(OUT + 'behaviour.npz')) if os.path.exists(OUT + 'behaviour.npz') else {}
_B['closed hat|slope'] = np.zeros((len(FM), len(MM))); _B['closed hat|slope'][-1] = .2          # soft hits lose 2 dB more per 10 dB over 8 kHz, as on open hats. The average of three real closed hats foretold a fourth worse than this (closed_two_ways.py, hats.md)
_B['closed hat|vary'] = np.array([[[float(b in p)] * len(MM) for b in range(len(FM))] for p in ((4, 5), (6,), (7,), (8,), (9,), (10,), (11,), (12,))]).reshape(8, -1)          # equal hits: every band by itself, 1 dB; the plugin has room for eight patterns
_B['tom|slope'] = -.1 * np.array([[0, 0, 0, .5, .5, .5]] * 2 + [[0, 0, 0, .5, .5, .5], [-1.6, -2.4, -1.7, 0, .3, 0], [-2.5, -1.7, 0, 0, 0, -.2], [-1.9, -2.8, -1.2, -.1, 0, -.1], [-2.7, -3.3, -3., -2.1, -1.8, -2.], [-4.6, -4.3, -3.7, -3.7, -3.8, -3.9], [-5.5, -4.3, -4.2, -4.7, -5., -4.8], [-5.7, -6., -5.7, -6., -6., -5.1], [-6.4, -6.7, -6.1, -5.5, -5.3, -4.1], [-6.1, -6., -5.1, -5.1, -4.6, -4.2], [-4.3, -5.5, -3.8, -4.3, -.2, .4]])          # extra dB per 10 dB softer, by band and moment (toms_settings.py, toms.md: nine drums of three kits)
_B['tom|vary'] = np.array([[[v * float(b in p)] * len(MM) for b in range(len(FM))] for p, v in (((0, 1, 2, 3, 4), .5), ((5, 6), 1.), ((7,), 1.5), ((8,), 1.5), ((9,), 1.5), ((10,), 1.5), ((11,), 1.5), ((12,), 1.5))]).reshape(8, -1)          # equal hits: the main note hardly moves, the click 1.5 dB, every band by itself
HOW = {'tom': dict(free=2.5, drop=.09, curve=7., tail=15.)}          # what else a kind of drum does its own way. free: dB by which every overtone goes its own way. drop: how the pitch drop follows the strength (log10 per dB; .04 for kicks). curve: the tone changes fast right under a hard hit and ever less below; dB that takes (0 = evenly). tail: how fast its tones fade at least after the part that was learned, dB/s (120 for the rest)
def felt(d, at, k):
    """d dB above or below a hit at `at` %, as the tone feels it: the same 20 dB over the whole range, but most of them right under a hard hit. 80 %, where most samples are, counts as hard; above it the tone goes on evenly"""
    b = lambda q: q if q > 0 else -20 * (1 - np.exp(q / k)) / (1 - np.exp(-20 / k)); h = min(0., .21 * (at - 80)); return b(d + h) - b(h) if k else d
def main_note(r):
    """the drum's main note, Hz: the lowest of the tones that carry nearly the most energy (within 6 dB). The first overtone of a tom can be as strong as its main note"""
    f = np.exp(num(r['lf'])); e = (num(r['c']) ** 2).sum(1) / np.exp(num(r['ld'])); return float(f[e > e.max() / 4].min()) if len(f) else 100.
def steady(r, c):
    """how freely each tone may go its own way, 0 - 1: one that carries much of the drum hardly more than the main note does, or the loudness would jump about. c: spots()"""
    e = 10 * np.log10((num(r['c']) ** 2).sum(1) / np.exp(num(r['ld'])) + 1e-30); g = np.array([e[c == k].max() for k in c]); return np.clip(.1 + (e.max() - g) / 12, 0, 1)
def slope(kind, r):
    """a behaviour's table for this drum. A tom's main note keeps its place wherever it is, so what is measured there goes for everything up to 1.6 times its pitch"""
    s = _B[kind + '|slope']
    if kind == 'tom': s = s.copy(); s[EB[1:] <= 1.6 * main_note(r)] = s[0]
    return s
def field(tab, f, t, stretch=1.):
    """a setting's table (band x moment) at any pitch and time. stretch: a sound that lives longer than a drum lives through the same story more slowly (the first 10 ms stay the strike)"""
    t = np.where(t < .01, t, .01 * (np.maximum(t, .01) / .01) ** (np.log(.15 / .01) / np.log(max(.15 * stretch, .011) / .01))); a = np.interp(np.log(np.maximum(f, 1)), np.log(FM), np.arange(len(FM))); b = np.interp(np.log(t + .002), np.log(MM + .002), np.arange(len(MM)))
    i = np.minimum(a.astype(int), len(FM) - 2); j = np.minimum(b.astype(int), len(MM) - 2); u = (a - i)[:, None]; v = (b - j)[None]; return (1 - u) * ((1 - v) * tab[i][:, j] + v * tab[i][:, j + 1]) + u * ((1 - v) * tab[i + 1][:, j] + v * tab[i + 1][:, j + 1])
def life(r):
    """how long a sound lives compared with a drum: the time by which 90 % of its energy is over, against 60 ms; never shorter than a drum"""
    e = np.cumsum(play(r) ** 2); return max(1., (np.searchsorted(e, .9 * e[-1]) - LEAD) / SR / .06)
def handles(r, tune=0., size=0., ring=1., bend=1., strike=1., noise=0., tone=0., sec=None, drive=0., crunch=1., clean=False, tail=120.):
    """tune: semitones, tones only. size: semitones, tones and noise together. ring: how much slower everything fades after the first 15 ms. bend: times the pitch drop. strike: times the length of the push (>1 softer beater, <1 harder). noise, tone: dB. drive: dB into the clipper. crunch: times coarser sampler steps. clean: no finish at all. tail: how fast tones fade at least after the end of the recording, dB/s"""
    r = {k: (v.clone() if torch.is_tensor(v) else v) for k, v in r.items()}; n0 = r['n']; n = LEAD + int((sec or (n0 - LEAD) / SR * max(1, min(ring, 2.5))) * SR); k0, k1 = knots(n0), knots(n); f = np.exp(num(r['lf'])); d = np.exp(num(r['ld'])); t1 = np.where(k1 < .015, k1, .015 + (k1 - .015) / ring); M = interp(t1, k0).T; past = np.maximum(t1 - (n0 - LEAD) / SR, 0); E0 = num(r['E']); j = k0 > .4 * k0[-1]; j[-2:] = True; u = k0[j] - k0[j].mean(); slope = lambda Q: (Q[:, j] @ u) / (u ** 2).sum(); fall = lambda q: np.minimum(q, -120.)          # after the end of the recording everything goes on fading as fast as it did last, at least 120 dB a second
    G = np.einsum('kj,jm->km', num(r['G']), M) - 8.686 * d[:, None] * (t1 - k1)[None]; G = G + (np.minimum(slope(num(r['G'])) - 8.686 * d, -tail) + 8.686 * d)[:, None] * past[None] if len(f) else G; E = np.einsum('bj,jm->bm', E0, M) + fall(slope(E0))[:, None] * past[None]; tau = math.exp(float(r['ltau'])); q = lambda F: np.clip(20 * np.log10(reach(F, tau * (strike - 1) / 2) if strike > 1 else reach(F, tau * strike) / reach(F, tau)), -60, 16)[:, None]          # softer = a layer of felt in between, which swallows more the higher it gets
    if size: E = np.array([np.interp(np.arange(len(FC)) - size / 4, np.arange(len(FC)), e) for e in E.T]).T
    r.update(G=T(G + tone + q(f)), E=T(E + noise + q(FC)), lf=r['lf'] + (tune + size) * math.log(2) / 12, ltau=r['ltau'] + math.log(strike), push=r['push'] / strike, lB=r['lB'] + math.log(max(bend, 1e-4)), n=n, **(dict(b=T(num(r['b']) @ interp(k1, k0).T)) if 'b' in r else {})); r = {k: v for k, v in r.items() if not (clean and k in FIN)}; r.update(dict(c=r['c'] * 10 ** (drive / 20), push=r['push'] * 10 ** (drive / 20), E=r['E'] + drive)); r.update(dict(rate=r['rate'] / crunch) if 'rate' in r else {}); return r
def dress(r, name, **k):
    """a cleanly fitted recipe with the finish that was read from its sample's file (single.py) put on afterwards; k: handles, such as drive and crunch"""
    return handles(dict(r, **{q: T(float(v)) for q, v in np.load(OUT + name + '_fin.npz').items() if q in FIN}), sec=(r['n'] - LEAD + .5) / SR, **k)
def choked(f, w, kt, first=.2, later=.25, note=.15):
    """dB per dB of strength that the ring loses on top: overtones right from the hit and more as they ring on, the main note only later on"""
    up = W.smooth((np.log2(f / w['f0']) - .12) / .25)[:, None]; low = (f > .8 * w['f0'])[:, None]; t = W.smooth((kt - .02) / .08)[None]; return low * (up * (first + later * t) + (1 - up) * note * t)
def tame(z, most=1.7):
    """random numbers without the rare extreme: no real drum ever deals one"""
    return most * np.tanh(z / most)
def spots(f, r):
    """which tones are one ringing spot of the head: the strongest takes everything within 4.5 %, then the strongest that is left, and so on"""
    e = np.hypot(*num(r['c']).T) ** 2 / np.exp(num(r['ld'])); g = np.full(len(f), -1); k = 0
    for i in np.argsort(-e):
        if g[i] < 0: g[(g < 0) & (np.abs(np.log(f / f[i])) < .045)] = k; k += 1
    return g
def top(p):
    """how far a strength (%) reaches into the loudest hits, dB: nothing up to about 75 %"""
    return .21 * 2.5 * np.logaddexp(0, (p - 76) / 2.5)
def snap(f, kt, w):
    """what the loudest hits do on top, dB per dB of top(): the stick's crack grows faster and the wires right after it hardly grow (15 of 16 real snares; how much differs)"""
    s = W.smooth((kt - w['on']) / .006 + .5)[None]; o = W.own(f)[:, None]; up = .85 / (1 + (2000 / f) ** 4)[:, None]; dip = .75 * (1 - W.smooth((np.maximum(kt, w['on']) - .035) / .045))[None]; return up * (o + (1 - o) * (1 - s)), -dip * np.ones((len(f), 1)), up * (1 - s) - o * dip * s
def hit(r, kind=None, d=0., seed=0, vary=1., amount=1., stretch=None, square=0, parts=False, waves=(0.,), follow=1., w=None, wires=0., loose=1., rattle=1., free=None, choke=1., loud=.5, at=80., click=None, typical=None, slide=0., gate=None, release=.1):
    """click: the stick's click found by tick.read() (None = the crack is all hiss). typical: dB for every tone found by ring.typical(). slide: how far the overtones slide down in pitch as they ring, as a share of the pitch on a hit at 100 %; it goes with the force squared, as the tension of a head does. What the fitted hit had is in the recipe already, so this only adds the difference. loud: how much the loudest hits of a snare crack instead of hiss (0 = like all others). at: how hard the hit was that the recipe was fitted to, %. choke: how much more than the rest of the drum a snare's overtones go away on soft hits (0 = not at all). w: the snare wires found by wires.read(); wires: their level, dB (None = off); loose: how long they rattle on; gate: when they are shut off, s after the strike (None = never), release: how long that takes; rattle: how deep they pulse. free: dB by which every overtone goes its own way from hit to hit, the main note stays (2 for snares, 0 for the rest). square: this many of the strongest tones become (rounded) square waves. follow: 1 = the pitch drop shrinks on softer hits (drums), 0 = always the same drop (drum machines). waves: more than one strike, s after each other (a flam, a clap)"""
    how = HOW.get(kind, {}); rng = np.random.default_rng(seed); n = r['n']; kt = knots(n); f = np.exp(num(r['lf'])); st = life(r) if stretch is None and kind else (stretch or 1.); y = np.zeros(n); z = np.zeros(n)
    for t0 in waves:
        tab = np.zeros((len(FM), len(MM)))
        if kind: z_ = rng.standard_normal(len(_B[kind + '|vary'])); pat = ((tame(z_) if 'snare' in kind else z_) @ _B[kind + '|vary']).reshape(tab.shape) if vary else 0; tab = amount * felt(d, at, how.get('curve', 0)) * slope(kind, r) + vary * pat
        still = tab.copy()
        if w and vary and kind: still -= (1 - np.interp(np.log2(FM / w['f0']), [-1, -.5, .5, 1], [1, .3, .3, 1]))[:, None] * vary * pat          # a snare's main note is the steadiest thing about it
        own = tab.copy(); own[:, 0] = own[:, 1]          # the wires' own story starts when they do, not at the strike
        fr = how.get('free', 2.5 if kind and 'snare' in kind else 0.) if free is None else free; go = np.zeros(len(f))
        if fr and vary and len(f): c = spots(f, r); f0 = w['f0'] if w else main_note(r) if how else f[np.argmax(np.hypot(*num(r['c']).T))]; go = (fr * vary * tame(rng.standard_normal(c.max() + 1)))[c]; go *= W.smooth(np.abs(np.log2(f / f0)) / .4 - .25) * (steady(r, c) if how else 1.)          # tones close together move as one
        dG = d + go[:, None] + field(still, f, kt, st) if len(f) else np.zeros((0, len(kt))); dE = d + field(tab, FC, kt, st); tau = torch.exp(r['ltau']) * 10 ** (-d / 120) * (math.exp(.05 * vary * rng.standard_normal()) if kind else 1)          # contact time ~ force^(-1/6), Hertz
        if typical is not None and len(f): dG = dG + np.pad(typical, ((0, 0), (0, max(0, len(kt) - typical.shape[1]))), mode='edge')[:, :len(kt)]
        if w and kind and choke:          # wires that lie still on the head choke its ring; a hard hit throws them off (the same drum without wires rings alike at any strength)
            g = d * choke * choked(np.r_[f, FC], w, kt); dG = dG + g[:len(f)]; dE = dE + g[len(f):] * (1 - W.own(FC))[:, None]
        x = loud * (top(at + d / .21) - top(at)) if w and kind else 0.; crack, hiss = 0., 0.
        if x: crack, hiss, both = snap(np.r_[f, FC], kt, w); dG = dG + x * both[:len(f)]; crack, hiss = x * crack[len(f):], x * hiss[len(f):]
        squeeze = W.grip(r, w, loose, 10 ** (.0106 * x)) if w and loose != 1 else 0.          # the decay knob: one curve for all of the wires, so their colour stays
        if w and (wires != 0 or loose != 1) and len(f):          # tones up in the wires' range are wires too, once they have started
            k0 = W.smooth((kt - w['on']) / .006 + .5); dG = dG + ((-35. if wires is None else wires) + squeeze) * W.own(f)[:, None] * k0
            if wires is None: q = num(r['G']) - 8.686 * np.exp(num(r['ld']))[:, None] * kt[None]; q0 = np.array([np.interp(w['on'], kt, v) for v in q])[:, None]; dG = dG + .7 * np.clip(q0 - q, 0, 80) * k0 * np.exp(-(np.log2(f / w['f0']) / .3) ** 4)[:, None]          # without wires to shake, the main note rings much longer (measured)
        with torch.no_grad():
            Y = num(tones(r, n, T(dG), tau, 10 ** (how.get('drop', .04) * d * follow), each=True, glide=None if not slide else (T(slide * (10 ** (.1 * (d + .21 * (at - 100))) - 10 ** (.021 * (at - 100))) * W.smooth((np.log2(f / (w["f0"] if w else f.min())) - .12) / .25)), 12.))) if len(f) else np.zeros((1, n))          # the bend follows the force with the power .8 (measured on kicks; toms: HOW)
            if square:
                for k in np.argsort(-(Y ** 2).sum(1))[:square]: a = np.sqrt(np.maximum(np.convolve(Y[k] ** 2, np.ones(441) / 441, 'same') * 2, 1e-12)); Y[k] = a * np.tanh(5 * Y[k] / a) * .8
            if w and gate is not None and len(f): Y = Y * 10 ** (W.own(f)[:, None] * W.shut((np.arange(n) - LEAD) / SR, gate, release)[None] / 20)
            a = Y.sum(0) + 10 ** (d / 20) * num(push(r, n, tau))
        if click: a = a + K.play(click, n, d + field(tab, K.CF, np.array([click['at']]), st)[:, 0] + (x * snap(K.CF, np.array([click['at']]), w)[2][:, 0] if w and kind else 0.)); dE = dE + W.curve(click, 'bed', len(kt))
        if w is None: b = noise(r, n, rng, dE)
        else:
            g0, g1 = W.gates(r, w, n, rng, d + .21 * (at - 80), vary, loose, rattle); b = noise(r, n, rng, dE + crack + W.curve(w, 'crack', len(kt)), g0)
            if wires is not None: b = b + noise(r, n, rng, d + field(own, FC, kt, st) + hiss + W.curve(w, 'wire', len(kt)) + W.fade(r, w, 10 ** (.0106 * x) * math.exp(.04 * vary * rng.standard_normal())) + wires + squeeze, g1 if gate is None else g1 * 10 ** (W.shut((np.arange(n) - LEAD) / SR, gate, release) / 20))
        s = int(t0 * SR); y[s:] += a[:n - s]; z[s:] += b[:n - s]
    return finished(r, y, z, d, parts)
def level(x): return 10 * np.log10((x[LEAD:LEAD + int(.08 * SR)] ** 2).mean() + 1e-14)
