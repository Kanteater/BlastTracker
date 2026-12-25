"""How loud are slap and hiss next to the rest of the hit?   python slap.py heard [page.html]   (the pairs in the blind test page)   |   python slap.py <strengths, e.g. 45> [copies]
Everything is loudness matched first, the way the page plays it. Numbers: copy minus real, dB, by band and time; then how much single hits scatter."""
import sys, io, os, re, json, base64, time, numpy as np, soundfile as sf, core, noise as nz
from scipy.signal import resample_poly, lfilter
SR = nz.SR; FB = [(60, 200), (200, 700), (700, 2000), (2000, 4200), (4200, 8000), (8000, 16000)]; TW = [(-.002, .004), (.004, .012), (.012, .03), (.03, .07), (.07, .15)]
def kweight(x):
    y = resample_poly(x, 160, 147); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y)
    y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y); return np.sqrt((y[:int(.4 * 48000)] ** 2).mean())
def table(x):
    """Band by time levels in dB after loudness matching, plus peak against loudness (last entry)."""
    x = x / kweight(x); o = []
    for lo, hi in FB: y = core.bp(x, SR, lo, hi, 3) ** 2; o.append([core.db(y[int((nz.LEAD + a) * SR):int((nz.LEAD + b) * SR)].mean()) for a, b in TW])
    return np.array(o)
def slap(x): x = x / kweight(x); i = int(nz.LEAD * SR); return np.array([core.db(core.bp(x, SR, lo, 16000, 3)[i - 90:i + int(.03 * SR)].__pow__(2).mean()) for lo in (700, 2000, 4200)] + [core.db(np.abs(core.bp(x, SR, 700, 16000, 3)).max() ** 2)])
def show(d, t): print(t); print('  band Hz        ' + ''.join(f'{1e3 * a:.0f}-{1e3 * b:.0f} ms'.rjust(11) for a, b in TW)); [print(f'  {lo:5d}-{hi:<6d}   ' + ''.join(f'{v:+11.1f}' for v in r)) for (lo, hi), r in zip(FB, d)]
if __name__ == '__main__':
    if sys.argv[1] == 'heard':
        D = json.loads(re.search(r'const D=(\{.*?\});const \$', open(os.path.dirname(os.path.abspath(__file__)) + '/../listen/' + (sys.argv[2] if len(sys.argv) > 2 else 'Kick copy test 3.html')).read(), re.S).group(1)); A = D['audio']['blind']; w = sf.read(io.BytesIO(base64.b64decode(A['wav'])))[0].reshape(A['n'], -1); S = D['strengths']
        T = [table(x) for x in w]; Q = [slap(x) for x in w]
        for i, l in enumerate(S): print(f'strength {l}: copy minus real, first 30 ms:  above 700 Hz {Q[2*i+1][0]-Q[2*i][0]:+.1f}  above 2k {Q[2*i+1][1]-Q[2*i][1]:+.1f}  above 4.2k {Q[2*i+1][2]-Q[2*i][2]:+.1f}  slap peak {Q[2*i+1][3]-Q[2*i][3]:+.1f} dB')
        show(np.mean([T[2 * i + 1] - T[2 * i] for i, l in enumerate(S) if l > 3], 0), 'the hard pairs, average'); show(np.mean([T[2 * i + 1] - T[2 * i] for i, l in enumerate(S) if l < 4], 0), 'the softer pairs, average'); sys.exit()
    import kick2, render as rd; t0 = time.time(); s, H, v = kick2.load(); X = nz.real(); rng = np.random.default_rng(11); n = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    for l in [int(c) for c in sys.argv[1]]:
        R = [h['x'] for h in X if h['layer'] == l]; C = [rd.hit(s, v, v.mark[l - 1] + v.jitter(v.mark[l - 1]) * rng.standard_normal(), rng) + rd.hiss(s, int(.6 * SR), rng) for _ in range(n)]; a, c = [np.array([table(x) for x in q]) for q in (R, C)]; p, q = [np.array([slap(x) for x in z]) for z in (R, C)]
        show(c.mean(0) - a.mean(0), f'strength {l}: average of {n} copies minus {len(R)} real hits'); f = lambda z: ' '.join(f'{k:5.1f}' for k in z)
        print('  first 30 ms, above 700 / 2k / 4.2k Hz, slap peak:  copy minus real ' + f(q.mean(0) - p.mean(0)) + ' | scatter real ' + f(p.std(0, ddof=1)) + ' | scatter copy ' + f(q.std(0, ddof=1)) + ' | loudest copy over loudest real ' + f(q.max(0) - p.max(0)) + ' | copies louder than every real one % ' + f(100 * (q > p.max(0)).mean(0)))
    print(f'({time.time() - t0:.0f}s)')
