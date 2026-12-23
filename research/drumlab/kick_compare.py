"""Which changes do all the kicks share? Leave one drum out, predict it from the others. Also bend law and repeat-to-repeat spread."""
import sys, os, pickle, json, warnings; import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); warnings.filterwarnings('ignore'); import core, kicks, bend_check as bc
DRUM = dict(anechoic='Anechoic', anechoic_damped='Anechoic', rusty24='Big Rusty 24"', unruly20='Unruly 20"', unruly20_out='Unruly 20"', naked='Naked', naked_sub='Naked', sm='SM')
NATURAL = ('anechoic', 'anechoic_damped', 'rusty24', 'unruly20', 'unruly20_out')            # recordings whose loudness can be trusted
def speed(y):
    """How fast the first thump moves: middle frequency (Hz) of the first 30 ms below 250 Hz. Smooth, no peak picking."""
    s = np.concatenate([y[:30] * np.hanning(60)[30:], np.zeros(994)]); P = np.abs(np.fft.rfft(s)) ** 2; f = np.fft.rfftfreq(1024, 1e-3); k = (f > 15) & (f < 250)
    return float((P[k] * f[k]).sum() / P[k].sum())
F = dict(thump=('Thump speed', 'octaves'), bright=('Overall brightness of the hit', 'octaves'), mid_hit=('Knock 400-1000 Hz', 'dB'), click=('Click 1-6 kHz', 'dB'), sizzle=('Top 6-14 kHz', 'dB'), ring=('Ring after the thump', 'dB'))
D = {}
for n in DRUM:
    H, _ = pickle.load(open(f'{kicks.OUT}/{n}.pkl', 'rb'))
    for h in H: h['thump'] = np.log2(speed(h['slow'])); h['bright'] = np.log2(h['bright_hit'])
    D[n] = H
G = np.linspace(0, 1, 21); C = {n: {} for n in D}
for n, H in D.items():
    L = sorted({h['layer'] for h in H}); S = np.array([[h['s'] for h in H if h['layer'] == l][0] for l in L])
    for k in F:
        v = np.array([(lambda q: np.nanmean(q) if np.isfinite(q).sum() > len(q) / 2 else np.nan)(np.array([h[k] for h in H if h['layer'] == l])) for l in L]); ok = np.isfinite(v)
        c = np.interp(G, S[ok], v[ok], left=np.nan); C[n][k] = c - v[ok][-1]
drums = list(dict.fromkeys(DRUM.values())); res = {}
print('change from softest measurable to hardest hit, per recording'); print(' ' * 18 + ''.join(f'{F[k][0][:15]:>17s}' for k in F))
for n in C: print(f'  {n:16s}' + ''.join(f'{-C[n][k][np.isfinite(C[n][k])][0]:13.2f} {F[k][1][:3]}' for k in F))
print('\nleave one drum out: how much of its change is predicted by the other four (as is / with one amount knob)')
for k in F:
    A = {d: np.nanmean([C[n][k] for n in C if DRUM[n] == d], 0) for d in drums}; row = []
    for d in drums:
        p = np.nanmean([A[e] for e in drums if e != d], 0); ok = np.isfinite(p) & np.isfinite(A[d]); a, p = A[d][ok], p[ok]; g = (a @ p) / (p @ p)
        row.append((1 - ((a - p) ** 2).sum() / (a ** 2).sum(), 1 - ((a - g * p) ** 2).sum() / (a ** 2).sum(), g, float(np.sqrt(((a - p) ** 2).mean()))))
    res[k] = row; print(f'  {F[k][0]:32s}' + ''.join(f'{d[:9]:>10s} {100 * r[0]:4.0f}/{100 * r[1]:3.0f}% x{r[2]:.1f}' for d, r in zip(drums, row)))
