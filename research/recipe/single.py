"""One sound of any kind and rate -> a target for the fitter.   python single.py <file.wav> <name> [start ms]   (bp-venv)   -> ../out/recipe/<name>.npy (to fit), <name>_rec.npy (to listen to)
Rumble under 20 Hz goes: nobody hears it, but it eats headroom and gives the fitter work.
A sample that is still sounding when its file ends was cut off. The fitter then gets it only up to there, so it doesn't build the sudden stop; the recipe rings out by itself (behave.handles, sec=).
Clipping (flat tops) and an old sampler's rate are read from the file into <name>_fin.npz, for behave.dress. The fitter never sees them."""
import sys, re; from targets import *; from math import gcd; from scipy.signal import resample_poly, butter, sosfilt
if __name__ == '__main__':
    x, sr = sf.read(sys.argv[1], always_2d=True); x = sosfilt(butter(2, 20, 'high', fs=sr, output='sos'), x.mean(1)); a = float(sys.argv[3]) if len(sys.argv) > 3 else 1e3 * np.argmax(np.abs(x) > .05 * np.abs(x).max()) / sr; x = x[max(0, int(a * sr / 1e3)):int((5. + a / 1e3) * sr)].copy(); m = int(.015 * sr)
    end = 20 * np.log10(np.abs(x[-m:]).max() / np.abs(x).max() + 1e-9); f = x.copy(); f[-m:] *= np.linspace(1, 0, m) ** 2; g = gcd(sr, SR); up = lambda q: np.r_[np.zeros(LEAD), resample_poly(np.r_[q, np.zeros(sr // 50)], SR // g, sr // g)]; rec = np.r_[up(f), np.zeros(int(.5 * SR))]; k = .5 / np.abs(rec).max(); np.save(OUT + sys.argv[2] + '_rec.npy', rec * k)
    n = LEAD + int((len(x) / sr - .003) * SR) if end > -45 else len(rec) - int(.3 * SR); np.save(OUT + sys.argv[2] + '.npy', (up(x) if end > -45 else rec)[:n] * k); fin = {}; raw = glob.glob(re.sub(r'_C-5.*', '', sys.argv[1]) + '_raw_*Hz.wav') if '_C-5' in sys.argv[1] else []; v = sf.read(raw[0], always_2d=True)[0].mean(1) if raw else sf.read(sys.argv[1], always_2d=True)[0].mean(1)
    if raw: fin.update(rate=float(re.search(r'_raw_(\d+)Hz', raw[0]).group(1)), bits=8.)
    pin = np.abs(v) > .985 * np.abs(v).max(); pin[1:-1] &= pin[:-2] | pin[2:]; share = pin.mean()          # flat tops: neighbours both at the ceiling
    if raw or share > .03: fin.update(top=np.abs(v).max() * k, share=share); np.savez(OUT + sys.argv[2] + '_fin.npz', **fin); print('finish:', {q: round(float(w), 3) for q, w in fin.items()})
    print(sys.argv[2], round(len(x) / sr, 3), 's of sound,', f'cut off {-end:.0f} dB under its peak' if end > -45 else 'rings out', ', to fit', round((n - LEAD) / SR, 3), 's')
