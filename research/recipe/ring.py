"""One hit of a drum is never quite the typical one: an overtone may ring 10 dB louder than usual. Where a kit has several takes, this finds what to add to every tone so that the recipe rings like their average.   (modifier-venv)"""
from engine import *
C = np.array([.012, .02, .03, .045, .065, .09, .13, .18, .25, .33, .42]); NF = 1 << 15; _F = np.fft.rfftfreq(NF, 1 / SR); _M = int(.04 * SR); _H = np.hanning(_M)
def _look(x):
    x = np.r_[x, np.zeros(_M)] / np.sqrt((x[LEAD:LEAD + int(.08 * SR)] ** 2).mean()); return np.array([np.abs(np.fft.rfft(x[max(0, LEAD + int(c * SR) - _M // 2):][:_M] * _H, NF)) ** 2 for c in C])
def typical(r, x, takes, spots, most=14.):
    """x: the hit the recipe was fitted to. takes: hits of the same strength. spots: which tones belong together (behave.spots). Gives dB, tone x knot"""
    f = np.exp(num(r['lf'])); e = np.hypot(*num(r['c']).T) ** 2 / np.exp(num(r['ld'])); kt = knots(r['n']); P = _look(x); Q = np.array([_look(t) for t in takes]); o = np.zeros((len(f), len(kt)))
    for g in range(spots.max() + 1):
        i = np.flatnonzero(spots == g); f0 = f[i[np.argmax(e[i])]]
        if f0 > 1300 or f0 < 100: continue
        k = (_F > f0 * .965) & (_F < f0 * 1.04); mine = 10 * np.log10(P[:, k].sum(1) + 1e-9); all_ = 10 * np.log10(Q[:, :, k].sum(2) + 1e-9); d = np.clip(all_.mean(0) - mine, -most, most); d = np.convolve(np.pad(d, 1, mode='edge'), [.25, .5, .25], 'valid'); o[i] = np.interp(np.log(kt + .002), np.log(C + .002), d)
    return o
