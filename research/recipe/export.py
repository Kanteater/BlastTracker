"""Fitted drums -> files the plugin loads (Source/DrumFile.h): only numbers, no audio.   python export.py <folder> [name ...]   (modifier-venv)
Each file holds one recipe, the behaviour it borrows (the same tables for every drum of its kind), the settings it starts with, and readings of how loud its hits come out, so that the plugin can keep loudness apart from tone. Those readings only ever set the volume."""
import sys, os, json; from behave import *; from behave import _B, HOW; from drop import open_, mine, ends, OUT as DROP; from scipy.signal import resample_poly, lfilter
KICKS = dict(sm='Kick, SM Drums', groove='Kick, Groove Bias', kick='Kick, Rock', jmind='Kick, jmind.it', demon='Kick, demon.it', explosion='Explosion as a kick')
SNARES = dict(dry='Snare, Dynamic Percussion', snare='Snare, 14x8 birch', snsm='Snare, SM Drums', naked='Snare, Naked Drums', rusty='Snare, Big Rusty', unruly='Snare, Unruly', znare_c='Znare', znare_a='Znare, made at A-4', fl808='Snare, FL 808', fl909='Snare, FL 909', flind='Snare, FL Industrial 3', flmetal='Snare, FL HQ Metal', flring='Snare, FL Ring Snare')
DRIVES = (-6, 0, 6, 12, 18, 24); P = tuple(range(0, 101, 10))
def kweight(x):
    """loudness of the first .4 s, as on the listening pages (drumlab/slap.py)"""
    y = resample_poly(x, 160, 147); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y); y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y); return np.sqrt((y[:int(.4 * 48000)] ** 2).mean())
def R(v, k=5): return [R(q, k) for q in v] if np.ndim(v) else float(f'{float(v):.{k}g}')
def opened(n, kind=None, at=None):
    """recipe as fitted, kind of drum, keywords for hit(), finish, starting knobs. kind: one of the behaviours in measure.py, for a drum made from a dropped sample (make.py)"""
    if 'snare' in kind if kind else n in SNARES or os.path.exists(DROP + n + '.npz') and n not in KICKS:
        r, at, kw = open_(n, polish=False); r0 = load(DROP + n + '.npz'); f = dict(np.load(DROP + n + '_fin.npz')) if os.path.exists(DROP + n + '_fin.npz') else {}; m = mine(n); start = {}
        if 'gate' in m: start['gate'] = 1e3 * m['gate']
        if 'release' in m: start['release'] = 1e3 * m['release']
        start.update({q: g(m[k]) for k, q, g in (('wires', 'wires', float), ('loose', 'decay', lambda v: 100 * v), ('rattle', 'rattle', lambda v: 100 * v)) if k in m}); return r0, kind or 'snare', at, kw, f, start
    r = load(OUT + n + '.npz'); f = dict(np.load(OUT + n + '_fin.npz')) if os.path.exists(OUT + n + '_fin.npz') else {}; at = 80. if at is None else at; return r, kind or 'muffled kick', at, dict(at=at, stretch=life(r) if kind != 'tom' and life(r) > 4 else 1.), f, {}
def export(n, label, folder, kind=None, at=None):
    r, kind, at, kw, fin, start = opened(n, kind, at); nk = len(knots(r['n'])); w = kw.get('w'); c = kw.get('click'); f = np.exp(num(r['lf'])); d = np.exp(num(r['ld'])); C = num(r['c']); order = np.argsort(-(C ** 2).sum(1) / d); g = spots(f, r); pad = lambda v: np.pad(v, ((0, 0), (0, max(0, nk - v.shape[1]))), mode='edge')[:, :nk]; G = num(r['G'])
    if kw.get('typical') is not None: G = G + pad(kw['typical'])
    o = dict(format='BlastTracker drum', version=1, name=label, kind='snare' if 'snare' in kind else kind if 'hat' in kind or kind == 'tom' else 'kick', at=at, stretch=R(kw.get('stretch') or 1.), dur=R((r['n'] - LEAD) / SR), knots=nk,
             tones=[dict(f=R(f[i], 8), d=R(d[i], 6), c=R(C[i], 6), share=R(num(share(r))[i], 6), group=int(g[i]), g=R(G[i])) for i in order], noise=R(num(r['E'])), tau=R(np.exp(num(r['ltau'])), 7), push=R(num(r['push']), 6), bend=dict(lB=R(num(r['lB']), 7), lk=R(num(r['lk']), 7), **(dict(b=R(num(r['b']))) if 'b' in r else {})),
             behaviour=dict(slope=R(slope(kind, r)), vary=R(_B[kind + '|vary'].reshape(-1, len(FM), len(MM))), **(dict(HOW[kind], main=R(main_note(r), 7)) if kind in HOW else {})))
    if w: o['wires'] = dict(on=R(w['on'], 7), f0=R(w['f0'], 7), half=R(w['half'], 7), depth=R(w['depth']), phase=R(w['phase']), **{k: R(pad(w[k])) for k in ('crack', 'wire') if k in w})
    if c: o['click'] = dict(at=R(c['at'], 7), db=R(c['db']), bed=R(pad(c['bed'])))
    q = {k: R(fin[k], 6) for k in ('top', 'rate', 'bits') if k in fin}
    if q: o['finish'] = q
    if 'top' in q: start['clip'] = 0.          # both off: the drum has learned the sample's own clipping and grit already, up here they would come on top of it
    if 'rate' in q: start['crunch'] = 0.
    if w: start.setdefault('choke', 100 * kw['choke']); start.setdefault('crack', 100 * kw['loud']); start.setdefault('slide', 100 * kw['slide']); start.setdefault('dynamics', 100 * kw['amount'])
    # how loud: the average of a few hits at every strength, clean and into the ceiling
    z = handles(r, sec=max(.8, (r['n'] - LEAD) / SR), tail=HOW.get(kind, {}).get('tail', 120.)); top = q.get('top', .5); H = {}; pk = []
    for p in P: H[p] = [hit(z, kind, .21 * (p - at), 9000 + 10 * p + i, **kw) for i in range(6)]
    L = [[R(np.mean([20 * np.log10(kweight(np.r_[(y if D == -6 else finish(dict(top=top), y * 10 ** (D / 20)))[LEAD - 90:], np.zeros(9000)]) + 1e-9) for y in H[p]]), 4) for p in P] for D in DRIVES]; pk = np.mean([np.abs(y).max() for y in H[100]])
    o['loudness'] = dict(drive=list(DRIVES), strength=list(P), db=L, full=R(L[0][-1] - 20 * np.log10(pk / .8), 4)); o['start'] = {k: R(v) for k, v in start.items()}
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, label + '.blastdrum'); s = json.dumps(o, separators=(',', ':')); open(p, 'w').write(s); print(f'{label}: {len(f)} tones, {len(s) / 1e3:.0f} KB, from 10 to 100 % it gets {L[0][-1] - L[0][1]:.0f} dB louder by itself; starts with', o['start'], flush=True)
if __name__ == '__main__':
    torch.set_num_threads(1); A = {**KICKS, **SNARES}
    for n in sys.argv[2:] or A: export(n, A.get(n, n), sys.argv[1])
