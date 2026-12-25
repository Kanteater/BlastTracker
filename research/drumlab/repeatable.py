"""How much of a hit is the same from repeat to repeat?  For each strength, band and time slot: share of each hit explained by the average of the
other repeats (after lining them up and matching loudness).  100% = exactly repeatable (tones), 0% = different every time (noise)."""
import numpy as np, kicks, core
B = [(25, 60), (60, 150), (150, 300), (300, 600), (600, 1200), (1200, 2500), (2500, 6000), (6000, 14000)]; T = [(0, 5), (5, 15), (15, 40), (40, 120), (120, 400)]
def hits(name, l, n=int(.5 * 44100)):
    X = []
    for p, k, r in kicks.SETS[name]():
        if k == l: x, sr = core.load(p); x, a = core.align(x, sr); x = x[a - 400:a - 400 + n]; X.append(np.pad(x, (0, n - len(x))))
    return np.array(X), sr
def lineup(X, sr, lo=60, hi=1200, rng=130):
    Y = np.array([core.bp(x, sr, lo, hi, 2) for x in X])[:, :4000]; ref = Y[np.argsort([np.abs(y).max() for y in Y])[len(Y) // 2]]; O = []
    for _ in range(2):
        S = []
        for y in Y: c = [np.dot(np.roll(y, -k)[200:3500], ref[200:3500]) / np.linalg.norm(np.roll(y, -k)[200:3500]) for k in range(-rng, rng + 1)]; S.append(int(np.argmax(c)) - rng)
        ref = np.mean([np.roll(y, -k) / np.linalg.norm(y) for y, k in zip(Y, S)], 0)
    return np.array([np.roll(x, -k) for x, k in zip(X, S)]), S
if __name__ == '__main__':
    for l in (1, 3, 5):
        X, sr = hits('anechoic', l); X, S = lineup(X, sr); print(f'\nstrength {l}: {len(X)} hits, shifts {S}'); print('   band Hz       ' + ''.join(f'{a:>5d}-{b:<3d}ms' for a, b in T))
        for lo, hi in B:
            Y = np.array([core.bp(x, sr, lo, hi, 2) for x in X]); o = []
            for a, b in T:
                Z = Y[:, 400 + int(a * sr / 1e3):400 + int(b * sr / 1e3)]; e = []
                for i in range(len(Z)): m = np.delete(Z, i, 0).mean(0); e.append(1 - ((Z[i] - m * (Z[i] @ m) / (m @ m)) ** 2).sum() / (Z[i] ** 2).sum())
                o.append(100 * np.median(e))
            print(f'   {lo:5d}-{hi:<6d}  ' + ''.join(f'{v:9.0f}% ' for v in o))
