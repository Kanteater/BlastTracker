"""A dropped sample with nothing to compare it to but itself: sounds, a quick check, and the listening page.
python drop_one.py play <name> ...                  (modifier-venv)   -> ../out/recipe/drop/<name>_one.npz, keys <clean 0 | with clipping and crunch 1>|<strength %>|<take>
python drop_one.py page "<title>" <name>="<label>" ...   (bp-venv)    -> ../listen/<title>.html"""
import sys, os, numpy as np
def play_(names):
    from behave import hit, torch, level, LEAD, SR; from drop import open_, OUT; from patterns import PAT
    torch.set_num_threads(1); need = sorted({(p, 0) for p in (10, 25, 40, 60, 80, 100)} | {(p, i) for p in (40, 80, 100) for i in range(8)} | {(p, i) for q in ('ghost', 'blast') for i, (s, p) in enumerate(PAT[q][2])})
    F = np.fft.rfftfreq(1 << 15, 1 / SR); oct_ = (125, 250, 500, 1000, 2000, 4000, 8000)
    def bal(x, a, b): x = np.pad(np.asarray(x, float), (0, 40000)); s = np.abs(np.fft.rfft(x[LEAD + int(a * SR):LEAD + int(b * SR)], 1 << 15)) ** 2; e = np.array([s[(F > c / 1.41) & (F < c * 1.41)].sum() for c in oct_]); return 10 * np.log10(e + 1e-12)
    for n in names:
        o = {}
        for c in (0, 1):
            r, at, kw = open_(n, bool(c)); o.update({f'{c}|{p}|{i}': np.float32(hit(r, 'snare', .21 * (p - at), 100 * p + i, **kw)) for p, i in need})
        np.savez(OUT + n + '_one.npz', **o); x = np.load(OUT + n + '.npy'); end = (len(x) - LEAD) / SR; bad = [k for k, v in o.items() if not np.isfinite(v).all()]; print(f'{n}: {len(o)} sounds, broken {len(bad)}\n  octaves from 125 Hz to 8 kHz, dB against the sample at the same loudness (80 %, average of 8 hits)')
        for a, b in ((0, .03), (.03, .12), (.12, min(.33, end))):
            t = bal(x, a, b) - level(x); print(f'    {1e3 * a:3.0f}-{1e3 * b:3.0f} ms  ' + ' | '.join(f'{l} ' + ' '.join(f'{v:4.0f}' for v in 10 * np.log10(np.mean([10 ** ((bal(o[f"{c}|80|{i}"], a, b) - level(o[f"{c}|80|{i}"].astype(float))) / 10) for i in range(8)], 0)) - t) for c, l in ((0, 'clean'), (1, 'clipping and crunch'))))
        z = {p: bal(o[f'0|{p}|0'], 0, .1) - level(o[f'0|{p}|0'].astype(float)) for p in (10, 40, 100)}; m = bal(o['0|80|0'], 0, .1) - level(o['0|80|0'].astype(float)); print('  colour against the 80 % hit, dB: ' + ' | '.join(f'{p}% ' + ' '.join(f'{v:4.0f}' for v in z[p] - m) for p in z)); w = np.array([bal(o[f'0|100|{i}'], 0, .12) for i in range(8)]); print(f'  hit to hit at 100 %: usual {w.std(0).mean():.1f} dB, wildest {np.abs(w - np.median(w, 0)).max():.0f} dB; loudness {level(o["0|100|0"].astype(float)) - level(o["0|80|0"].astype(float)):+.1f} dB at 100 %, {level(o["0|40|0"].astype(float)) - level(o["0|80|0"].astype(float)):+.1f} at 40 %')
def page(title, names):
    from shell import OUT, clip, row, B, card, save, beat; from patterns import PAT
    D = {n: np.load(OUT + f'drop/{n}_one.npz') for n in names}; X = {n: np.load(OUT + f'drop/{n}.npy') for n in names}; kick = np.load(OUT + 'sm.npy'); dB = lambda p: .21 * (p - 100); LO = {}; V = (('1', 'Clipping and crunch'), ('0', 'Clean'), ('x', 'Sample, volume only'))
    for n in X: X[n] = X[n] * np.r_[np.ones(len(X[n]) - 132), np.linspace(1, 0, 132)]
    snd = lambda v, n: (lambda i, p: X[n]) if v == 'x' else (lambda i, p: D[n][f'{v}|{p}|{i}']); C = lambda v, n, i, p: clip(f'{n}:{v}{p}_{i}' if v != 'x' else f'{n}:x@{p}', snd(v, n)(i, p), dB(p))
    for n, N in names.items():
        for q in ('ghost', 'blast'): st, steps, h, kk = PAT[q]; LO[f'{n}-{q}'] = beat(st, steps, h, [(s, 1.1 * g) for s, g in kk], [snd(v, n) for v, _ in V], kick)
        row('learn', N, B('The sample', C('x', n, 0, 80)), B('Clean', C('0', n, 0, 80)), B('Clipping and crunch', C('1', n, 0, 80)), B('Sample, then recipe, twice', [C('x', n, 0, 80), C('1', n, 0, 80)] * 2, .55)); row('run', N, *[B(t, [C(v, n, 0, p) for p in (100, 80, 60, 40, 25, 10)], .55) for v, t in V]); row('eight', N, *[B(t, [C(v, n, i, 100) for i in range(8)], .45) for v, t in V])
    pat = ''.join(f'<div class="row"><b>{N}</b>' + ''.join(f'<button data-l="{n}-{q}">{t}</button>' for q, t in (('ghost', 'Groove with ghost notes'), ('blast', 'Blast beat'))) + '</div>' for n, N in names.items()); picks = ''.join(f'<button data-w="{i}" aria-pressed="{str(i == 0).lower()}"' + (' class="pick"' if i == 0 else '') + f'>{t}</button>' for i, (v, t) in enumerate(V))
    save(title, f'''<h1>{title}</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>Made from one sample, with nothing set by hand. Clipping and crunch were read from the sample and come after the recipe.</p>
<p><label><input type="radio" name="g" value="0"> Same loudness</label><label><input type="radio" name="g" value="1" checked> Natural loudness</label></p>
<h2>1. Against the sample</h2>{card('learn')}
<h2>2. In a beat</h2><div class="card">{pat}<div class="row"><b>You hear</b>{picks}<button id="halt">Stop</button></div><p class="u">You can change what you hear while it plays.</p></div>
<h2>3. Hard to soft</h2><p>Six hits, from 100% down to 10%.</p>{card('run')}
<h2>4. The hardest hit, eight times</h2>{card('eight')}
''', LO)
if __name__ == '__main__':
    if sys.argv[1] == 'play': play_(sys.argv[2:])
    else: page(sys.argv[2], dict(a.split('=', 1) for a in sys.argv[3:]))
