"""Ringy or muffled? How fast each kick's low end dies, hardest and middle hits, against the drums behind the two kick settings.   python ringy.py [set ...]"""
import sys, numpy as np, core, kicks, noise as nz
SR = nz.SR; B = ((25, 110), (110, 300), (300, 1000))
def fall(x, lo, hi):
    """ms until the band is 10, 20 and 30 dB under its peak for good, and dB left at 200-400 ms."""
    e = np.convolve(core.bp(x, SR, lo, hi, 2) ** 2, np.hanning(1323) / 661, 'same'); c = 400; k = e[c:].argmax() + c; d = core.db(e / e[k] + 1e-12); f = [1e3 * (np.nonzero(d[k:] > -q)[0][-1] if (d[k:] <= -q).any() else np.nan) / SR for q in (10, 20, 30)]; return f + [core.db((e[c + int(.2 * SR):c + int(.4 * SR)]).mean() / e[c:c + int(.1 * SR)].mean() + 1e-12)]
if __name__ == '__main__':
    print(f'{"":17s}hits     ' + '   '.join(f'{a}-{b} Hz: ms to -10 -20 -30, left at 0.2-0.4 s' for a, b in B[:2]))
    for n in sys.argv[1:] or ['anechoic', 'rusty24_open', 'anechoic_damped', 'rusty24', 'unruly20', 'naked', 'naked_sub', 'sm']:
        LV = sorted({p[1] for p in kicks.SETS[n]()})
        for w, l in (('hardest', LV[-1]), ('middle', LV[len(LV) // 2])):
            X = nz.real((l,), n)[:6]; print(f'{n:17s}{w:8s} ' + '   '.join((lambda q: f'{q[0]:9.0f} {q[1]:4.0f} {q[2]:4.0f}   {q[3]:5.0f} dB          ')(np.nanmedian([fall(h['x'], *b) for h in X], 0)) for b in B[:2]))
