"""How close is a finished drum file, as the plugin plays it, to the sample it was made from?   python made_check.py <drum.blastdrum> <what it learned from.npy> ...   (modifier-venv, after Tests/build_drum_test.sh)
Average miss by third-octave band in the first 30 ms / 30-120 / 120-350, of 12 different hits at the sample's own strength, both at the same level. Bands more than 50 dB under the loudest don't count: nobody hears them."""
import sys, os, json, subprocess, tempfile, numpy as np
SR = 44100; LEAD = 441; EXE = os.environ.get('TMPDIR', '/tmp') + '/drum_test'; F = np.fft.rfftfreq(1 << 15, 1 / SR); FQ = 25. * 2 ** (np.arange(1, 28) / 3); W = ((0, .03), (.03, .12), (.12, .35))
def one(x, a, b): s = np.abs(np.fft.rfft(np.pad(x, (0, 40000))[LEAD + int(a * SR):LEAD + int(b * SR)], 1 << 15)) ** 2; return np.array([s[(F > q / 2 ** (1 / 6)) & (F < q * 2 ** (1 / 6))].mean() for q in FQ])
def play(p, jobs): f = tempfile.mktemp(suffix='.f32'); o = subprocess.run([EXE, p, f, str(SR)] + jobs, capture_output=True, text=True); y = np.fromfile(f, np.float32).reshape(len(jobs), -1).astype(float); os.remove(f); return np.pad(y, ((0, 0), (LEAD, 0)))
if __name__ == '__main__':
    for p, q in zip(sys.argv[1::2], sys.argv[2::2]):
        J = json.load(open(p)); x = np.load(q); lev = lambda v: v / np.sqrt((v[LEAD:LEAD + int(.08 * SR)] ** 2).mean()); Y = play(p, [f'{J["at"]:.0f},0,{100 + i},15' for i in range(12)]); out = []; far = []
        for a, b in W:
            t = 10 * np.log10(one(lev(x), a, b) + 1e-12); Z = np.array([one(lev(y), a, b) for y in Y]); m = 10 * np.log10(Z.mean(0) + 1e-12); out.append((t, m, a))
        top = max(t.max() for t, _, _ in out); miss = []
        for t, m, a in out: ok = t > top - 50; miss.append(np.abs(m - t)[ok].mean() if ok.any() else np.nan); far += [(m[i] - t[i], FQ[i], a) for i in np.flatnonzero(ok)]
        far.sort(key=lambda v: -abs(v[0])); print(f'{J["name"]}: average miss ' + ' / '.join(f'{v:.1f}' for v in miss) + ' dB; furthest off ' + ', '.join(f'{d:+.0f} dB at {f:.0f} Hz from {1e3 * a:.0f} ms' for d, f, a in far[:3]), flush=True)
