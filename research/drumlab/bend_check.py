"""Second, independent look at pitch bend: follow the lowest tone directly (no fitting) and compare its pitch with how
strongly it is moving at that moment. A stretching head gives one curve for all strengths."""
import sys, os, pickle, warnings; import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); warnings.filterwarnings('ignore'); import core, fake, kicks
from scipy.signal import hilbert, butter, sosfiltfilt
W = [(50, 70), (70, 95), (95, 130), (130, 180), (180, 250), (250, 350), (350, 480)]
def follow(y, lo, hi, noise):
    """pitch (Hz) and level (dB) of the tone between lo and hi, in the windows W after the hit"""
    y = np.concatenate([np.zeros(200), y[:900], np.zeros(200)]); z = hilbert(sosfiltfilt(butter(3, [lo, hi], 'bandpass', fs=1000, output='sos'), y))
    f = np.gradient(np.unwrap(np.angle(z))) * 1000 / 2 / np.pi; a = np.abs(z) ** 2; o = []
    for p, q in W:
        s = slice(200 + p, 200 + q); ok = a[s].mean() > 30 * noise ** 2 and 200 + q < 200 + 900
        o.append((float((f[s] * a[s]).sum() / a[s].sum()), float(core.db(a[s].mean()))) if ok else (np.nan, np.nan))
    return np.array(o)
def show(title, G, lo, hi):
    print(f'\n== {title}: pitch in Hz [level dB], by ms after the hit'); print('            ' + ''.join(f'{a:>8d}-{b:<8d}' for a, b in W))
    for k, hits in G:
        Q = np.array([follow(y, lo, hi, nz) for y, nz in hits]); m = np.nanmean(Q, 0); sd = np.nanstd(Q[:, :, 0], 0)
        print(f'  {k:9s} ' + ''.join(f'{a:6.1f}±{s:<3.1f}[{b:4.0f}] ' if np.isfinite(a) else f'{"?":>17s}' for (a, b), s in zip(m, sd)))
def fakes(**kw):
    G = []
    for s in (0, .25, .5, .75, 1):
        h = []
        for r in range(3): x, sr, _ = fake.hit(s, np.random.default_rng(r + int(100 * s)), **kw); b = core.basics(x=x, sr=sr); h.append((b['slow'], b['noise_rms']))
        G.append((f's={s:.2f}', h))
    return G
A = dict(f=(41.3, 73, 77.5), fade=(20, 34, 29), lev=(1, .5, .4), dur=1.5)
if __name__ != '__main__': pass
elif sys.argv[1] == 'fake':
    show('FAKE no bend', fakes(**A), 28, 58); show('FAKE bend 300 cents at the hardest, tau 85 ms', fakes(bend=(0, 300), tau=.085, **A), 28, 58)
    show('FAKE damped, no bend', fakes(f=(41.2, 71.6, 93), fade=(47, 60, 65), lev=(1, .5, .3), dur=1.5), 28, 58)
else:
    for n, lo, hi in (('anechoic', 28, 58), ('anechoic_damped', 28, 58), ('sm', 22, 55), ('rusty24', 18, 50)):
        H, _ = pickle.load(open(f'{kicks.OUT}/{n}.pkl', 'rb')); L = sorted({h['layer'] for h in H}); L = L if len(L) < 9 else L[::len(L) // 6]
        show(n, [(f'layer {l}', [(h['slow'], h['noise_rms']) for h in H if h['layer'] == l and len(h['slow']) >= 900]) for l in L], lo, hi)
