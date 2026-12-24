"""Two listening pages: snares.   python snare_page.py   (bp-venv, after snare_render.py for each)   -> ../listen/Snares from recipes.html and ../listen/Snare wires and knobs.html"""
from shell import *; from patterns import PAT
N = dict(dry='Echo-free snare', snsm='SM Drums snare', snare='Birch snare', naked='Naked Drums snare'); AT = dict(snare=81, snsm=78, dry=80, naked=80); P = {n: np.load(OUT + f'snare_{n}.npz') for n in N}; X = {n: np.load(OUT + n + '.npy') for n in N}; R = {n: np.load(OUT + n + '_all.npz') for n in N}; dB = lambda p: .21 * (p - 100); C = lambda n, k, d=0.: clip(f'{n}:{k}', P[n][k], d); L = (10, 25, 40, 60, 80, 100); V3 = [n for n in N if n != 'naked']; OWN = dict(snare='7_1', snsm='28_1', dry='4_1', naked='4_1')
def real(n):
    """the drum's own hits by strength: p -> the takes of the layer that is naturally as loud as that"""
    g = {k: level(R[n][k]) for k in R[n].files}; lay = sorted({int(k.split('_')[0]) for k in g}); m = {l: np.mean([v for k, v in g.items() if int(k.split('_')[0]) == l]) for l in lay}; own = m[int(OWN[n].split('_')[0])]; return lambda p: [k for k in sorted(g) if int(k.split('_')[0]) == min(lay, key=lambda l: abs(m[l] - own - .21 * (p - AT[n])))]
RL = {n: real(n) for n in N}; take = lambda n, p, i: (lambda T: T[i % len(T)])(RL[n](p)); RC = lambda n, p, i, d=0.: clip(f'{n}:real{take(n, p, i)}@{d:.1f}', R[n][take(n, p, i)], d)
for n in N:
    x = clip(n + ':x', X[n]); row('same', N[n], B('Recording', x), B('Recipe', C(n, 'own')), B('Recording, recipe, twice', [x, C(n, 'own')] * 2, .7))
    T = [f'{n}:real{OWN[n].split("_")[0]}_{i}@0.0' for i in range(1, 9)]; same = [k for k in sorted(R[n].files, key=lambda k: int(k.split('_')[1])) if k.split('_')[0] == OWN[n].split('_')[0]][:8]; q = [clip(f'{n}:eq{k}', R[n][k]) for k in same]; row('equal', N[n], B(f'Real drum ({len(q)} hits)', q, .32), B('Recipe', [clip(f'{n}:again{i}', P[n][f'{AT[n]}|1|1|{i}']) for i in range(8)], .32), B('Recipe, twice the variation', [clip(f'{n}:wild{i}', P[n]['wild'][i]) for i in range(8)], .32), B('Same recording every time', [x] * 8, .32))
for n in V3:
    [C(n, f'{p}|{c}|{v}|0', dB(p)) for p in L for c in (0, 1) for v in (0, 1)]; row('run', N[n], B('Real drum', [RC(n, p, 0, dB(p)) for p in L], .55), B('Recipe', [f'{n}:{p}|@|0' for p in L], .55), B('Recording, volume only', [clip(f'{n}:x{p}', X[n], dB(p)) for p in L], .55))
    for p in L: row('by', f'{N[n]}, {p}%', B('Real drum', RC(n, p, 0, dB(p))), B('Recipe', f'{n}:{p}|@|0'), B('Recording, volume only', f'{n}:x{p}'))
for k in list(A):          # the two switches sit in the middle of these names
    q = k.split('|')
    if len(q) == 4 and q[3] == '0' and q[0].split(':')[1].isdigit() and int(q[0].split(':')[1]) in L and k.split(':')[0] in V3: z = f'{q[0]}|{q[1]}{q[2]}|0'; A[z] = A.pop(k); K[z] = K.pop(k)
for r in ROWS['run'] + ROWS['by']:
    for b in r[1]: b[1] = [q.replace('@|0', '~|0') if '|@|' in q else q for q in b[1]]
kick = np.load(OUT + 'sm.npy'); LO = {}
for n in V3:
    for q, (st, steps, h, kk) in PAT.items(): vo = [lambda i, p, n=n: X[n]] + [lambda i, p, n=n, c=c, v=v: P[n][f'{p}|{c}|{v}|{i if v else 0}'] for c in (0, 1) for v in (0, 1)] + [lambda i, p, n=n: R[n][take(n, p, i)]]; LO[f'{n}-{q}'] = beat(st, steps, h, [(s, 1.1 * g) for s, g in kk], vo, kick)
