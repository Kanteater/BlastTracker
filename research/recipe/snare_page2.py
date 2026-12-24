"""Listening page: the snares before and after the grain and the ringing were fixed.   python snare_page2.py   (bp-venv, after snare_render.py for each)   -> ../listen/Snares, grain and ringing.html"""
from shell import *; from patterns import PAT
N = dict(dry='Echo-free snare', snsm='SM Drums snare', snare='Birch snare', naked='Naked Drums snare'); AT = dict(snare=81, snsm=78, dry=80, naked=80); P = {n: np.load(OUT + f'snare_{n}.npz') for n in N}; X = {n: np.load(OUT + n + '.npy') for n in N}; R = {n: np.load(OUT + n + '_all.npz') for n in N}; dB = lambda p: .21 * (p - 100); C = lambda n, k, d=0.: clip(f'{n}:{k}', P[n][k], d); L = (10, 25, 40, 60, 80, 100); V3 = [n for n in N if n != 'naked']; OWN = dict(snare='7_1', snsm='28_1', dry='4_1', naked='4_1')
def real(n):
    """the drum's own hits by strength: p -> the takes of the layer that is naturally as loud as that"""
    g = {k: level(R[n][k]) for k in R[n].files}; lay = sorted({int(k.split('_')[0]) for k in g}); m = {l: np.mean([v for k, v in g.items() if int(k.split('_')[0]) == l]) for l in lay}; own = m[int(OWN[n].split('_')[0])]; return lambda p: [k for k in sorted(g) if int(k.split('_')[0]) == min(lay, key=lambda l: abs(m[l] - own - .21 * (p - AT[n])))]
RL = {n: real(n) for n in N}; take = lambda n, p, i: (lambda T: T[i % len(T)])(RL[n](p)); RC = lambda n, p, i, d=0.: clip(f'{n}:real{take(n, p, i)}@{d:.1f}', R[n][take(n, p, i)], d)
O = {n: np.load(OUT + f'v2/snare_{n}.npz') for n in N}; old = lambda n, k, d=0.: clip(f'{n}:old{k}', O[n][k], d); S = (15, 35, 55, 80, 100)
kick = np.load(OUT + 'sm.npy'); LO = {}
for n in V3:
    for q, (st, steps, h, kk) in PAT.items(): LO[f'{n}-{q}'] = beat(st, steps, h, [(s, 1.1 * g) for s, g in kk], [lambda i, p, n=n: P[n][f'{p}|1|1|{i}'], lambda i, p, n=n: O[n][f'{p}|1|1|{i}'], lambda i, p, n=n: R[n][take(n, p, i)], lambda i, p, n=n: P[n][f'still{p}|{i}']], kick)
for n in N:
    x = clip(n + ':x', X[n]); row('same', N[n], B('Recording', x), B('Old recipe', old(n, 'own')), B('New recipe', C(n, 'own')), B('All three', [x, old(n, 'own'), C(n, 'own')], .7))
    same = [k for k in sorted(R[n].files, key=lambda k: int(k.split('_')[1])) if k.split('_')[0] == OWN[n].split('_')[0]][:8]; row('equal', N[n], B(f'Real drum ({len(same)} hits)', [clip(f'{n}:eq{k}', R[n][k]) for k in same], .32), B('Old recipe', [old(n, f'{AT[n]}|1|1|{i}') for i in range(8)], .32), B('New recipe', [clip(f'{n}:again{i}', P[n][f'{AT[n]}|1|1|{i}']) for i in range(8)], .32))
for n in V3:
    row('run', N[n], B('Real drum', [RC(n, p, 0, dB(p)) for p in L], .6), B('Old recipe', [old(n, f'{p}|1|1|0', dB(p)) for p in L], .6), B('New recipe', [C(n, f'{p}|1|1|0', dB(p)) for p in L], .6))
    for p in L: row('by', f'{N[n]}, {p}%', B('Real drum', RC(n, p, 0, dB(p))), B('Old recipe', old(n, f'{p}|1|1|0', dB(p))), B('New recipe', C(n, f'{p}|1|1|0', dB(p))))
for n in N: row('choke', N[n], *[B(t, [C(n, f'{k}{p}', dB(p)) for p in S], .5) for t, k in (('Not at all', 'ch0'), ('A little', 'chh'), ('Normal', 'ch1'), ('A lot', 'ch2'))])
names = dict(blast='Blast beat', ghost='Groove with ghost notes', roll='Roll, soft to hard'); pat = ''.join(f'<div class="row"><b>{N[n]}</b>' + ''.join(f'<button data-l="{n}-{q}">{t}</button>' for q, t in names.items()) + '</div>' for n in V3)
save('Snares, grain and ringing', f'''<h1>Snares, grain and ringing</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>The same snares before and after the two fixes.</p>
<p><label><input type="radio" name="g" value="0"> Same loudness</label><label><input type="radio" name="g" value="1" checked> Natural loudness</label></p>
<h2>1. Is the grain gone in beats?</h2><div class="card">{pat}<div class="row"><b>You hear</b><button data-w="0" aria-pressed="true" class="pick">New recipe</button><button data-w="1" aria-pressed="false">Old recipe</button><button data-w="2" aria-pressed="false">Real drum's own hits</button><button data-w="3" aria-pressed="false">New, wires don't rattle</button><button id="halt">Stop</button></div><p class="u">You can change what you hear while it plays.</p></div>
<h2>2. One hit</h2>{card('same')}
<h2>3. Does the ringing fade on soft hits?</h2><p>Six hits, from 10% to 100%.</p>{card('run')}<details><summary>One velocity at a time</summary>{card('by')}</details>
<h2>4. How strongly the overtones follow velocity</h2><p>Five hits, from 15% to 100%.</p>{card('choke')}
<h2>5. The same strength over and over</h2>{card('equal')}
''', LO)
