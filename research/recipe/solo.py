"""One recipe without any real softer or harder hits to compare with: all its sounds.   python solo.py <name> [behaviour] [where the recording sits, %]   (modifier-venv)   -> ../out/recipe/solo_<name>.npz"""
import sys; from behave import *
name = sys.argv[1]; kind = sys.argv[2] if len(sys.argv) > 2 else 'muffled kick'; at = float(sys.argv[3]) if len(sys.argv) > 3 else 80.; r = load(OUT + name + '.npz'); r = handles(r, sec=max(.8, (r['n'] - LEAD) / SR));          # a short or cut-off sample rings out
st = life(r) if life(r) > 4 else 1.; o = dict(at=at); print(name, 'lives', round(life(r), 1), 'times as long as a drum'); h = lambda p, s, q=r, **k: hit(q, kind, .21 * (p - at), s, stretch=st, **k)
a, b = hit(r, None, 0, 5, parts=True); o['own'] = a + b; o['tones'] = a; o['noise'] = b
for s in range(8): o[f'v{s}'] = h(at, 200 + s)
for p in range(10, 101, 5): o[f'p{p}'] = h(p, 300 + p); o[f'q{p}'] = h(p, 500 + p)
for p in (100, 90, 80, 60, 40, 20): o[f'f{p}'] = h(p, 300 + p, follow=0.); o[f'g{p}'] = h(p, 500 + p, follow=0.)
for k, q, w in (('long', handles(r, ring=2.5), {}), ('short', handles(r, ring=.35), {}), ('soft', handles(r, strike=4.), {}), ('hard', handles(r, strike=.3), {}), ('big', handles(r, size=-9), {}), ('small', handles(r, size=9), {}), ('bend', handles(r, bend=3.), {}), ('nobend', handles(r, bend=.01), {}), ('square', r, dict(square=3)), ('flam', r, dict(waves=(0., .011, .023, .031))), ('hiss', handles(r, noise=12), {}), ('dry', handles(r, noise=-60), {})): o[k] = h(at, 5, q, vary=0, **w)
S = load(OUT + 'snare.npz'); o['snare'] = hit(S, 'snare', 1., 7, stretch=1.); np.savez(OUT + f'solo_{name}.npz', **{k: np.asarray(v, np.float32) for k, v in o.items()}); print(len(o) - 1, 'sounds', [k for k, v in o.items() if not np.isfinite(v).all()])
