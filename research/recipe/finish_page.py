"""Listening page: clipping and crunch after the fit, and the pitch drop switch.   python finish_page.py   (bp-venv, after finish.py demon, jmind and sm)   -> ../listen/Clipping and crunch.html"""
from shell import *
N = dict(demon='demon.it kick', jmind='jmind.it kick', sm='Real kick (SM Drums)'); P = {n: dict(np.load(OUT + f'finish_{n}.npz')) for n in N}; X = {n: np.load(OUT + n + ('_rec' if os.path.exists(OUT + n + '_rec.npy') else '') + '.npy') for n in N}; gap = .7; dB = lambda p: .21 * (p - 100); C = lambda n, k, d=0.: clip(f'{n}:{k}', P[n][k], d); L = (20, 40, 60, 80, 90, 100)
for n in ('demon', 'jmind'):
    x = clip(n + ':x', X[n]); row('same', N[n], B('Recording', x), B('Clean recipe', C(n, 'clean')), B('With clipping and crunch', C(n, 'full')), B('The same, stopped where the sample stops', C(n, 'cut')), *([B('As you heard it before the fix', clip(n + ':earlier', np.load(OUT + f'finish_{n}_earlier.npz')['full']))] if os.path.exists(OUT + f'finish_{n}_earlier.npz') else [])); row('same', '', B('Recording, then with clipping and crunch, twice', [x, C(n, 'full')] * 2, gap))
for n in N:
    x = clip(n + ':x', X[n]); [C(n, f'{p}|{q}|{i}{w}', dB(p)) for p in L for q in (0, 1) for i in (0, 1) for w in (0, 1)]; V = [clip(f'{n}:x{p}', X[n], dB(p)) for p in L]
    row('run', N[n], B('Soft to hard', [f'{n}:{p}|0|~' for p in L], gap * .8), B('Recording, volume only', V, gap * .8)); row('by', N[n], *[B(f'{p}%', [f'{n}:{p}|{q}|~' for q in (0, 1)], gap) for p in L])
    row('clip', N[n], B('None', C(n, 'clean')), B('A little', C(n, 'clip1.5')), B('More', C(n, 'clip6')), B('A lot', C(n, 'clip12')), B('Way too much', C(n, 'clip20')), B('A lot, soft to hard', [C(n, f'hot{p}', dB(p)) for p in (20, 60, 100)], gap)); row('crunch', N[n], B('None', C(n, 'clean')), B('Old sampler', C(n, 'crunch1')), B('Twice as coarse', C(n, 'crunch2')), B('Four times as coarse', C(n, 'crunch4')), *([B('With a lot of clipping', C(n, 'both'))] if 'both' in P[n] else []))
hits = [(0, 95), (6, 55), (8, 85), (10, 60), (15, 40), (16, 95), (19, 55), (22, 70), (24, 90), (27, 45), (30, 65), (31, 80)]; rock = [(0, 95), (3, 55), (6, 80), (10, 85), (16, 95), (18, 60), (22, 85), (25, 70), (27, 90)]; LO = {}
for n in N: VO = [lambda i, p, n=n: X[n]] + [lambda i, p, n=n, s=s: P[n][f'{p}|{i % 2}|{s}'] if f'{p}|{i % 2}|{s}' in P[n] else P[n][f'{min((20, 40, 60, 80, 90, 100), key=lambda q: abs(q - p))}|{i % 2}|{s}'] for s in ('00', '01', '10', '11')]; LO[n] = beat(60 / 104 / 4, 32, hits, [], VO, P[n]['snare']); LO[n + 's'] = beat(60 / 112 / 4, 32, rock, [(4, 1), (12, 1), (20, 1), (28, 1)], VO, P[n]['snare'])
pat = ''.join(f'<div class="row"><b>{N[n]}</b><button data-l="{n}">Kick only</button><button data-l="{n}s">With a snare</button></div>' for n in N)
save('Clipping and crunch', f'''<h1>Clipping and crunch</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>The recipes were fitted clean. Clipping and crunch come after them, like pedals after the guitar, so you can turn them off and still have a good kick.</p>
<p><label><input type="radio" name="g" value="0" checked> Same loudness</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. Is that what was missing?</h2>{card('same')}
<h2>2. Two switches</h2><div class="card">{switch('Clipping and crunch')}{switch('Pitch drop follows velocity')}<p class="u">They work on every recipe sound in sections 2 and 3, not on the recordings. In section 3 you can flip them while it plays.</p></div>{card('run')}<details><summary>One velocity at a time (two hits each)</summary>{card('by')}</details>
<h2>3. In a pattern</h2><div class="card">{pat}<div class="row"><b>You hear</b><button data-w="1" aria-pressed="true" class="pick">Recipe</button><button data-w="0" aria-pressed="false">Recording, volume only</button><button id="halt">Stop</button></div></div>
<h2>4. How much clipping?</h2>{card('clip')}<h2>5. How much crunch?</h2>{card('crunch')}
''', LO)
