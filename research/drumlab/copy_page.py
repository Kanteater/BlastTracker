"""Builds ../listen/Kick copy test 2.html: blind test, first copy against second, soft to hard, repeats, bend, parts (one file, audio inside)."""
import os, io, re, json, base64, numpy as np, soundfile as sf, render as rd, noise as nz, kick2
from scipy.signal import resample_poly, lfilter
HERE = os.path.dirname(os.path.abspath(__file__)); SR = nz.SR; N = int(.6 * SR); rng = np.random.default_rng(23)
def kweight(x):
    y = resample_poly(x, 160, 147); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y)
    y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y); return np.sqrt((y[:int(.4 * 48000)] ** 2).mean())
def sprite(X):
    X = [x[:N].copy() for x in X]
    for x in X: x[-6000:] *= np.linspace(1, 0, 6000) ** 2; x[:60] *= np.linspace(0, 1, 60)
    k = np.array([kweight(x) for x in X]); pk = np.array([np.abs(x).max() for x in X]); g = 1 / k; g *= .85 / (g * pk).max(); nat = np.full(len(X), .85 / pk.max()); b = io.BytesIO(); sf.write(b, np.concatenate([x / p * .95 for x, p in zip(X, pk)]), SR, 'PCM_16', format='WAV')
    return dict(wav=base64.b64encode(b.getvalue()).decode(), same=[round(float(v), 5) for v in g * pk / .95], nat=[round(float(v), 5) for v in nat * pk / .95], n=len(X))
s, H, v = kick2.load(); R = nz.real(); real = lambda l, i: [h['x'] for h in R if h['layer'] == l and h['rep'] % 2 == 1][i]          # odd repeats: never used for fitting
def copy(l, s=s, v=v, vary=1., spread=1., g=None, **k): return rd.hit(s, v, (v.mark[l - 1] if g is None else g) + spread * v.force * rng.standard_normal(), rng, vary, **k) + rd.hiss(s, N, rng)
mid = lambda l: sorted(range(4), key=lambda i: np.abs(real(l, i)).max())[2]; A = {}
T = [2, 3, 3, 4, 4, 4, 5, 5]; c = {}; pairs = []
for l in T: c[l] = c.get(l, -1) + 1; pairs += [real(l, c[l]), copy(l)]
A['blind'] = sprite(pairs); A['ladder'] = sprite([real(l, mid(l)) for l in range(1, 6)] + [copy(l, spread=0) for l in range(1, 6)])
six = [h['x'] for h in R if h['layer'] == 4][:6]; A['six'] = sprite(six + [copy(4) for _ in range(6)] + [copy(4, vary=0., spread=0)])
old = json.loads(re.search(r'const D=(\{.*?\});const \$', open(f'{HERE}/../listen/Kick copy test.html').read(), re.S).group(1))['audio']['ladder']; w = sf.read(io.BytesIO(base64.b64decode(old['wav'])))[0].reshape(-1, N); first = [w[4 + l] * old['nat'][4 + l] for l in (3, 4, 5)]          # exactly the clips of the first page
A['swoop'] = sprite([q for i, l in enumerate((3, 4, 5)) for q in (real(l, mid(l)), first[i], copy(l, spread=0))])
A['bend'] = sprite([copy(5, vary=0., spread=0, bend=b) for b in (0, .5, 1, 2, 4)])
y, q, z = rd.hit(s, v, v.mark[3], rng, split=True); A['parts'] = sprite([y, q, z, y + q + z])
pat = [5, 2, 3, 2, 4, 2, 3, 3, 5, 1, 3, 2, 4, 3, 4, 5]; rr = {l: [h['x'] for h in R if h['layer'] == l] for l in range(1, 6)}; u = {}
def nxt(l): u[l] = u.get(l, -1) + 1; return rr[l][u[l] % len(rr[l])]
A['pat'] = sprite([nxt(l) for l in pat] + [copy(l) for l in pat]); f0 = s.f[0]; cents = [round(1200 * np.log2(nz.cols(s, (0, float(s.width(v.mark[4])), v.mark[4]), 4410)[1][400 + int(.02 * SR):].max())) for _ in (0,)]
html = open(f'{HERE}/copy_page.html').read().replace('/*DATA*/', json.dumps(dict(audio=A, strengths=T))); out = os.path.join(HERE, '..', 'listen', 'Kick copy test 2.html'); open(out, 'w').write(html); print(os.path.getsize(out) / 1e6, 'MB; bend at the hardest strength after 20 ms, cents:', cents, 'peak gains', {k: round(max(q['same']), 2) for k, q in A.items()})
