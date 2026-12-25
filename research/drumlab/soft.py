import pickle, copy, numpy as np, kicks, core
from copy_tones import PRE, R, LEAD, load
from patch import err_pairs
s, H, q = pickle.load(open(f'{kicks.OUT}/patch_q1.5.pkl', 'rb')); L1 = [h for h in H if h['layer'] == 1]
print('background noise share of each soft hit (weighted): ', [f"{100 * (PRE(h['y'])[-400:] ** 2).mean() * len(h['y']) / h['rms'] ** 2:.0f}%" for h in L1])
for l in (1, 2, 3, 5):                                             # own gains for one strength, tones and fades unchanged; fitted on even, judged on odd repeats
    S = [h for h in H if h['layer'] == l]; z = copy.copy(s); a = 100 * np.mean([(z.res(h, h['p']) ** 2).sum() for h in S if h['rep'] % 2]); z.gains([h for h in S if h['rep'] % 2 == 0], 1e-3)
    print(f'strength {l}: unseen error {a:.1f}% -> {100 * np.mean([(z.res(h, h["p"]) ** 2).sum() for h in S if h["rep"] % 2]):.1f}% with gains of its own')
    for h in S[:0]: pass
f = np.fft.rfftfreq(8820, 1 / R); w = (f > 25) & (f < 200)
def peaks(l):
    P = np.mean([np.abs(np.fft.rfft(h['y'][int((LEAD + .04) * R):] * np.hanning(2 * len(h['y'][int((LEAD + .04) * R):]))[len(h['y'][int((LEAD + .04) * R):]):], 8820)) ** 2 / (h['y'] ** 2).sum() for h in H if h['layer'] == l], 0); i = [k for k in np.nonzero(w)[0] if P[k] > P[k - 1] and P[k] > P[k + 1]]; i = sorted(i, key=lambda k: -P[k])[:5]; return ' '.join(f'{f[k]:.0f}Hz {core.db(P[k] / P[w].max()):.0f}dB' for k in sorted(i))
for l in range(1, 6): print(f'strength {l} ring peaks: {peaks(l)}')
rep = [[h['y'] for h in L1][i] for i in range(9)]; b = lambda y, lo, hi: (core.bp(y, R, lo, hi, 2)[int((LEAD + .04) * R):] ** 2).sum()
for l in range(1, 6): print(f'strength {l}: 65-85 Hz ring against 35-55 Hz ring, each repeat dB: ' + ' '.join(f"{core.db(b(h['y'], 65, 85) / b(h['y'], 32, 55)):.0f}" for h in H if h['layer'] == l))
