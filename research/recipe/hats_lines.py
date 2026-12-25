"""How many steady lines is a ringing hat made of? Peaks of a 1.2 s spectrum (from 100 ms on) that come back within 2 Hz in another equally hard hit, against plain hiss with the same colour and fade.
python hats_lines.py   (bp-venv)"""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMBA_NUM_THREADS')})
import warnings, numpy as np; warnings.filterwarnings('ignore')
from toms_sets import *; from bands import *
from scipy.signal import find_peaks; from scipy.ndimage import median_filter
G = ((200, 700), (700, 1700), (1700, 4500), (4500, 8000), (8000, 16000)); N = int(1.2 * SR); NF = 2 ** 18; F = np.arange(NF // 2 + 1) * SR / NF
def spec(x, a=.1):
    y = x[LEAD + int(a * SR):][:N]; y = np.pad(y, (0, N - len(y))); return np.abs(np.fft.rfft(y * np.hanning(N), NF)) ** 2
def peaks(P):
    s = 10 * np.log10(P + 1e-30); m = median_filter(s[::4], 301, mode='nearest').repeat(4)[:len(s)]; i, _ = find_peaks(s, height=m + 9, prominence=6); return i          # 9 dB over the neighbourhood (about 200 Hz)
def hiss(x, seed):
    """the same sound with its lines scrambled: same colour and same loudness course, no steady lines"""
    r = np.random.default_rng(seed); y = np.fft.irfft(np.sqrt(np.convolve(np.abs(np.fft.rfft(x)) ** 2, np.ones(401) / 401, 'same')) * np.exp(2j * np.pi * r.random(len(x) // 2 + 1)), len(x)); return y
if __name__ == '__main__':
    print('peaks per band that two equal hits share (all peaks) and the share of the energy within 2 Hz of them, % | plain hiss, the same way\n' + ' ' * 14 + ' '.join(f'{a}-{b}'.center(17) for a, b in G))
    for n in ('dp open', 'rusty half', 'rusty open', 'unruly half', 'unruly open', 'naked open', 'sm open'):
        H = HATS[n]; top = max(h[1] for h in H); X = [cut(h[0], 2.)[0] for h in H if h[1] == top][:4]
        for lab, Z in (('', X), ('hiss', [hiss(x, i) for i, x in enumerate(X)])):
            S = [spec(x) for x in Z]; I = [peaks(P) for P in S]; out = []
            for a, b in G:
                c = []; al = []; e = []
                for j in range(len(Z)):
                    k = (j + 1) % len(Z); u = I[j][(F[I[j]] >= a) & (F[I[j]] < b)]; v = I[k]; w = np.array([q for q in u if len(v) and np.abs(F[v] - F[q]).min() < 2.], int); c.append(len(w)); al.append(len(u)); m = np.zeros(len(F), bool)
                    for q in w: m[max(0, q - 12):q + 13] = 1
                    z = (F >= a) & (F < b); e.append(100 * S[j][z & m].sum() / S[j][z].sum())
                out.append(f'{np.mean(c):4.0f} ({np.mean(al):3.0f}) {np.mean(e):3.0f} %')
            print(f'{n if not lab else "   " + lab:14s}' + ' '.join(q.center(17) for q in out), flush=True)
