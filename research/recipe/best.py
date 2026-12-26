"""The best of the three starts becomes <name>.npz      python best.py <name> ...   (modifier-venv)
Best = the fitter's score, plus up to .1 for whatever is left to noise below 300 Hz where another start found a real wave: down there the same hit comes out the same every time, and a note made of noise wobbles."""
import sys, os, shutil
from engine import *
O = os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/'
def low(x): return np.fft.irfft(np.fft.rfft(x) * (np.fft.rfftfreq(len(x), 1 / SR) < 300), len(x))
def wave(r, x):
    with torch.no_grad(): y = num(tones(r, r['n']) + push(r, r['n']))
    a, b = low(x), low(y); return max(0., 1 - ((a - b) ** 2).sum() / (a ** 2).sum())
def pick(n, starts=range(3), lows=.1):
    """the best start becomes the recipe; gives how much of the lows it found as a wave, 0 - 1. lows: what finding them is worth, 0 for a hat, which has none"""
    x = np.load(f'{O}{n}.npy'); R = [load(f'{O}{n}_s{s}.npz') for s in starts]; J = [float(r['J']) for r in R]; w = [wave(r, x) for r in R]; b = int(np.argmin([j - lows * v for j, v in zip(J, w)])); shutil.copy(f'{O}{n}_s{list(starts)[b]}.npz', f'{O}{n}.npz'); print(n, 'best start', list(starts)[b], [round(j, 4) for j in J], 'lows as a wave', [f'{100 * v:.0f}%' for v in w]); return w[b]
if __name__ == '__main__':
    for n in sys.argv[1:]: pick(n)
