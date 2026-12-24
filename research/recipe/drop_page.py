"""Listening page: six snares, each made from one sample with nobody's help, against the benchmark and the real drum.   python drop_page.py   (bp-venv, after drop_render.py)   -> ../listen/Snares, hands-off.html"""
from snare_kits_page import *; BM = OUT + 'benchmark-snares-2026-12-24/'
D = {n: np.load(OUT + f'drop/{n}_play.npz') for n in N}; S = {n: np.load(BM + f'snare_{n}.npz') for n in N}; X = {n: np.load(OUT + f'drop/{n}.npy') for n in N}; V = (('auto', 'Hands-off'), ('bench', 'Benchmark'), ('real', 'Real drum'))
def snd(v, n): return (lambda i, p: D[n][f'{p}|{i}']) if v == 'auto' else (lambda i, p: S[n][f'{p}|1|1|{i}']) if v == 'bench' else (lambda i, p: R[n][take(n, p, i)])
C = lambda v, n, i, p: clip(f'{n}:{v}{p}_{i}' if v != 'real' else f'{n}:real{take(n, p, i)}@{p}', snd(v, n)(i, p), dB(p))
if __name__ == '__main__':
    for n in N:
        for q in ('ghost', 'blast'): st, steps, h, kk = PAT[q]; LO[f'{n}-{q}'] = beat(st, steps, h, [(s, 1.1 * g) for s, g in kk], [snd(v, n) for v, _ in V], kick)
        row('learn', N[n], B('The sample', clip(f'{n}:sample', X[n], dB(80))), B('Hands-off, 80%', C('auto', n, 0, 80)))
        for p in (100, 80, 40): row('one', f'{N[n]}, {p}%', *[B(t, C(v, n, 0, p)) for v, t in V])
        row('run', N[n], *[B(t, [C(v, n, 0, p) for p in (100, 80, 60, 40, 25, 10)], .55) for v, t in V]); row('eight', N[n], *[B(t, [C(v, n, i, 100) for i in range(8)], .45) for v, t in V])
    names = dict(ghost='Groove with ghost notes', blast='Blast beat'); pat = ''.join(f'<div class="row"><b>{N[n]}</b>' + ''.join(f'<button data-l="{n}-{q}">{t}</button>' for q, t in names.items()) + '</div>' for n in N)
    save('Snares, hands-off', f'''<h1>Snares, hands-off</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>Each snare was made from one sample, with no numbers set per drum. Benchmark: the version you approved.</p>
<p><label><input type="radio" name="g" value="0"> Same loudness</label><label><input type="radio" name="g" value="1" checked> Natural loudness</label></p>
<h2>1. In a beat</h2><div class="card">{pat}<div class="row"><b>You hear</b>{''.join(f'<button data-w="{i}" aria-pressed="{str(i == 0).lower()}"' + (' class="pick"' if i == 0 else '') + f'>{t}</button>' for i, (v, t) in enumerate(V))}<button id="halt">Stop</button></div><p class="u">You can change what you hear while it plays.</p></div>
<h2>2. The sample it learned from</h2>{card('learn')}
<h2>3. One hit</h2>{card('one')}
<h2>4. Hard to soft</h2><p>Six hits, from 100% down to 10%.</p>{card('run')}
<h2>5. The hardest hit, eight times</h2>{card('eight')}
''', LO)
