"""Builds ../listen/Kick copy test 5 (muffled).html: a real kick, its full copy and its one-hit copy.  python kit_page.py rusty   (after anykick.sh)
The before/after rows need the first versions (any_<name>_v1_*.pkl) and page 4, which holds the clips the user heard."""
import os, io, sys, json, base64, numpy as np, soundfile as sf, noise as nz, render as rd, anykick as ak
from slap import kweight
HERE = os.path.dirname(os.path.abspath(__file__)); SR = nz.SR; N = int(.6 * SR); rng = np.random.default_rng(31); name = sys.argv[1]
def sprite(X):
    X = [x[:N].copy() for x in X]
    for x in X: x[-6000:] *= np.linspace(1, 0, 6000) ** 2; x[:60] *= np.linspace(0, 1, 60)
    k = np.array([kweight(x) for x in X]); pk = np.array([np.abs(x).max() for x in X]); g = 1 / k; g *= .85 / (g * pk).max(); nat = np.full(len(X), .85 / pk.max()); b = io.BytesIO(); sf.write(b, np.concatenate([x / p * .95 for x, p in zip(X, pk)]), SR, 'PCM_16', format='WAV')
    return dict(wav=base64.b64encode(b.getvalue()).decode(), same=[round(float(v), 5) for v in g * pk / .95], nat=[round(float(v), 5) for v in nat * pk / .95], n=len(X))
F, O = ak.load(f'{name}_full'), ak.load(f'{name}_one_borrowed'); R = {}; mark = F[1].mark; src = F[2]['name']
for h in nz.real(range(1, len(mark) + 1), src): R.setdefault(h['layer'], []).append(h['x'])
def copy(P, l, vary=1., **k): s, v, _ = P; return ak.hit(s, v, mark[l - 1] + vary * F[1].jitter(mark[l - 1]) * rng.standard_normal(), rng, vary, **k) + rd.hiss(s, N, rng)          # both copies are asked for the same force
STEP = [2, 5, 8, 11, 14]; T = [5, 7, 9, 11, 12, 13]; A = {}; A['blind'] = sprite([x for k, P in enumerate((F, O)) for l in T for x in (R[l][2 - 2 * k], copy(P, l))])          # other repeats than page 4 used
A['ladder'] = sprite([R[l][1] for l in STEP] + [copy(F, l) for l in STEP] + [copy(O, l) for l in STEP]); A['four'] = sprite(R[11] + [copy(F, 11) for _ in range(4)] + [copy(O, 11) for _ in range(4)] + [copy(F, 11, 0.)])
u = {}
def nxt(l): u[l] = u.get(l, -1) + 1; return R[l][u[l] % 4]
pat = [14, 5, 8, 5, 11, 5, 8, 8, 14, 3, 8, 5, 11, 8, 11, 13]; run = [13, 10, 11, 10, 12, 10, 11, 10, 13, 10, 11, 10, 12, 11, 12, 13]
for k, p in (('pat', pat), ('run', run)): A[k] = sprite([nxt(l) for l in p] + [copy(F, l) for l in p] + [copy(O, l) for l in p])
import re
OLD = json.loads(re.search(r'const D=(\{.*?\});const \$', open(f'{HERE}/../listen/Kick copy test 4 (muffled).html').read(), re.S).group(1))['audio']['blind']; ow = sf.read(io.BytesIO(base64.b64decode(OLD['wav'])))[0].reshape(OLD['n'], -1); V1 = ak.load(f'{name}_v1_one_borrowed'); early = lambda k: np.r_[ow[k], np.zeros(N)][:N]
A['ping'] = sprite([x for p, l in ((4, 12), (5, 13), (1, 7)) for x in (early(2 * p), early(2 * p + 1), copy(F, l))])
A['swoop'] = sprite([x for p, l in ((9, 11), (7, 7), (8, 9), (11, 13)) for x in (early(2 * p), early(2 * p + 1), copy(V1, l, bend=0.), copy(O, l))])
s, v, _ = F; y, q, z = ak.hit(s, v, mark[12], np.random.default_rng(4), split=True); A['parts'] = sprite([y, q, z, y + q + z]); A['bend'] = sprite([ak.hit(s, v, mark[13], np.random.default_rng(5), bend=b) + rd.hiss(s, N, np.random.default_rng(6)) for b in (0, 1, 2, 4)])
html = open(f'{HERE}/kit_page.html').read().replace('/*DATA*/', json.dumps(dict(audio=A, strengths=T + T, kind=[0] * len(T) + [1] * len(T), top=len(mark)))); out = f'{HERE}/../listen/Kick copy test 5 (muffled).html'; open(out, 'w').write(html); print(round(os.path.getsize(out) / 1e6, 1), 'MB; peak gains', {k: round(max(q['same']), 2) for k, q in A.items()})
