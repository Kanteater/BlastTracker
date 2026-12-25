"""A dropped snare against real hits of the same drum that it has never heard.   python drop_real.py <name>   (modifier-venv; needs <name>_real.json: {strength %: file}, cut by   python drop_real.py cut <name>   in bp-venv)
dB off per octave from 125 Hz to 8 kHz at three moments, at the same loudness: the recipe, and as an opponent the one sample with only its volume changed"""
import sys, json, numpy as np
from drop import OUT, LEAD, SR
if sys.argv[1] == 'cut':
    from drop import cut; n = sys.argv[2]; np.savez(OUT + n + '_real.npz', **{p: cut(f)[0] for p, f in json.load(open(OUT + n + '_real.json')).items()}); sys.exit()
from behave import hit, torch, level; from drop import open_
torch.set_num_threads(1); n = sys.argv[1]; R = np.load(OUT + n + '_real.npz'); r, at, kw = open_(n); x = np.load(OUT + n + '.npy'); F = np.fft.rfftfreq(1 << 15, 1 / SR); C = (125, 250, 500, 1000, 2000, 4000, 8000); T = ((0, .03), (.03, .12), (.12, .3)); all_ = []
def bal(y): y = np.pad(np.asarray(y, float), (0, 30000)); return np.array([[10 * np.log10(s[(F > c / 1.41) & (F < c * 1.41)].sum() + 1e-12) for c in C] for s in (np.abs(np.fft.rfft(y[LEAD + int(a * SR):LEAD + int(b * SR)], 1 << 15)) ** 2 for a, b in T)]) - level(y)
S = bal(x)
for p in sorted(R.files, key=lambda v: -float(v)):
    q = float(p); X = bal(R[p]); H = 10 * np.log10(np.mean([10 ** (bal(hit(r, 'snare', .21 * (q - at), int(100 * q) + i, **kw)) / 10) for i in range(6)], 0)); a, b = np.abs(H - X).mean(), np.abs(S - X).mean(); all_.append((q, a, b)); print(f'{q:4.0f}%  recipe off by {a:4.1f} dB, sample with only its volume changed {b:4.1f}'); [print(f'       {1e3 * t[0]:3.0f}-{1e3 * t[1]:3.0f} ms  real against the sample ' + ' '.join(f'{v:4.0f}' for v in u) + '   | recipe against the sample ' + ' '.join(f'{v:4.0f}' for v in w)) for t, u, w in zip(T, X - S, H - S)]
m = np.array([v[1:] for v in all_ if v[0] != at]); print(f'{n}: all strengths but its own: recipe {m[:, 0].mean():.1f} dB, volume only {m[:, 1].mean():.1f} dB')
