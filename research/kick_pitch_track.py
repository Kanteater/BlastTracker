"""Re-check of the kick's pitch rise with strike strength (2026-12-21).

measure_layers.py took the strongest frequency of the first 25 ms: far too short a
window for a ~50 Hz tone, and it includes the beater contact. Here the pitch is
followed through time instead: low-pass (forward-backward, so no delay), analytic
signal, instantaneous frequency weighted by energy in short time slots, plus a
cross-check from the gaps between zero crossings.

Usage: ~/dev/bp-venv/bin/python -I research/kick_pitch_track.py <folder with RR1..RRn>
"""
import sys, glob, os, re
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, hilbert
SLOTS = [(5, 15), (15, 25), (25, 40), (40, 60), (60, 90), (90, 130), (130, 200)]

def track(path, lp=130.0):
    x, sr = sf.read(path, always_2d=True); x = x.mean(1); x = x / (np.abs(x).max() + 1e-12)
    on = int(np.argmax(np.abs(x) > 0.05)); pad = int(0.05 * sr)
    x = np.concatenate([np.zeros(pad), x[max(0, on - 1):on + int(0.6 * sr)], np.zeros(pad)])
    y = sosfiltfilt(butter(3, [20, lp], 'bandpass', fs=sr, output='sos'), x)
    z = hilbert(y); ph = np.unwrap(np.angle(z)); f = np.gradient(ph) * sr / 2 / np.pi; a2 = np.abs(z) ** 2
    out = []
    for a, b in SLOTS:
        s = slice(pad + int(a * sr / 1000), pad + int(b * sr / 1000)); w = a2[s]
        out.append((float((f[s] * w).sum() / (w.sum() + 1e-15)), 10 * np.log10(w.mean() / a2.max() + 1e-15)))
    i = np.nonzero(np.diff(np.signbit(y[pad:])))[0]
    c = i - y[pad:][i] / (y[pad:][i + 1] - y[pad:][i]); half = np.diff(c) / sr
    return [o[0] for o in out], [o[1] for o in out], [(c[k] / sr * 1000, 0.5 / half[k]) for k in range(min(8, len(half)))]

root = sys.argv[1]; D = {}
for p in glob.glob(os.path.join(root, 'RR*', '*.wav')):
    D.setdefault(int(re.match(r'(\d+)', os.path.basename(p)).group(1)), []).append(p)
for lp in (130.0, 200.0):
    print(f'\nlow-pass {lp:.0f} Hz: energy-weighted pitch (Hz), mean of repeats, by time after the strike; [level dB]')
    print('layer ' + ''.join(f'{a:>6}-{b:<3}ms   ' for a, b in SLOTS))
    for L in sorted(D)[::4] + [max(D)]:
        R = [track(p, lp) for p in sorted(D[L])]; F = np.array([r[0] for r in R]); A = np.array([r[1] for r in R])
        print(f'{L:5d} ' + ''.join(f'{F[:, k].mean():6.1f}±{F[:, k].std():<3.1f}[{A[:, k].mean():4.0f}]' for k in range(len(SLOTS))))
print('\nhalf-cycle pitch from zero crossings, repeat 1 (time ms: Hz)')
for L in (5, 13, 21, 32): print(L, ' '.join(f'{t:.0f}:{h:.0f}' for t, h in track(sorted(D[L])[0], 200.0)[2]))
