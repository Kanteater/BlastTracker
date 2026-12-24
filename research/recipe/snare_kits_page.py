"""Listening page: one snare from every kit, before and after the click and the ring (a stick click of its own; the ring of a typical hit; overtones that slide down).   python snare_kits_page.py   (bp-venv, after tune_snares.py and snare_render.py for each)   -> ../listen/Snares, click and ring.html"""
from shell import *; from patterns import PAT; from ast import literal_eval; import re
DR = eval('dict' + re.search(r'^DRUMS = dict(\(.*\))$', open(H + '/snare_render.py').read(), re.M).group(1)); N = dict(dry='Echo-free', snsm='SM Drums', snare='Birch', naked='Naked Drums', unruly='Unruly Drums', rusty='Big Rusty'); dB = lambda p: .21 * (p - 100); P = {n: np.load(OUT + f'snare_{n}.npz') for n in N}; O = {n: np.load(OUT + f'v4/snare_{n}.npz') for n in N}; R = {n: np.load(OUT + n + '_all.npz') for n in N}
def real(n):
    """the drum's own hits by strength: p -> its hits whose layer is naturally as loud as that, counted down from its hardest layer"""
    if n == 'naked': return lambda p: [k for k in sorted(R[n].files) if k[0] == str(int(np.clip(np.ceil((p * 1.27 - 2) / 25), 1, 5)))]          # its files are all about equally loud; these are the velocities its own maker gave the five layers
    g = {k: level(R[n][k]) for k in R[n].files}; lay = sorted({int(k.split('_')[0]) for k in g}); m = {l: np.mean([v for k, v in g.items() if int(k.split('_')[0]) == l]) for l in lay}; hi = max(m.values()); return lambda p: [k for k in sorted(g) if int(k.split('_')[0]) == min(lay, key=lambda l: abs(m[l] - hi - dB(p)))]
RL = {n: real(n) for n in N}; take = lambda n, p, i: (lambda T: T[i % len(T)])(RL[n](p)); V = (('new', 'New'), ('old', 'Before'), ('real', 'Real drum'))
def get(v, n): return (lambda i, p: R[n][take(n, p, i)]) if v == 'real' else (lambda i, p: (P if v == 'new' else O)[n][f'{p}|1|1|{i}'])
C = lambda v, n, i, p: clip(f'{n}:{v}{p}_{i}' if v != 'real' else f'{n}:real{take(n, p, i)}@{p}', get(v, n)(i, p), dB(p)); kick = np.load(OUT + 'sm.npy'); LO = {}
if __name__ == '__main__':
    for n in N:
        for q in ('ghost', 'blast'): st, steps, h, kk = PAT[q]; LO[f'{n}-{q}'] = beat(st, steps, h, [(s, 1.1 * g) for s, g in kk], [get(v, n) for v, _ in V], kick)
        for p in (100, 80, 40): row('one', f'{N[n]}, {p}%', *[B(t, C(v, n, 0, p)) for v, t in V])
        row('run', N[n], *[B(t, [C(v, n, 0, p) for p in (100, 80, 60, 40, 25, 10)], .55) for v, t in V]); k = clip(f'{n}:c100', P[n]['click100'], 0.), clip(f'{n}:r100', P[n]['ring100'], 0.); row('parts', N[n], B('Before', C('old', n, 0, 100)), B('Only the click', k[0]), B('Only the ring', k[1]), B('Both', C('new', n, 0, 100)), B('Real drum', C('real', n, 0, 100))); row('eight', N[n], *[B(t, [C(v, n, i, 100) for i in range(8)], .45) for v, t in V if v != 'old'])
    names = dict(ghost='Groove with ghost notes', blast='Blast beat'); pat = ''.join(f'<div class="row"><b>{N[n]}</b>' + ''.join(f'<button data-l="{n}-{q}">{t}</button>' for q, t in names.items()) + '</div>' for n in N)
    save('Snares, click and ring', f'''<h1>Snares: click and ring</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>New: a sharper stick click, a ring learned from typical hits, and, on Naked Drums, overtones that slide down in pitch.</p>
<p><label><input type="radio" name="g" value="0"> Same loudness</label><label><input type="radio" name="g" value="1" checked> Natural loudness</label></p>
<h2>1. In a beat</h2><div class="card">{pat}<div class="row"><b>You hear</b>{''.join(f'<button data-w="{i}" aria-pressed="{str(i == 0).lower()}"' + (' class="pick"' if i == 0 else '') + f'>{t}</button>' for i, (v, t) in enumerate(V))}<button id="halt">Stop</button></div><p class="u">You can change what you hear while it plays.</p></div>
<h2>2. One hit</h2>{card('one')}
<h2>3. Each fix alone, at 100%</h2>{card('parts')}
<h2>4. Hard to soft</h2><p>Six hits, from 100% down to 10%.</p>{card('run')}
<h2>5. The hardest hit, eight times</h2>{card('eight')}
''', LO)
