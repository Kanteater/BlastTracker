"""Listening page for the first hats.   python hats_page.py   (bp-venv, after hats_open.py and hats_closed.py)   -> ../listen/First hats.html"""
import warnings; warnings.filterwarnings('ignore')
from shell import *; from toms_sets import HATS, cut; import hats_open as O
HD = OUT + 'hats/'; NAME = dict(dry='Dry (echo-free room)', rusty='Big Rusty', unruly='Unruly'); KIT = dict(dry='dp', rusty='rusty', unruly='unruly'); C = np.load(HD + 'closed_hits.npz'); P = (100, 80, 60, 40, 20); dB = lambda p: .21 * (p - 100); V = (('new', 'From scratch'), ('real', 'Real hat'), ('rec', 'Recording, volume only'))
LONG = 3.4; real = {}; mine = {}; rec = {}; O_ = {}; OLD_ = {}
for n in NAME:
    for k in ('open', 'closed'):
        X = [cut(p, LONG if k == 'open' else .8)[0] for p, *_ in HATS[f'{KIT[n]} {k}']]; L = np.array([level(x) for x in X]); o = np.argsort(L)[::-1]; i = o[len(o) // 6]; rec[n, k] = X[i]
        def real_(p, j, X=X, L=L, i=i): c = np.argsort(np.abs(L - L[i] - .21 * (p - 90)), kind='stable')[:4]; return X[c[j % len(c)]]          # the learned hit counts as 90 %
        real[n, k] = real_
    r = dict(np.load(HD + f'{KIT[n]}_open_hat.npz')); r['n'] = min(int(r['n']), LEAD + int(LONG * SR)); O_[n] = r; b = dict(np.load(HD + f'{KIT[n]}_open_hat_before.npz')); b['n'] = min(int(b['n']), r['n']); OLD_[n] = b
    for p in P:
        for j in range(3): mine[n, 'open', p, j] = O.hit(r, .21 * (p - 90), 100 * p + j)
        for j in range(4): mine[n, 'closed', p, j] = C[f'closed_{n}|{p}|{j}']
snd = lambda v, n, k, p, j: rec[n, k] if v == 'rec' else real[n, k](p, j) if v == 'real' else mine[n, k, p, j % (3 if k == 'open' else 4)]
near = lambda p: min(P, key=lambda q: abs(q - p))
def fade(y, sec=1.1): y = y[:LEAD + int(sec * SR)].copy(); m = min(len(y), int(.35 * SR)); y[-m:] *= np.linspace(1, 0, m) ** 1.5; return y          # in a row of hits the next one takes over; a file over 20 MB doesn't open in the app
def one(v, n, k, p, j=0, long=False): return clip(f'{n}:{k}:{v}:{p}:{j if v != "rec" else 0}:{long}', snd(v, n, k, p, j) if long or k == 'closed' else fade(snd(v, n, k, p, j)), dB(p))
LO = {}; kick = C['closed_dry|x'] * 0; g = np.random.default_rng(5)
import json as _j
kf = OUT + 'groove.npy'; kick = np.load(kf); sn = np.load(OUT + 'snare.npy')
hits = [(s, float(np.clip((92 if s % 4 == 0 else 62) + 6 * g.standard_normal(), 25, 100))) for s in range(0, 32, 2)]; op = {7, 15}; hits = [(s, 90. if i in op else p) for i, (s, p) in enumerate(hits)]
busy = [(s, float(np.clip((88 if s % 4 == 0 else 60 if s % 2 == 0 else 35) + 6 * g.standard_normal(), 20, 100))) for s in range(32)]; bop = {14, 30}; busy = [(s, 85. if i in bop else p) for i, (s, p) in enumerate(busy)]
for n in NAME:
    for name, H_, o, st in (('eight', hits, op, 60 / 104 / 4), ('busy', busy, bop, 60 / 92 / 4)):
        f = lambda v: (lambda i, p: snd(v, n, 'open' if i in o else 'closed', near(p), i)[:LEAD + int(1.2 * SR)]); y = np.zeros(int(.5 * SR) + LEAD); LO[f'{n}-{name}'] = beat(st, 32, H_, [(s, 1.6) for s in (0, 10, 16, 26)], [f(v) for v, _ in V], kick)
for n, t in NAME.items():
    row('tail', t, B('Real hat', one('rec', n, 'open', 100, long=True)), B('From scratch, now', one('new', n, 'open', 100, long=True)), B('From scratch, before', clip(n + ':before', O.hit(OLD_[n], 2.1, 100 * 100), 0.)))
    for k in ('open', 'closed'):
        x = rec[n, k]; own = O.hit(O_[n], 0., 0, 0., parts=True) if k == 'open' else None
        row('same_' + k, t, B('Recording', one('rec', n, k, 100, long=True)), B('From scratch', one('new', n, k, 100, long=True)), *([B('Only its notes', clip(n + ':notes', own[0])), B('Only its noise', clip(n + ':noise', own[1], 10 * np.log10((own[1] ** 2).sum() / ((own[0] + own[1]) ** 2).sum())))] if own else []))
        row('eight_' + k, t, *[B(lab, [one(v, n, k, 80, j) for j in range(6 if v != 'new' else 6)] if v != 'new' else [clip(f'{n}:{k}:v{j}', fade(O.hit(O_[n], .21 * -10, 50 + j)) if k == 'open' else C[f'closed_{n}|v{j}'], dB(80)) for j in range(6)], .8 if k == 'open' else .35) for v, lab in V])
        row('run_' + k, t, *[B(lab, [one(v, n, k, p) for p in P], .8 if k == 'open' else .45) for v, lab in V])
pat = ''.join(f'<div class="row"><b>{t}</b><button data-l="{n}-eight">Eighths, open at the end</button><button data-l="{n}-busy">Sixteenths</button></div>' for n, t in NAME.items())
save('First hats', f'''<h1>First hats</h1><p class="u">BlastTracker. Use headphones, and start quiet: hats are sharp.</p>
<p>"From scratch" plays no recording. Each hat was worked out from <b>one</b> real hit. The open ones are 1,400 to 1,500 steady notes and a little noise. The closed ones use the same engine as your kicks.</p>
<p><label><input type="radio" name="g" value="0"> Same loudness</label><label><input type="radio" name="g" value="1" checked> Natural loudness</label></p>
<h2>New: the open hats' tail</h2><p>One hard hit, left to ring out. The noise used to stay on at the end. Now it fades with the hat, and there is less of it.</p>{card('tail')}
<h2>1. In a beat</h2><div class="card">{pat}<div class="row"><b>You hear</b>{''.join(f'<button data-w="{i}" aria-pressed="{str(i == 0).lower()}"' + (' class="pick"' if i == 0 else '') + f'>{t}</button>' for i, (v, t) in enumerate(V))}<button id="halt">Stop</button></div><p class="u">Change what you hear while it plays. The kick is the same in all of them.</p></div>
<h2>2. Open hat: is it the same sound?</h2>{card('same_open')}
<h2>3. Open hat, hard to soft</h2><p>100, 80, 60, 40 and 20%.</p>{card('run_open')}
<h2>4. Open hat, six hits at the same strength</h2>{card('eight_open')}
<h2>5. Closed hat: is it the same sound?</h2>{card('same_closed')}
<h2>6. Closed hat, hard to soft</h2>{card('run_closed')}
<h2>7. Closed hat, six hits at the same strength</h2>{card('eight_closed')}
''', LO)
