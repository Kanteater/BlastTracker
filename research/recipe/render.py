"""Every recipe-made sound for the listening page.   python render.py   (modifier-venv, after all.sh)   -> ../out/recipe/page.npz"""
import sys; from behave import *; from sounds import *
o = {}; R = {n: load(OUT + n + '.npz') for n in ('groove', 'sm', 'kick', 'snare', 'explosion')}; kind = lambda n: SOUNDS[n][0] if n in SOUNDS else 'muffled kick'
def put(k, y): o[k] = np.asarray(y, np.float32)
def mix(a, b):
    """the tones, strike and bend of one recipe with the noise of another"""
    a = {k: (v.clone() if torch.is_tensor(v) else v) for k, v in a.items()}; n = max(a['n'], b['n']); k0, k1 = knots(a['n']), knots(n)
    if len(k1) > len(k0): a['G'] = T(np.einsum('kj,jm->km', num(a['G']), interp(k1, k0).T))
    e = num(b['E']); a['E'] = T(np.einsum('bj,jm->bm', e, interp(k1, knots(b['n'])).T)); a['n'] = n; return a
for n, r in R.items():
    st = life(r) if n == 'explosion' else 1.; print(n, 'lives', round(life(r), 1), 'times as long as a drum'); a, b = hit(r, None, 0, 5, parts=True); put(n + ':own', a + b); put(n + ':tones', a); put(n + ':noise', b)
    for s in range(8): put(f'{n}:v{s}', hit(r, kind(n), 0, 200 + s, stretch=st))
E = R['explosion']; st = life(E)
for p in (100, 80, 60, 40, 20): put(f'explosion:p{p}', hit(E, 'muffled kick', .21 * (p - 80), 300 + p, stretch=st))
for n in ('sm', 'snare', 'explosion'):
    r = R[n]; k = kind(n); st = life(r) if n == 'explosion' else 1.; h = lambda key, q, **kw: put(f'{n}:{key}', hit(q, k, 0, 5, vary=0, stretch=st, **kw))
    h('long', handles(r, ring=2.5)); h('short', handles(r, ring=.35)); h('soft', handles(r, strike=4.)); h('hard', handles(r, strike=.3)); h('big', handles(r, size=-9)); h('small', handles(r, size=9)); h('bend', handles(r, bend=5.) if math.exp(float(r['lB'])) > .02 else dict(handles(r), lB=T(math.log(2.)), lk=T(math.log(25.)), sh=r['sh'] * 0 + 3.)); h('square', r, square=3); h('flam', r, waves=(0., .011, .023, .031)); h('hiss', handles(r, noise=12)); h('dry', handles(r, noise=-60))
put('mix:kick with snare noise', hit(mix(R['sm'], R['snare']), 'snare', 0, 5, vary=0, stretch=1.)); put('mix:snare with explosion noise', hit(mix(R['snare'], E), 'snare', 0, 5, vary=0, stretch=1.)); put('mix:kick with explosion noise', hit(mix(R['groove'], E), 'muffled kick', 0, 5, vary=0, stretch=1.))
c = {k: (v.clone() if torch.is_tensor(v) else v) for k, v in E.items()}; put('mix:explosion, four strikes, short', hit(handles(c, ring=.3, sec=1.6), 'muffled kick', 0, 5, vary=0, stretch=1., waves=(0., .011, .023, .031)))
put('mix:tiny explosion', hit(handles(c, size=14, ring=.15, sec=.9), 'muffled kick', 0, 5, vary=0, stretch=1.)); np.savez(OUT + 'page.npz', **o); print(len(o), 'sounds', {k: 'BAD' for k, y in o.items() if not np.isfinite(y).all()})
