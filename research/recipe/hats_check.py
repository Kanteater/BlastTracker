"""Does the plugin's engine play an open hat the way the lab does?   python hats_check.py <drum file> <recipe.npz> ...   (bp-venv, after Tests/build_drum_test.sh)
1 the notes alone, variation off: must be the same wave (off by, dB under it). 2 the noise and whole hits: average level by band and moment. 3 how much hits differ."""
import sys, os, json, subprocess, tempfile; from hats_open import *
EXE = os.environ.get('TMPDIR', '/tmp') + '/drum_test'; SEC = 3.
def live(p, jobs, fs=44100):
    J = json.load(open(p))['loudness']; f = tempfile.mktemp(suffix='.f32'); o = subprocess.run([EXE, p, f, str(fs)] + [','.join([str(s), str(n), str(q), str(a)] + [f'{k}={v}' for k, v in kn.items()]) for s, n, q, a, kn in jobs], capture_output=True, text=True, env=dict(os.environ, DRUM_SECONDS=str(SEC)))
    if o.returncode: sys.exit(o.stderr + o.stdout)
    y = np.fromfile(f, np.float32).reshape(len(jobs), -1).astype(float); os.remove(f); g = np.array([10 ** ((J['full'] + .21 * (s - 100) - np.interp(s, J['strength'], J['db'][0])) / 20) for s, *_ in jobs]); return np.pad(y / g[:, None], ((0, 0), (LEAD, 0))), o.stdout.strip()
if __name__ == '__main__':
    for p, q in zip(sys.argv[1::2], sys.argv[2::2]):
        r = dict(np.load(q)); at = json.load(open(p))['at']; N = LEAD + int(SEC * SR); r['n'] = N; T = lambda x: 10 ** (table(x[:N]) / 10); K = 8; S = (100, 60, 20); dB = lambda v: 10 * np.log10(v + 1e-14); assert all(np.isfinite(r[k]).all() for k in ('B', 'duck', 'E'))
        Y, say = live(p, [(s, 0, 1, 1, dict(variation=0)) for s in S]); a = [hit(r, .21 * (s - at), 1, 0., parts=True)[0] for s in S]; print(os.path.basename(p)); print('  notes alone (100, 60, 20 %), difference under the sound itself:', ' '.join(f'{dB(((u - v[:N]) ** 2).sum() / (u ** 2).sum()):.0f}' for u, v in zip(a, Y)), 'dB')
        for lab, parts, s, w in (('noise', 2, 100, 0), ('noise', 2, 20, 0), ('whole hits', 15, 100, 1), ('whole hits', 15, 20, 1)):
            Y, say = live(p, [(s, 0, 50 + i, parts, dict(variation=w)) for i in range(K)]); Z = [hit(r, .21 * (s - at), 90 + i, float(w), parts=True) for i in range(K)]; Z = [z[1] if parts == 2 else z[0] + z[1] for z in Z]; A = np.array([T(y) for y in Y]); B = np.array([T(z) for z in Z]); ok = B.mean(0) > B.mean(0).max() * 10 ** -4.5; e = (dB(A.mean(0)) - dB(B.mean(0)))[ok]
            print(f'  {lab} at {s} %: off by {np.abs(e).mean():.1f} dB on average, {e.mean():+.1f} on the whole, worst {np.abs(e).max():.1f}; hit to hit {dB(A).std(0)[ok].mean():.1f} dB live, {dB(B).std(0)[ok].mean():.1f} in the lab')
        print('  ' + say.split(': ', 1)[1])
