"""Copies against real hits.  python judge.py <patch, or kick2> : features by strength, spread between repeats, and distance compared with real repeats."""
import sys, time, numpy as np, core, render as rd, noise as nz
def speed(y):                                                                  # same as kick_compare.speed
    s = np.concatenate([y[:30] * np.hanning(60)[30:], np.zeros(994)]); P = np.abs(np.fft.rfft(s)) ** 2; f = np.fft.rfftfreq(1024, 1e-3); k = (f > 15) & (f < 250); return float((P[k] * f[k]).sum() / P[k].sum())
K = ['level', 'thump', 'bright', 'mid_hit', 'click', 'sizzle', 'ring']; UNIT = dict(level='dB', thump='%', bright='%', mid_hit='dB', click='dB', sizzle='dB', ring='dB')
def feat(x):
    r = core.basics(x=x, sr=nz.SR); f = core.features(r); f['thump'] = 100 * np.log2(speed(r['slow'])) * np.log(2); f['bright'] = 100 * np.log(r['bright_hit']); f['M'] = core.db(r['M']); return np.array([f[k] for k in K]), f['M']
def dist(a, b):                                                                # band and time map, loudness taken out, dB
    d = a - b; ok = np.isfinite(d); d = d[ok]; return np.sqrt(((d - np.median(d)) ** 2).mean()) if ok.sum() > 8 else np.nan
if __name__ == '__main__':
    t = time.time(); s, H, v = __import__('kick2').load() if sys.argv[1] == 'kick2' else rd.load(sys.argv[1], *([(3, 5)] if sys.argv[1] == 'lo' else [])); X = nz.real(); rng = np.random.default_rng(5); lay = [int(c) for c in sys.argv[2]] if len(sys.argv) > 2 else range(1, 6)
    print(f"variation: {len(v.pat)} linked patterns hold {100 * v.explained:.0f}% ; noise band variation kept {np.round(v.band, 2)}; force spread {v.force:.1f} dB; marks {np.round(v.mark, 1)}")
    for l in lay:
        R = [feat(h['x']) for h in X if h['layer'] == l]; g = [h['p'][2] for h in H if h['layer'] == l]; n = len(X[0]['x'])
        C = [feat(rd.hit(s, v, q, rng) + rd.hiss(s, n, rng)) for q in g]; 
        a, c = np.array([q[0] for q in R]), np.array([q[0] for q in C]); m = lambda q: np.nanmean(q, 0); dt = lambda z: np.nanstd(z - 0, 0, ddof=1)
        rr = np.nanmedian([dist(R[i][1], R[j][1]) for i in range(len(R)) for j in range(i)]); rc = np.nanmedian([dist(q[1], p[1]) for q in R for p in C]); cc = np.nanmedian([dist(C[i][1], C[j][1]) for i in range(len(C)) for j in range(i)])
        print(f'strength {l}: copy minus real  ' + '  '.join(f'{k} {d:+.1f}{UNIT[k]}' for k, d in zip(K, m(c) - m(a))) + f'\n            spread real/copy  ' + '  '.join(f'{k} {p:.1f}/{q:.1f}' for k, p, q in zip(K, dt(a), dt(c))) + f'\n            map distance dB: real-real {rr:.1f}, real-copy {rc:.1f}, copy-copy {cc:.1f}')
    print('knock still off, dB (first 12 ms, then to 50 ms):', np.round(s.knock_left, 1)); print('noise bands, copy against the fitted curve, dB (strength by band):'); print(np.round(s.miss, 1))
    print(f'({time.time() - t:.0f}s)')
