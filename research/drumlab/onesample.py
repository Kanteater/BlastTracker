"""Any single sound -> working file for the one-hit tools.   python onesample.py <file.wav> <name> [start ms]   -> ../out/one/<name>.wav, known to every tool as recording set <name>24
44.1 kHz mono, cut at the strike, and a very quiet hiss (-60 dB) behind it, so that the end of the sample counts as "nothing to hear" and not as perfect silence."""
import os, sys, numpy as np, soundfile as sf
from math import gcd
from scipy.signal import resample_poly
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'one')
if __name__ == '__main__':
    x, sr = sf.read(sys.argv[1], always_2d=True); x = x.mean(1); a = float(sys.argv[3]) if len(sys.argv) > 3 else 0.; x = x[int(a * sr / 1e3):]; g = gcd(sr, 44100); y = resample_poly(np.r_[x, np.zeros(sr // 50)], 44100 // g, sr // g); m = np.abs(x).max() / .5; os.makedirs(OUT, exist_ok=True)          # peak at 0.5, room for the resampler's overshoot
    z = 1e-3 * np.random.default_rng(1).standard_normal(max(len(y) + 13230, 44100)) * .5; z[:len(y)] += y / m; sf.write(f'{OUT}/{sys.argv[2]}.wav', z, 44100, 'FLOAT'); print(sys.argv[2], round(len(x) / sr, 3), 's of sound')
