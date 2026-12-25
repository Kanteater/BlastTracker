"""Labelled side-by-side page, soft to hard, nothing hidden: clean real takes against the full copy (now and before) and the one-hit copy.   python side_page.py rusty
Needs any_<name>_full, any_<name>_v2_full (the version before stray takes were left out) and any_<name>_one_borrowed, plus page 5 for the exact clips the user heard."""
import os, io, re, sys, json, base64, numpy as np, soundfile as sf, core, noise as nz, render as rd, anykick as ak, stray
from slap import kweight
HERE = os.path.dirname(os.path.abspath(__file__)); L = HERE + '/../listen/'; SR = nz.SR; N = int(.6 * SR); name = sys.argv[1]; F, V2, O = [ak.load(f'{name}_{q}') for q in ('full', 'v2_full', 'one_borrowed')]; mark = F[1].mark; src = F[2]['name']; bad = stray.known(src); T = [5, 7, 9, 11, 12, 13]; rng = np.random.default_rng(52); R = {}
for h in nz.real(T, src): R.setdefault(h['layer'], {})[h['rep']] = h['x']
clean = {l: [x for r, x in sorted(R[l].items()) if (l, r) not in bad] for l in T}; old = json.loads(re.search(r'const D=(\{.*?\});const \$', open(L + 'Kick copy test 5 (muffled).html').read(), re.S).group(1))['audio']['blind']; ow = sf.read(io.BytesIO(base64.b64decode(old['wav'])))[0].reshape(old['n'], -1)
def copy(P, l, g): return ak.hit(P[0], P[1], g, rng) + rd.hiss(P[0], N, rng)
def sprite(X):                                                                            # loudness matched, one file
    X = [np.r_[x, np.zeros(N)][:N].copy() for x in X]
    for x in X: x[-6000:] *= np.linspace(1, 0, 6000) ** 2; x[:60] *= np.linspace(0, 1, 60)
    X = [x / kweight(x) for x in X]; m = max(np.abs(x).max() for x in X); pk = [np.abs(x).max() / m * .85 for x in X]; b = io.BytesIO(); sf.write(b, np.concatenate([x / np.abs(x).max() * .95 for x in X]), SR, 'PCM_16', format='WAV'); return dict(wav=base64.b64encode(b.getvalue()).decode(), same=[round(float(p / .95), 5) for p in pk], n=len(X))
x = []
for i, l in enumerate(T): g = mark[l - 1] + F[1].jitter(mark[l - 1]) * rng.standard_normal(); x += [clean[l][0], copy(F, l, g), ow[2 * i + 1], clean[l][1], copy(O, l, g)]
st = [(5, 2, 'your pair 5'), (7, 2, 'your pair 3')]; assert all((l, r) in bad for l, r, _ in st); A = dict(pairs=sprite(x), stray=sprite([q for l, r, _ in st for q in (R[l][r], clean[l][0])]))
page = open(HERE + '/kit_page.html').read(); head = re.sub(r'<title>.*?</title>', '<title>Kick side by side, muffled kick</title>', page[:page.index('<main')]); main = re.search(r'<main[^>]*>', page).group(0); js = page[page.index('/*DATA*/') + len('/*DATA*/'):page.index('let flip,picks;')]
body = '''<h1>Side by side: real drum and copies</h1><p class="u">Muffled kick, Big Rusty. Six hits per copy, labelled, soft to hard, at matched loudness. Headphones.</p>
<h2>1. Full copy against the real drum</h2><p>"Copy" was relearned today without the noisy takes. "Earlier copy" is the exact clip from your last blind test.</p><div class="card" id="full"></div>
<h2>2. One-hit copy against the real drum</h2><p>Knows a single hard hit. The rest is borrowed from the first kick.</p><div class="card" id="one"></div>
<h2>3. The odd real hits</h2><p>These two takes have an extra knock or two while the ring fades. "Clean take" is the same drum at the same strength without it.</p><div class="card" id="stray"></div>
'''
tail = f'''{json.dumps(T)}.forEach((s,i)=>{{const a=5*i,t=`Strength ${{s}} of {len(mark)}`;row('full',t,[['Real','pairs',[a],.6,'same'],['Copy','pairs',[a+1],.6,'same'],['Earlier copy','pairs',[a+2],.6,'same'],['Real, copy, twice','pairs',[a,a+1,a,a+1],.7,'same']]);row('one',t,[['Real','pairs',[a+3],.6,'same'],['Copy','pairs',[a+4],.6,'same'],['Real, copy, twice','pairs',[a+3,a+4,a+3,a+4],.7,'same']])}});
{json.dumps([f'Strength {l}, {n}' for l, _, n in st])}.forEach((t,i)=>row('stray',t,[['Odd take','stray',[2*i],.6,'same'],['Clean take','stray',[2*i+1],.6,'same']]));
'''
html = head + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A)) + js + tail + '</script></body></html>'; open(L + 'Kick side by side 2 (muffled).html', 'w').write(html); print(round(len(html) / 1e6, 1), 'MB; real takes used', {l: [r + 1 for r in sorted(R[l]) if (l, r) not in bad][:2] for l in T})