names = dict(ghost='Groove with ghost notes', roll='Roll, soft to hard', blast='Blast beat'); pat = ''.join(f'<div class="row"><b>{N[n]}</b>' + ''.join(f'<button data-l="{n}-{q}">{t}</button>' for q, t in names.items()) + '</div>' for n in V3)
save('Snares from recipes', f'''<h1>Snares from recipes</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>Each recipe was learned from one hit of a real snare. The snare wires are now their own part, and every hit is made fresh.</p>
<p><label><input type="radio" name="g" value="0"> Same loudness</label><label><input type="radio" name="g" value="1" checked> Natural loudness</label></p>
<h2>1. Does it sound like the drum?</h2>{card('same')}
<h2>2. Soft to hard</h2><div class="card">{switch('Crack fades on soft hits')}{switch('Every hit different')}<p class="u">They work on the recipes in sections 2 and 3. In section 3 you can flip them while it plays.</p></div>{card('run')}<details><summary>One velocity at a time</summary>{card('by')}</details>
<h2>3. In a pattern</h2><div class="card">{pat}<div class="row"><b>You hear</b><button data-w="1" aria-pressed="true" class="pick">Recipe</button><button data-w="2" aria-pressed="false">Real drum's own hits</button><button data-w="0" aria-pressed="false">Recording, volume only</button><button id="halt">Stop</button></div></div>
<h2>4. The same strength over and over</h2>{card('equal')}
''', LO)
A.clear(); K.clear(); ROWS.clear()
D = lambda n, k: [C(n, f'{k}{p}', dB(p)) for p in (35, AT[n], 100)]
W0 = lambda n: [clip(f'{n}:w{p}', P[n][f'{p}|1|1|0'] if f'{p}|1|1|0' in P[n].files else P[n][f'dyn{p}'], dB(p)) for p in (35, AT[n], 100)]
off = np.load(OUT + 'dryoff_all.npz'); row('wires', 'The real drum (echo-free)', B('Wires on', [clip('dry:on' + k, R['dry'][k], d) for k, d in (('2_1', -12.), ('4_1', -4.), ('5_1', 0.))], .6), B('Wires off', [clip('dry:off' + k, off[k], d) for k, d in (('2_1', -12.), ('4_1', -4.), ('5_1', 0.))], .6))
for n in N: row('wires', N[n] + ' recipe', B('As fitted', W0(n), .6), B('Off', D(n, 'off'), .6), B('Quieter', D(n, 'less'), .6), B('Louder', D(n, 'more'), .6), B('Tighter', D(n, 'tight'), .6), B('Looser', D(n, 'loose'), .6), B('More rattle', D(n, 'buzz'), .6))
for n in N:
    two = lambda k, n=n: [C(n, f'{k}{p}', dB(p)) for p in (35, AT[n])]; row('knobs', N[n], B('As fitted', W0(n)[:2], .55), B('Tune down', two('low'), .55), B('Tune up', two('high'), .55), B('Bigger', two('big'), .55), B('Smaller', two('small'), .55), B('Short ring', two('short'), .55), B('Long ring', two('long'), .8), B('More drum', two('tonal'), .55), B('More hiss', two('noisy'), .55))
    S = (15, 35, 55, 80, 100); row('dyn', N[n], *[B(t, [C(n, f'{k}{p}', dB(p)) for p in S], .45) for t, k in (('None (volume only)', 'flat'), ('Half', 'half'), ('As learned', 'dyn'), ('Twice', 'twice'))])
save('Snare wires and knobs', f'''<h1>Snare wires and knobs</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>The same four snare recipes as on the page "Snares from recipes".</p>
<p><label><input type="radio" name="g" value="0"> Same loudness</label><label><input type="radio" name="g" value="1" checked> Natural loudness</label><button id="halt">Stop</button></p>
<h2>1. The wires</h2><p>Every button plays a soft, a medium and a hard hit.</p>{card('wires')}
<h2>2. Dynamics</h2><p>How much the sound changes from soft to hard.</p>{card('dyn')}
<h2>3. More knobs</h2><p>A soft hit, then a medium one.</p>{card('knobs')}
''', {})
