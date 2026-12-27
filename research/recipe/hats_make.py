"""An open hat from one sample -> a file the plugin plays: up to 1000 fading notes and the noise around them, only numbers.   (bp-venv; make.py calls it)
python hats_make.py <sample> <how hard the hit is, %> <name> <folder> [<a soft hit> <how hard that is, %>]      Finding the notes: hats_open.py, two hits: hats_two.py"""
import sys, os, json, numpy as np
from scipy.signal import resample_poly, lfilter
import hats_open as O, hats_two as T; from hats_open import LEAD, SR, KT
DRIVES = (-6, 0, 6, 12, 18, 24); P = tuple(range(0, 101, 10)); BRIGHT, SPREAD, TURN = 2., 2., .25          # what one hit can't show, the same for every hat (hats.md): soft hits lose 2 dB more per 10 dB over 8 kHz; each note's level and phase differ from hit to hit
def kweight(x): y = resample_poly(x, 160, 147); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y); y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y); return np.sqrt((y[:int(.4 * 48000)] ** 2).mean())          # as in export.py
def R(v, k=5): return [R(q, k) for q in v] if np.ndim(v) else float(f'{float(v):.{k}g}')
def ceiling(y, top): a = np.abs(y) / top; return y / (1 + a ** 20) ** .05          # behave.finish()
def write(r, label, folder, at=80., fin={}, soft=20.):
    """r: from hats_open.learn, or from hats_two.two: then soft = how hard the soft hit is, %"""
    two = r if 'N' in r else None
    if two: soft = min(soft, at - 5); hard, low = (dict(T.at(two, s), own=0.) for s in (0., 1.)); up = 10 ** (two['own'] / 20); r = dict(hard, B=hard['B'] * [1, 1, up, up], E=hard['E'] + two['own'], n=two['n']); quiet = dict(low, B=low['B'] * [1, 1, up, up], E=low['E'] + two['own'])
    B = r['B']; nk = r['E'].shape[1]; pad = lambda v: np.pad(v, ((0, 0), (0, nk - v.shape[1])), mode='edge'); size = np.hypot(B[:, 2], B[:, 3]); slope = np.zeros((13, 6)); slope[-1] = 0 if two else BRIGHT / 10; start = {}          # the plugin counts a noise band's level per Hz (as engine.py), hats_open.py as a whole: hence WN
    o = dict(format='BlastTracker drum', version=2, name=label, kind='open hat', at=at, stretch=1., dur=R(KT[nk - 1]), knots=nk, tones=[], noise=R(r['E'] - 10 * np.log10(O.WN)[:, None]), tau=1e-6, push=[0., 0.], bend=dict(lB=-10., lk=3.), behaviour=dict(slope=R(slope), vary=[]),
             notes=dict(f=R(B[:, 0], 8), d=R(B[:, 1], 5), db=R(20 * np.log10(size + 1e-9), 5), phase=R(np.arctan2(B[:, 3], B[:, 2]), 5), lift=R(pad(r['duck']), 4), droop=R(r['droop']), spread=SPREAD, turn=TURN))
    if two: o['version'] = 3; o['notes']['soft'] = dict(at=soft, d=R(quiet['B'][:, 1], 5), db=R(20 * np.log10(np.hypot(quiet['B'][:, 2], quiet['B'][:, 3]) + 1e-9), 5), lift=R(pad(quiet['duck']), 4), droop=R(quiet['droop']), noise=R(quiet['E'] - 10 * np.log10(O.WN)[:, None]))          # older versions of the plugin leave it alone
    q = {k: R(fin[k], 6) for k in ('top', 'rate', 'bits') if k in fin}
    if q: o['finish'] = q
    if 'top' in q: start['clip'] = 0.          # as in export.py
    if 'rate' in q: start['crunch'] = 0.
    z = dict(r, n=min(r['n'], LEAD + int(.5 * SR))); top = q.get('top', .5); one = lambda p, seed: T.between(dict(two, n=z['n']), (at - p) / (at - soft), seed, two['own'] + .21 * (p - at), spread=SPREAD, turn=TURN) if two else O.hit(z, .21 * (p - at), seed, spread=SPREAD, bright=BRIGHT, turn=TURN); H = {p: [one(p, 9000 + 10 * p + i) for i in range(3)] for p in P}          # how loud it comes out, as in export.py
    L = [[R(np.mean([20 * np.log10(kweight(np.r_[(y if D == -6 else ceiling(y * 10 ** (D / 20), top))[LEAD - 90:], np.zeros(9000)]) + 1e-9) for y in H[p]]), 4) for p in P] for D in DRIVES]; pk = np.mean([np.abs(y).max() for y in H[100]])
    o['loudness'] = dict(drive=list(DRIVES), strength=list(P), db=L, full=R(L[0][-1] - 20 * np.log10(pk / .8), 4)); o['start'] = start; os.makedirs(folder, exist_ok=True); p = os.path.join(folder, label + '.blastdrum'); s = json.dumps(o, separators=(',', ':')); open(p, 'w').write(s); print(f'{label}: {len(B)} notes, {len(s) / 1e3:.0f} KB, rings {O.KT[nk - 1]:.1f} s, fades faster and faster by {r["droop"]:.1f}'); return p
if __name__ == '__main__':
    from drop import cut; a = sys.argv[1:]; x, fin, stops = cut(a[0], most=4.); write(T.two(x, cut(a[4], most=4.)[0]) if len(a) > 4 else O.learn(x, stops=bool(stops)), a[2], a[3], float(a[1]), fin, *map(float, a[5:6]))
