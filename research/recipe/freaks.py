"""Does any hit stick out like a different drum? Every overtone of every loud hit against the average of its strength, next to what the real takes do; and how close the hardest hits are to the real ones.
python freaks.py <drum> [folder with the sounds, v3/ for the older ones]   (bp-venv, after snare_render.py)"""
import sys; from shell import *; from snare_kits_page import R, RL, DR
n = sys.argv[1]; S = np.load(OUT + (sys.argv[2] if len(sys.argv) > 2 else '') + f'snare_{n}.npz'); F = np.fft.rfftfreq(1 << 15, 1 / SR); TM = ((.02, .09), (.09, .2)); norm = lambda x: np.asarray(x, float) / 10 ** (level(np.asarray(x, float)) / 20)
def spec(x): x = norm(x); return [np.abs(np.fft.rfft(x[LEAD + int(a * SR):LEAD + int(b * SR)] * np.hanning(int(b * SR) - int(a * SR)), 1 << 15)) ** 2 for a, b in TM]
top = RL[n](100); M = np.mean([spec(R[n][k])[0] + spec(R[n][k])[1] for k in top], 0); f0 = []          # the eight strongest overtones of the real drum
for i in np.argsort(-np.where((F > 150) & (F < 1500), M, 0)):
    if all(abs(np.log(F[i] / g)) > .09 for g in f0): f0.append(F[i])
    if len(f0) == 8: break
f0 = np.sort(f0); lv = lambda x: np.array([[10 * np.log10(s[(F > f * .96) & (F < f * 1.04)].sum() + 1e-12) for f in f0] for s in spec(x)]); most = lambda Q: max(((q - np.mean(Q, 0)).max() for q in Q)); sd = lambda Q: np.mean(np.std(Q, 0))
at = DR[n][0]; mine = {p: {k: lv(S[k]) for k in S.files if k.startswith(f'{p}|1|1|')} for p in (at, 95, 100)}; mine = {p: v for p, v in mine.items() if len(v) > 4}; real = {p: [lv(R[n][k]) for k in RL[n](p)] for p in (at, 100)}
print(f'{n:7s} an overtone sticks out at most, dB: real ' + ', '.join(f'{most(v):.1f}' for v in real.values()) + ' | recipe ' + ', '.join(f'{p}%: {most(list(v.values())):.1f}' for p, v in mine.items()) + ' | usual spread: real ' + ', '.join(f'{sd(v):.1f}' for v in real.values()) + ' recipe ' + ', '.join(f'{sd(list(v.values())):.1f}' for v in mine.values()))
B = ((130, 420), (420, 1700), (1700, 4000), (4000, 14000)); W2 = ((-.001, .009), (.016, .035), (.035, .08), (.08, .16), (.16, .3)); bp = lambda x, lo, hi: np.fft.irfft(np.fft.rfft(x) * ((np.fft.rfftfreq(len(x), 1 / SR) > lo) & (np.fft.rfftfreq(len(x), 1 / SR) < hi)), len(x)) ** 2; tab = lambda Q: np.array([[10 * np.log10(np.mean([y[LEAD + int(a * SR):LEAD + int(b * SR)].mean() for y in Y]) + 1e-15) for a, b in W2] for Y in [[bp(norm(q), *z) for q in Q] for z in B]])
e = tab([S[f'100|1|1|{i}'] for i in range(8) if f'100|1|1|{i}' in S.files]) - tab([R[n][k] for k in top]); print('        100 % minus the real hardest hits, dB, highs only: ' + ' | '.join(' '.join(f'{v:4.1f}' for v in r) for r in e[2:]) + f'   average miss, all bands {np.abs(e).mean():.1f}')
bad = [k for k in S.files if k != 'wild' and (not np.isfinite(S[k]).all() or np.abs(S[k]).max() < 1e-4)]; print('        faulty sounds:', bad or 'none')
