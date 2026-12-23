"""First guesses for a kick whose pitch drops by itself, read from the sample: how far and how fast it falls, and where it comes to rest.
python glide.py <recording set>     -> one line of options for thump.py: start=.. fall=.. pitch=..      (details go to the error output)
The time between zero crossings survives clipping, so this also works on flat-topped samples. The fall is fitted with the engine's own bend rule, ignoring crossings that don't fit."""
import sys, numpy as np, noise as nz
from scipy.optimize import least_squares
from scipy.signal import butter, sosfiltfilt
SR = nz.SR; M = .74; A2 = 10 ** (-17 / 10)          # bend curve and force of the recorded hit, as in thump.py
def track(x, upto=.35):
    """Half-cycle pitch over time. Only crossings that swing well to both sides count."""
    pk = np.sort(np.abs(x))[-200:].mean(); y = sosfiltfilt(butter(2, 900, fs=SR, output='sos'), x); Z = []; last = None
    for i in range(350, min(len(y) - 1, 400 + int(upto * SR))):
        if abs(y[i]) < .2 * pk: continue
        k = y[i] > 0
        if last and k != last[0]: j = last[1] + np.nonzero(np.diff(np.sign(y[last[1]:i + 1])))[0]; j = j[len(j) // 2]; Z.append(j + y[j] / (y[j] - y[j + 1]))
        last = (k, i)
    z = np.array(Z); return ((z[1:] + z[:-1]) / 2 - 400) / SR, SR / 2 / np.diff(z)
def guess(x):
    t, f = track(x); k = (f > 22) & (f < 500); t, f = t[k], f[k]; w = np.sqrt(np.diff(t, prepend=0.).clip(.002, .02) / .01); P = lambda q: q[0] + .5 * np.log1p(np.exp(q[1] - np.exp(q[2]) * t)); best = None
    for r in np.geomspace(6, 300, 12):
        for a in (.5, 2.5): s = least_squares(lambda q: w * (P(q) - np.log(f)), [np.log(np.median(f[-4:])), a, np.log(r)], loss='soft_l1', f_scale=.05, bounds=([np.log(25), -3, 1], [np.log(130), 6, 6.2])); best = s if best is None or s.cost < best.cost else best
    q = best.x; return np.exp(q[0]), np.exp(q[1]) / A2 ** M, np.exp(q[2]) / (2 * M), t, f, np.exp(P(q))
if __name__ == '__main__':
    f0, B, fall, t, f, p = guess(nz.real((1,), sys.argv[1])[0]['x']); print(f'start={B:.0f} fall={fall:.0f} pitch={f0:.0f}')
    print('  ms  ' + ' '.join(f'{1e3 * q:4.0f}' for q in t) + '\n  Hz  ' + ' '.join(f'{q:4.0f}' for q in f) + '\n  fit ' + ' '.join(f'{q:4.0f}' for q in p), file=sys.stderr)
