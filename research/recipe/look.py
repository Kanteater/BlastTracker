"""How close is a recipe to its recording?   python look.py <name> <recipe> ...   (modifier-venv)
Level by band and moment: recipe minus recording, dB (average of 8 fresh hits); only where the recording is within 60 dB of its loudest cell. Plus what the recipe is made of."""
import sys, os, numpy as np
from engine import *
OUT = os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/'
from bands import EB, ET, table
if __name__ == '__main__':
    x = np.load(OUT + sys.argv[1] + '.npy'); T = table(x); ok = T > T.max() - 60; cols = ' '.join(f'{1e3 * e:5.0f}' for e in ET[1:T.shape[1] + 1])
    for name in sys.argv[2:]:
        r = load(OUT + name + '.npz'); P = [play(r, seed=s, parts=True) for s in range(8)]; M = 10 * np.log10(np.mean([10 ** (table(a + b) / 10) for a, b in P], 0)); D = np.where(ok, M - T, np.nan); f = np.exp(num(r['lf'])); a, b = P[0]; e = lambda z: (z ** 2).sum()
        lo = lambda z: np.fft.irfft(np.fft.rfft(z) * (np.fft.rfftfreq(len(z), 1 / SR) < 300), len(z)); al = 100 * (1 - e(lo(x) - lo(a)) / e(lo(x)))
        print(f'{name}: average miss {np.nanmean(np.abs(D)):.1f} dB, one fresh hit {np.mean([np.nanmean(np.abs(np.where(ok, table(p + q) - T, np.nan))) for p, q in P]):.1f}, wave below 300 Hz explained {al:.0f}% | {len(f)} tones ({(f < 200).sum()} below 200 Hz, {((f >= 200) & (f < 1000)).sum()} to 1 kHz, {(f >= 1000).sum()} above), noise is {100 * e(b) / (e(a) + e(b)):.0f}% of the energy | push {1e3 * math.exp(float(r["ltau"])):.2f} ms, bend {math.exp(float(r["lB"])):.2f} at {math.exp(float(r["lk"])):.0f}/s | J {float(r.get("J", np.nan)):.4f}')
        if len(sys.argv) == 3:
            print('   Hz \\ until ms ' + cols)
            for (p, q), d in zip(zip(EB[:-1], EB[1:]), D): print(f'  {p:5.0f}-{q:<6.0f}   ' + ' '.join('    .' if np.isnan(v) else f'{v:5.1f}' for v in d))
            s = 1 / (1 + np.exp(-num(r['sh']))); Z = np.hypot(*num(r['c']).T) * reach(f, 0); k = np.argsort(f); print('  tones Hz (fade in ms to -60 dB, size dB): ' + ', '.join(f'{f[i]:.0f} ({6908 / math.exp(float(r["ld"][i])):.0f}, {20 * np.log10(Z[i]):.0f})' for i in k))
