"""The knobs, the finish and other sample rates of the plugin's engine against the lab.   python live_check2.py <folder with drums> <name> ...   (modifier-venv, after Tests/build_drum_test.sh)"""
import live_check as L; from live_check import *
import wires as W
if __name__ == '__main__':
    torch.set_num_threads(1); L.FOLDER = sys.argv[1]; K = 16
    T = lambda x: table(x[:LEAD + int(.7 * SR)]); avg = lambda Q: 10 * np.log10(np.mean([10 ** (T(q) / 10) for q in Q], 0) + 1e-13)
    ref = [None]
    def compare(t, A, B):
        a, b = avg(A), avg(B); c = ref[0] if ref[0] is not None else b; ok = (b > b.max() - 50) | (c > c.max() - 50); e = (a - b)[ok]; d = (b - c)[ok]; ref[0] = c; print(f'  {t:34s} average off by {np.abs(e).mean():4.1f} dB, on the whole {e.mean():+5.1f}, worst {np.abs(e).max():4.1f} | the knob changes the sound by {np.abs(d).mean():4.1f}, at most {np.abs(d).max():4.1f}', flush=True)
    for n in sys.argv[2:]:
        r, kind, at, kw, fin, start = opened(n); sn = kw.get('w') is not None; print(L.NAMES[n]); ref[0] = None; far = lambda **h: handles(r, sec=1.2, **h); H = [(100 if i % 2 else 60, 300 + i) for i in range(K)]
        def lab(q, sc=1., **k): m = {**kw, **k}; w = m.get('w'); m.update(w=dict(w, f0=w['f0'] * sc, half=w['half'] * sc)) if w else 0; return [hit(q, kind, .21 * (p - at), s, **m) for p, s in H]
        def run(t, B, fs=44100, note=0, **kn): A, _ = L.live(n, [(p, note, s, 15, kn) for p, s in H], fs); compare(t, A, B)
        base = lab(far()); run('as it is', base)
        for t, kn, q, k, sc in (('tune +5', dict(tune=5), dict(tune=5.), {}, 2 ** (5 / 12)), ('beater felt', dict(beater=-1), dict(strike=4.), dict(click=None), 1), ('beater hard', dict(beater=1), dict(strike=1 / 3), dict(click=None), 1), ('pitch drop 4 times', dict(bend=4), dict(bend=4.), {}, 1), ('noise +9', dict(noise=9), dict(noise=9.), {}, 1), ('tone -9', dict(tone=-9), dict(tone=-9.), {}, 1)):
            if k: A, _ = L.live(n, [(p, 0, s, 7, kn) for p, s in H]); compare(t + ' (without click)', A, lab(far(**q), sc, **k))
            else: run(t, lab(far(**q), sc), **kn)
        if not sn: run('ring 2.5 times', lab(far(ring=2.5)), ring=2.5); run('ring a third', lab(far(ring=.35)), ring=.35); run('size -9', lab(far(size=-9.)), size=-9); run('square waves', lab(far(), square=3), square=3); run('same drop at any strength', lab(far(), follow=0.), follow=0)
        else:
            for t, kn, k in (('wires -8', dict(wires=-8), dict(wires=-8.)), ('wires off', dict(wires=-30), dict(wires=None)), ('decay half', dict(decay=.5), dict(loose=.5)), ('decay 1.6', dict(decay=1.6), dict(loose=1.6)), ('gate 150, release 60', dict(gate=.15, release=.06), dict(gate=.15, release=.06)), ('rattle 2.2', dict(rattle=2.2), dict(rattle=2.2)), ('no choke, no crack', dict(choke=0, crack=0), dict(choke=0., loud=0.)), ('slide 11 %', dict(slide=.11), dict(slide=.11))): run(t, lab(far(), **k), **kn)
        fins = dict(top=float(fin['top'])) if 'top' in fin else dict(top=float(.5)); more = {k: float(fin[k]) for k in ('rate', 'bits') if k in fin} or dict(rate=float(11025.), bits=float(8.))
        for D in (0, 12): run(f'clipping {D + 6} dB', [finish(fins, 10 ** (D / 20) * y, .21 * (p - at)) for (p, s), y in zip(H, base)], clip=D + 6)
        run('clipping 7.5 and crunch', [finish({**fins, **more}, 10 ** (1.5 / 20) * y, .21 * (p - at)) for (p, s), y in zip(H, base)], clip=7.5, crunch=50)
        for fs in (48000, 96000):          # back to the lab's rate to compare
            from scipy.signal import resample_poly; from math import gcd
            A, _ = L.live(n, [(p, 0, s, 15, {}) for p, s in H], fs); g = gcd(fs, SR); A = [np.pad(resample_poly(y[LEAD:], SR // g, fs // g), (LEAD, 0)) for y in A]; compare(f'at {fs // 1000} kHz', A, base)
