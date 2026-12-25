"""Plays one snare recipe for the listening page.   python snare_render.py <name>   (modifier-venv)   -> ../out/recipe/snare_<name>.npz
Keys: p|crack|vary|take = strength in %, crack fades on soft hits or not, every hit different or not"""
import sys
from behave import *; import wires as W; from patterns import PAT
# for every drum: how hard its own hit was (%), and three amounts that differ from drum to drum. choke: how much the wires choke the ring on soft hits (ringing.py). loud: how much the loudest hits crack instead of hiss (loudest.py). ring: how long the wires ring on, against the recorded hit
DRUMS = dict(dry=(80, 1., .7, 1.07), snare=(81, 1.2, .2, 1.), snsm=(78, 0., 0., 1.), naked=(80, 0., .6, 1.), unruly=(79, 0., .7, 1.), rusty=(81, .3, .4, 1.))
# what only some drums have. slide: how far the overtones slide down in pitch as they ring. amount: how much more than a usual snare it changes with force
MORE = dict(naked=dict(slide=.11, amount=2.))
_hit = hit
if __name__ == '__main__':
    torch.set_num_threads(2); n = sys.argv[1]; AT, CH, LD, RG = DRUMS[n]; from tune_snares import extra; more = MORE.get(n, {}); base = dict(choke=CH, loud=LD, at=AT, **extra(n), slide=more.get('slide', 0.)); hit = lambda *a, **k: _hit(*a, **dict(base, **dict(k, loose=k.get('loose', 1.) * RG, amount=k.get('amount', 1.) * more.get('amount', 1.)))); r = load(OUT + n + '.npz'); w = W.read(r, np.load(OUT + n + '.npy'), AT); KIND = ('even snare', 'snare'); o = {}; dd = lambda p: .21 * (p - AT); P = lambda p, c=1, v=1, i=0, q=r, **k: hit(q, KIND[c], dd(p), 100 * p + i if v else 7, vary=float(v), stretch=1., w=w, **k)
    print(n, {k: round(v, 4) for k, v in w.items() if np.ndim(v) == 0}); need = {(p, i) for p in (10, 25, 40, 60, 80, 100) for i in (0,)} | {(p, i) for a, b, h, q in PAT.values() for i, (s, p) in enumerate(h)} | {(AT, i) for i in range(8)} | {(p, i) for p in (35, 95, 100) for i in range(8)}
    for p, i in sorted(need):
        for c in (0, 1):
            for v in (0, 1):
                if v or f'{p}|{c}|0|0' not in o: o[f'{p}|{c}|{v}|{i if v else 0}'] = P(p, c, v, i)
    for p in (AT, 100): o[f'click{p}'] = P(p, typical=None, slide=0.); o[f'ring{p}'] = P(p, click=None)          # one fix at a time
    o['own'] = play(r, seed=3); o['wild'] = np.array([hit(r, KIND[1], 0., 50 + i, vary=2., stretch=1., w=w) for i in range(8)])
    for k, a in dict(off=dict(wires=None), less=dict(wires=-8.), more=dict(wires=6.), tight=dict(loose=.55), loose=dict(loose=1.8), buzz=dict(rattle=2.2 if w['depth'] else 1.)).items():
        q = dict(w, depth=.35, phase=0.) if k == 'buzz' and not w['depth'] else w
        for p in (35, AT, 100): o[f'{k}{p}'] = hit(r, KIND[1], dd(p), 100 * p, stretch=1., w=q, **a)
    for k, a in dict(low=dict(tune=-4.), high=dict(tune=4.), small=dict(size=4.), big=dict(size=-5.), short=dict(ring=.5), long=dict(ring=2.), tonal=dict(tone=6., noise=-3.), noisy=dict(tone=-6., noise=3.)).items():
        q = handles(r, **a); z = dict(w, f0=w['f0'] * 2 ** ((a.get('tune', 0) + a.get('size', 0)) / 12)); z['half'] = w['half'] * z['f0'] / w['f0']
        for p in (35, AT): o[f'{k}{p}'] = hit(q, KIND[1], dd(p), 100 * p, stretch=1., w=z)
    for k, a in dict(flat=0., half=.5, twice=2.).items():
        for p in (15, 35, 55, 80, 100): o[f'{k}{p}'] = hit(r, KIND[1], dd(p), 100 * p, amount=a, stretch=1., w=w)
    for p in (15, 35, 55, 80, 100): o[f'dyn{p}'] = P(p)
    for i, (s, p) in {(i, q) for a, b, h, z in PAT.values() for i, q in enumerate(h)}: o[f'still{p}|{i}'] = P(p, 1, 1, i, rattle=0.)
    for k, c in dict(ch0=0., chh=.6, ch1=1.2, ch2=2.4).items():
        for p in (15, 35, 55, 80, 100): o[f'{k}{p}'] = hit(r, KIND[1], dd(p), 100 * p, stretch=1., w=w, choke=c)
    np.savez(OUT + f'snare_{n}.npz', **{k: np.float32(v) for k, v in o.items()}); print(n, len(o), 'sounds')
