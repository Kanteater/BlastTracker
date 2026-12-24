"""Does the plugin's engine (Source/DrumEngine.h) play what the lab plays?   python live_check.py <folder with drums> <name> ...   (modifier-venv, after Tests/build_drum_test.sh)
1 everything but the noise, with variation off: must be the same wave. Off by, dB under the hit itself.   2 the noise: average level by band and moment.   3 variation: how much hits differ."""
import sys, os, json, subprocess, tempfile; from behave import *; from export import opened, KICKS, SNARES; from bands import table, ET
EXE = os.environ.get('TMPDIR', '/tmp') + '/drum_test'; NAMES = {**KICKS, **SNARES}
def live(name, jobs, fs=44100):
    """jobs: (strength, note, seed, parts, {knob: value}) -> hits as the lab's (lead-in of 441 samples, the volume the plugin puts on taken off again)"""
    p = os.path.join(FOLDER, NAMES[name] + '.blastdrum'); J = json.load(open(p))['loudness']; f = tempfile.mktemp(suffix='.f32'); o = subprocess.run([EXE, p, f, str(fs)] + [','.join([str(s), str(n), str(q), str(a)] + [f'{k}={v}' for k, v in kn.items()]) for s, n, q, a, kn in jobs], capture_output=True, text=True)
    if o.returncode: sys.exit(o.stderr + o.stdout)
    y = np.fromfile(f, np.float32).reshape(len(jobs), -1).astype(float); os.remove(f); g = []
    for s, n, q, a, kn in jobs: c = kn.get('clip', 0); D = np.array([np.interp(s, J['strength'], v) for v in J['db']]); g.append(10 ** ((J['full'] + .21 * (s - 100) - np.interp(c - 6 if c else -6, J['drive'], D)) / 20))
    return np.pad(y / np.array(g)[:, None], ((0, 0), (LEAD, 0))), o.stdout.strip()
if __name__ == '__main__':
    torch.set_num_threads(1); FOLDER = sys.argv[1]
    for n in sys.argv[2:]:
        r, kind, at, kw, fin, start = opened(n); z = handles(r, sec=1.2); N = LEAD + int(.7 * SR); S = (100, 80, 40); T = lambda x: 10 ** (table(x[:N]) / 10)
        Y, say = live(n, [(s, 0, 1, 9, dict(variation=0)) for s in S]); line = []
        for s, y in zip(S, Y): a, b = hit(z, kind, .21 * (s - at), 1, vary=0, parts=True, **kw); a = a[:N]; line.append(10 * np.log10(((a - y[:N]) ** 2).sum() / (a ** 2).sum()))
        out = [f'{NAMES[n]}\n  wave, variation off (100, 80, 40 %): ' + ' '.join(f'{v:.0f}' for v in line) + ' dB']
        K = 24
        for s in (100, 40):
            Y, say = live(n, [(s, 0, 50 + i, 6, dict(variation=0)) for i in range(K)]); A = np.mean([T(y) for y in Y], 0); B = np.mean([T(hit(z, kind, .21 * (s - at), 90 + i, vary=0, parts=True, **kw)[1]) for i in range(K)], 0); ok = B > B.max() * 1e-6; e = 10 * np.log10(A / B)[ok]; out.append(f'  noise at {s:3d} %: average off by {np.abs(e).mean():.1f} dB, on the whole {e.mean():+.1f}, worst {np.abs(e).max():.1f}')
        Y, say = live(n, [(80, 0, 500 + i, 15, {}) for i in range(K)]); A = np.array([10 * np.log10(T(y) + 1e-12) for y in Y]); B = np.array([10 * np.log10(T(hit(z, kind, .21 * (80 - at), 700 + i, **kw)) + 1e-12) for i in range(K)]); ok = B.mean(0) > B.mean(0).max() - 45; e = (A.mean(0) - B.mean(0))[ok]
        out.append(f'  whole hits: average off by {np.abs(e).mean():.1f} dB (worst {np.abs(e).max():.1f}); hit to hit {A.std(0)[ok].mean():.2f} dB live, {B.std(0)[ok].mean():.2f} in the lab\n  ' + say.split(': ', 1)[1]); print('\n'.join(out), flush=True)