print('\nnatural-level recordings: extra dB per 1 dB of hit loudness (0 = grows with the hit)')
for n in NATURAL:
    o = f'  {n:16s}'
    for k in ('click', 'mid_hit', 'sizzle', 'ring', 'thump', 'bright'):
        q = np.array([(h['down'], h[k]) for h in D[n] if np.isfinite(h[k])]); a = np.polyfit(q[:, 0], q[:, 1], 1); o += f' {k} {a[0]:+.2f} (r {np.corrcoef(q.T)[0, 1]:+.2f})'
    print(o)
print('\npitch bend law on the anechoic kick: (f/f0)^2 = 1 + c*level^m'); law = {}
for n in ('anechoic', 'anechoic_damped'):
    P = [];
    for h in D[n]:
        q = bc.follow(h['slow'], 28, 58, h['noise_rms'])
        for (f, a), w in zip(q, bc.W): P.append((h['layer'], w[0], f, a))
    P = np.array([p for p in P if np.isfinite(p[2])]); f0 = np.median(P[P[:, 3] < -44][:, 2]); u = P[(P[:, 2] / f0 > 1.02)]; X = np.stack([u[:, 3] / 10, np.ones(len(u))], 1); m = np.linalg.lstsq(X, np.log10((u[:, 2] / f0) ** 2 - 1), rcond=None)[0]
    law[n] = (f0, m, P); pred = lambda P, L: L[0] * np.sqrt(1 + 10 ** (L[1][0] * P[:, 3] / 10 + L[1][1])); e = 1200 * np.log2(P[:, 2] / pred(P, law[n])); print(f'  {n}: f0 {f0:.1f} Hz, exponent {m[0]:.2f} (1 = simple stretching-head physics), typical miss {np.sqrt((e ** 2).mean()):.0f} cents; largest bend {1200 * np.log2(P[:, 2].max() / f0):.0f} cents')
    for l in range(1, 6): print(f'     strength {l}: average miss {e[P[:, 0] == l].mean():+.0f} cents')
P = law['anechoic_damped'][2]; e = 1200 * np.log2(P[:, 2] / pred(P, law['anechoic'])); print(f'  undamped law used on the damped takes: typical miss {np.sqrt((e ** 2).mean()):.0f} cents, no-bend guess would miss {np.sqrt(((1200 * np.log2(P[:, 2] / law["anechoic"][0])) ** 2).mean()):.0f}')
print('\nrepeats: spread around the loudness trend (anechoic, human player), and which move together')
K = ['thump', 'bright', 'mid_hit', 'click', 'sizzle', 'ring']; RR = []
for n in ('anechoic', 'anechoic_damped'):
    H = [h for h in D[n] if h['layer'] >= 2]; x = np.array([h['down'] for h in H]); R = []
    for k in K: v = np.array([h[k] for h in H]); ok = np.isfinite(v); R.append(np.where(ok, v - np.polyval(np.polyfit(x[ok], v[ok], 2), x), np.nan))
    R = np.array(R); RR.append(np.ma.corrcoef(np.ma.masked_invalid(R)).filled(np.nan)); print(f'  {n:16s} ' + '  '.join(f'{k} ±{np.nanstd(r):.2f}' for k, r in zip(K, R)) + f"  | level within a strength ±{np.mean([np.std([h['level'] for h in H if h['layer'] == l]) for l in range(2, 6)]):.1f} dB")
print('  correlations (average of both):'); M = np.mean(RR, 0)
for k, r in zip(K, M): print(f'    {k:8s}' + ''.join(f'{v:+6.2f}' for v in r))
for n in ('rusty24', 'unruly20', 'naked', 'sm'): print(f'  {n:12s} spread inside a layer: ' + '  '.join(f"{k} ±{np.nanmean([np.nanstd([h[k] for h in D[n] if h['layer'] == l]) for l in {h['layer'] for h in D[n]}]):.2f}" for k in K))
pickle.dump(dict(C=C, G=G, res=res, law={k: (v[0], v[1], v[2]) for k, v in law.items()}, corr=M, K=K, F=F, drums=drums, DRUM=DRUM), open(f'{kicks.OUT}/compare.pkl', 'wb'))
