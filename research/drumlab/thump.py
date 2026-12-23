"""Step 1 for ANY kick: the thump (25-1000 Hz). Finds the shared tones, the beater's contact time rule, each hit's force, and whether the drum bends.
python thump.py <recording set> <train: comma list of strengths, or one:STRENGTH:REPEAT> <bend|flat> <number of tones> <out>     -> ../out/kicks/thump_<out>.pkl
Fitted on every second repeat, judged on the others.  With one:14:0 only that single hit is used, and the bend's curve is borrowed from the first kick (or give curve=.40 after the seconds, 0 = find it). More options: fall=70 for a bend with its own fall time (808s, processed samples), start=70 first guess of the bend, pitch=58 first guess of the resting pitch (all three: glide.py), upto=900 Hz the thump answers for.  Force scale: the hardest strength is -17 dB, like the first kick."""
import sys, pickle, time, numpy as np, core, kicks, copy_tones as ct
from onepatch import Line
from refine import add_tone
R = ct.R; TOP = -17.
def start(H):
    """First guess for every hit: force from the low end's level, contact time from force."""
    e = np.array([core.db((h['y'][:int(.08 * R)] ** 2).sum()) for h in H]); L = np.array([h['layer'] for h in H]); e += TOP - np.median(e[L == L.max()])
    for h, g in zip(H, e): h['p'] = np.array([0., np.clip(7. + 3.2 * 10 ** (-(g + 17) / 40) - 3.2, 4, 20) + 1.5, g])
def left(s, S): return 100 * np.mean([(s.res(h, h['p']) ** 2).sum() for h in S]) if S else np.nan
if __name__ == '__main__':
    t = time.time(); name, tr, kind, kmax, out = sys.argv[1:6]; kmax = int(kmax); lim = float(sys.argv[6]) if len(sys.argv) > 6 else 50; one = tr.startswith('one:'); LV = sorted({p[1] for p in kicks.SETS[name]()}); H = ct.load(name, LV); start(H)
    if one: l1, r1 = [int(q) for q in tr.split(':')[1:]]; A = [h for h in H if h['layer'] == l1 and h['rep'] == r1]
    else: tl = [int(q) for q in tr.split(',')]; A = [h for h in H if h['layer'] in tl and h['rep'] % 2 == 0]
    T = A if len(A) < 12 else A[::max(1, len(A) // 9)]; y = sum(np.abs(np.fft.rfft(h['y'][int(.03 * R):] / h['rms'], 16384)) ** 2 for h in A); fq = np.fft.rfftfreq(16384, 1 / R); k = (fq > 25) & (fq < 120); f0 = fq[k][y[k].argmax()]
    opt = {k: float(v) for k, v in (q.split('=') for q in sys.argv[7:])}; b0 = opt.get('start', 1.); f0 = opt.get('pitch', f0); s = Line(dict(f=np.array([f0]), d=np.array([18.]), B=b0 if kind == 'bend' else 0., m=.76), 'all' if kind == 'bend' else 'none'); s.line = False; s.mlock = opt.get('curve', .74 if one else 0) or None; s.fall = opt.get('fall', 0.); s.lp = opt.get('upto'); s.gains(T); grid = np.array([(a, b) for a in np.geomspace(28, 1000, 85) for b in (8, 20, 45, 90, 170, 300)])
    while len(s.f) < kmax and time.time() - t < .55 * lim:
        q = add_tone(s, T, grid); j = q.argmax(); s.f, s.d, s.sh = np.append(s.f, grid[j, 0]), np.append(s.d, grid[j, 1]), np.append(s.sh, 1. if kind == 'bend' else 0.); s.gains(T)
        if len(s.f) % 3 == 0:
            for h in T: s.hit(h, 4)
            s.gains(T); s.shared(T, 2)
    for h in A: s.hit(h, 5)
    s.line = not one; s.gains(A)
    while time.time() - t < .8 * lim: s.shared(T, 3); [s.hit(h, 3) for h in A]; s.gains(A)
    if not one:
        s.fit_rule(A)
        for _ in range(2): [s.ruled(h, 4) for h in A]; s.gains(A); s.fit_rule(A)
        U = [h for h in H if not any(h is a for a in A)]; [s.ruled(h, 5) for h in U]
        d = np.median([h['p'][2] for h in H if h['layer'] == max(LV)]) - TOP                                # keep the force scale: hardest = -17
        print(f'  force drifted {d:+.1f} dB, taken out')
        for h in H: h['p'][2] -= d
        s.B *= 10 ** (2 * s.m * d / 20); s.rule[1] *= 10 ** (-d / 20); s.gains(A)
        g = [np.median([h['p'][2] for h in H if h['layer'] == l]) for l in LV]
        print(f'{name} {kind}: {len(s.f)} tones, bend {s.B:.2f} curve {s.m:.2f}, contact {s.rule[0]:.1f} + {s.rule[1]:.3f}/force ms = {s.width(g[0]):.1f} soft to {s.width(g[-1]):.1f} hard | left over % by strength, fitted ' + ' '.join(f'{left(s, [h for h in A if h["layer"] == l]):.0f}' for l in LV) + ' | unseen ' + ' '.join(f'{left(s, [h for h in U if h["layer"] == l]):.0f}' for l in LV) + f' ({time.time() - t:.0f}s)')
        print('  force by strength ' + ' '.join(f'{q:.1f}' for q in g))
    else:
        h = A[0]; d = h['p'][2] - TOP; h['p'][2] = TOP; own = ' own fall %.0f/s' % s.fall if s.fall else ''; s.B *= 10 ** (2 * s.m * d / 20); s.gains(A)          # this hit counts as force -17
        print(f'{name} one hit {kind}: {len(s.f)} tones, bend {s.B:.2f} curve {s.m:.2f}{own}, contact {h["p"][1]:.1f} ms, force {h["p"][2]:.1f} | left over {left(s, A):.1f}% ({time.time() - t:.0f}s)')
    o = np.argsort(s.f); print('  Hz/fade dB per s: ' + ' '.join(f'{s.f[i]:.0f}/{8.686 * s.d[i]:.0f}' for i in o)); P = np.sqrt(1 + s.B * np.array([1e-4, 1e-3, 1e-2]) ** s.m)
    for h in H: h.pop('A', None)
    pickle.dump((s, [{k: h[k] for k in ('layer', 'rep', 'p')} for h in H if not one or any(h is a for a in A)]), open(f'{kicks.OUT}/thump_{out}.pkl', 'wb'))
