"""Listening page for kit_check.py: every real hit of a kit next to the guess made from ONE of them.
python kit_guess_page.py <drum> <hit learned from> <copy name> <title> "<name of the kit>" ["<label>=<copy, e.g. hqrock+r24, or hqrock:sliced for another version, or groove@10 for the same drum learned from hit 10>,<variation 0-1>,<noise only above this Hz, 0 = all>[,only]" ...]          hits evenly spread up to 100%, or PCS="30,45,..." in front: percent of every hit, softest first; ONLY="6,7,...": only these hits on the page"""
import os, io, core, re, sys, json, base64, numpy as np, soundfile as sf, kicks, noise as nz, anykick as ak
from slap import kweight
from place_check import real, first
HERE = os.path.dirname(os.path.abspath(__file__)); L_ = HERE + '/../listen/'; SR = nz.SR; N = int(.6 * SR); drum, l0, out, title, kit = sys.argv[1], int(sys.argv[2]), *sys.argv[3:6]
L = sorted({p[1] for p in kicks.SETS[drum + '24']()}); PC = dict(zip(L, map(float, os.environ['PCS'].split(',')))) if 'PCS' in os.environ else {l: 100 * (k + 1) / len(L) for k, l in enumerate(L)}; L = [l for l in L if l in map(int, os.environ['ONLY'].split(','))] if 'ONLY' in os.environ else L; OTHER = any('@' in a for a in sys.argv[6:]); s, v, _ = ak.load(f'{drum}_L{l0}_one_{out}'); XT = []
for a in sys.argv[6:]:          # extra copies; 'only' = nothing but the noise BELOW that frequency, to hear it alone
    lab, w = a.split('='); w = w.split(','); XT.append((lab, *ak.load('{}_L{}_one_{}'.format(w[0].split(':')[0].split('@')[0], (w[0].split(':')[0] + '@' + str(l0)).split('@')[1], (w[0] + ':' + out).split(':')[1]))[:2], float(w[1]), float(w[2]), 'only' in w))
C = ['Real', f'Guess from hit {l0}' if OTHER else 'Guess', f'Hit {l0}, only turned up or down'] + [q[0] for q in XT]; LIVE = [k for k in range(len(C)) if k < 3 or not XT[k - 3][5]]
def extra(k, g, seed):
    _, s2, v2, vary, cut, only = XT[k - 3]; a, b, z = ak.hit(s2, v2, g, np.random.default_rng(seed), vary, .6, split=True)
    if only: return core.bp(z, SR, 20, cut, 4)
    return a + b + (core.bp(z, SR, cut, 20000, 4) if cut else z)
one = real(drum, l0)[-1][0]
def fade(y): y = np.r_[np.roll(y, int(nz.LEAD * SR) - first(y)), np.zeros(N)][:N].copy(); y[-6000:] *= np.linspace(1, 0, 6000) ** 2; y[:60] *= np.linspace(0, 1, 60); return y
def clip(k, l, seed): return fade(real(drum, l)[-1][0] if k == 0 else extra(k, -17. - .21 * (100 - PC[l]), seed) if k >= 3 else ak.hit(s, v, -17. - .21 * (100 - PC[l]), np.random.default_rng(seed), 1., .6) if k == 1 else one)
def b64(y): b = io.BytesIO(); sf.write(b, y, SR, 'PCM_16', format='WAV'); return base64.b64encode(b.getvalue()).decode()
R = {l: clip(0, l, 0) for l in L}; loud = {l: np.mean([kweight(clip(1, l, q)) for q in range(4)]) for l in L}          # one volume for all of them: as loud as the guess at that velocity
X = []; W = []
for k in range(len(C)):
    for l in reversed(L): X += [clip(k, l, 40 + l), clip(k, l, 80 + l)]; W += [l, l]
kw = np.array([kweight(x) for x in X]); pk = np.array([np.abs(x).max() for x in X]); same = pk / kw; nat = pk * np.array([loud[l] for l in W]) / kw; A = dict(all=dict(wav=b64(np.concatenate([x / p * .95 for x, p in zip(X, pk)])), same=[round(float(z), 5) for z in same / same.max()], nat=[round(float(z), 5) for z in nat / nat.max()], n=len(X)))
def loop(step, hits, n):
    o = []
    for k in LIVE:
        y = np.zeros(int(n * step * SR) + 2 * N)
        for i, (p, l) in enumerate(hits): x = clip(k, l, 300 + i); j = int(p * step * SR); y[j:j + N] += x / kweight(x) * loud[l]
        m = int(n * step * SR); y[:2 * N] += y[m:m + 2 * N]; o.append(y[:m])
    top = max(np.abs(q).max() for q in o); return [b64(q / top * .9) for q in o]
r = np.random.default_rng(9); at = lambda q: min(L, key=lambda l: abs(PC[l] - 100 * q))
B = dict(beat=loop(60 / 104 / 4, [(a, at(q)) for a, q in ((0, 1), (6, .5), (8, .88), (10, .62), (15, .38), (16, 1), (19, .5), (22, .75), (24, .88), (27, .38), (30, .62), (31, .75))], 32), double=loop(60 / 180 / 4, [(i, at((1. if i % 8 == 0 else .82 if i % 2 == 0 else .66) + .07 * r.standard_normal())) for i in range(32)], 32))
page = open(HERE + '/kit_page.html').read(); head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page[:page.index('<main')]); main = re.search(r'<main[^>]*>', page).group(0); js = page[page.index('/*DATA*/') + len('/*DATA*/'):page.index('let flip,picks;')]
body = f'''<h1>{title}</h1><p class="u">BlastTracker. Use headphones.</p>
<p><b>{kit}.</b> {f"Every guess heard ONE hit and nothing else, and was told its place in the velocity range." if OTHER else f'The system heard only hit {l0} and was told "muffled kick, {PC[l0]:.0f}%". Everything under Guess comes from that one hit.'}</p>
<h2>1. Soft to hard</h2><div class="card" id="run"></div>
<h2>2. Hit by hit</h2><p>Each button plays two hits. The real one is one recording played twice. <label><input type="radio" name="g" value="same" checked> Same loudness</label><label><input type="radio" name="g" value="nat"> Natural loudness</label></p><div class="card" id="by"></div>
<h2>3. Switch while it plays</h2><p>Kick only, mixed velocities, the same volume for all of them.</p>
<div class="card"><div class="row"><b>Pattern</b><button data-l="beat">Slow beat</button><button data-l="double">Fast double kick</button><button id="halt">Stop</button></div><div class="row" id="which" role="group" aria-label="Which kick you hear"><b>You hear</b>{"".join(f'<button data-w="{i}" aria-pressed="{str(i == 0).lower()}"{" class=pick" if i == 0 else ""}>{q}</button>' for i, q in enumerate(C[k] for k in LIVE))}</div></div>
'''
src = open(HERE + '/velocity_page.py').read(); live = src[src.index('let hear=0'):src.index("'''\nhtml = head")]
tail = 'const S=' + json.dumps([f'{PC[l]:.0f}%' + (f' (hit {l})' if OTHER else ' (the hit it heard)' if l == l0 else '') for l in reversed(L)]) + ',K=S.length,C=' + json.dumps(C) + ''';
C.forEach((c,i)=>row('run',c,[['Soft to hard','all',[...S.keys()].reverse().map(j=>2*(i*K+j)),.45,mode]]));
S.forEach((w,j)=>row('by',w,C.map((c,i)=>[c,'all',[2*(i*K+j),2*(i*K+j)+1],.6,mode])));
''' + live
html = head + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A, loops=B)) + js + tail + '</script></body></html>'; f = L_ + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB')
