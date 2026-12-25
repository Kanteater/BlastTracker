"""Does a drum made from a long sample last as it should?   python long_check.py <drum.blastdrum> <the sample, or what it learned from.npy> [seconds]   (bp-venv, after Tests/build_drum_test.sh)
How the sound fades, whole and in four ranges (dB against the first 80 ms, 60 ms windows, average of 8 hits at the sample's own strength), and the loudest low notes: pitch and level early and late."""
import sys, os, json, numpy as np
AT = (.05, .1, .2, .4, .8, 1.2, 2, 3); BANDS = ((30, 20000), (40, 150), (150, 400), (400, 2000), (2000, 16000))
def fade(x, lo, hi, at):
    n = len(x) + SR // 4; F = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(np.fft.rfft(x, n) * ((F >= lo) & (F < hi)), n) ** 2; w = int(.03 * SR); return [y[max(0, LEAD + int(t * SR) - w):LEAD + int(t * SR) + w].mean() for t in at]
def note(x, a, b):
    """the strongest note between 75 and 450 Hz from a to b (s): its pitch, and its power"""
    s = x[LEAD + int(a * SR):LEAD + int(b * SR)]; s = s * np.hanning(len(s)); P = np.abs(np.fft.rfft(s, 1 << 18)) ** 2 / len(s); F = np.fft.rfftfreq(1 << 18, 1 / SR); k = (F > 75) & (F < 450); i = int(np.argmax(np.where(k, P, 0))); return F[i], P[(F > F[i] / 1.06) & (F < F[i] * 1.06)].sum()
if __name__ == '__main__':
    p, q = sys.argv[1:3]
    if q.endswith('.npy'): x = np.load(q)
    else: from drop import cut; x = cut(q, most=5.)[0]
    sec = float(sys.argv[3]) if len(sys.argv) > 3 else (len(x) - 441) / 44100; os.environ['DRUM_SECONDS'] = str(sec + .3); from made_check import play, SR, LEAD
    J = json.load(open(p)); Y = play(p, [f'{J["at"]:.0f},0,{100 + i},15' for i in range(8)]); lev = lambda v: v / np.sqrt((v[LEAD:LEAD + int(.08 * SR)] ** 2).mean()); x = lev(x); Y = np.array([lev(y) for y in Y]); at = [t for t in AT if t < sec - .03]; dB = lambda v: 10 * np.log10(np.asarray(v) + 1e-9); f = lambda v: ' '.join(f'{q:4.0f}' for q in v)
    print(f'{J["name"]}: learned from {J["dur"]:.2f} s, {len(J["tones"])} tones; at ' + ' '.join(f'{t:g}' for t in at) + ' s')
    for lo, hi in BANDS: a = dB(fade(x, lo, hi, at)); b = dB(np.mean([fade(y, lo, hi, at) for y in Y], 0)); print(f'  {"all" if hi == 20000 else f"{lo}-{hi} Hz":>14}  sample {f(a)} | drum {f(b)} | off {f(b - a)}')
    for a, b in ((.03, .18), (.2, .5), (.8, 1.2), (1.5, 2.5)):
        if b < sec: u = note(x, a, b); v = [note(y, a, b) for y in Y]; print(f'  main note {a:g}-{b:g} s: sample {u[0]:.1f} Hz {dB(u[1]):.0f} dB | drum {np.median([q[0] for q in v]):.1f} Hz (from {min(q[0] for q in v):.0f} to {max(q[0] for q in v):.0f}) {dB(np.mean([q[1] for q in v])):.0f} dB')
