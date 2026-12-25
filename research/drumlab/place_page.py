"""Listening page for place.sh: the hardest hit of a real drum, predicted from one softer hit.   python place_page.py <title> <drum>=<name on the page>=<strength:dB,...> [...]      first strength = the hardest"""
import sys, os
sys.argv, ARGS = sys.argv[:1] + ['x', 'x', sys.argv[1]], sys.argv[2:]
import io, re, json, base64, numpy as np, soundfile as sf, core, noise as nz, anykick as ak
from slap import kweight
from place_check import real, first
HERE = os.path.dirname(os.path.abspath(__file__)); L = HERE + '/../listen/'; SR = nz.SR; N = int(.6 * SR); title = sys.argv[3]
def fade(y): k = first(y); y = np.r_[np.roll(y, int(nz.LEAD * SR) - k), np.zeros(N)][:N].copy(); y[-6000:] *= np.linspace(1, 0, 6000) ** 2; y[:60] *= np.linspace(0, 1, 60); return y
def b64(y): b = io.BytesIO(); sf.write(b, y, SR, 'PCM_16', format='WAV'); return base64.b64encode(b.getvalue()).decode()
def sprite(X):
    k = np.array([kweight(q) for q in X]); pk = np.array([np.abs(q).max() for q in X]); same = pk / k; same = same / same.max(); return dict(wav=b64(np.concatenate([q / p * .95 for q, p in zip(X, pk)])), same=[round(float(v), 5) for v in same], nat=[round(float(v), 5) for v in pk / pk.max()], n=len(X))
A = {}; J = []
for a in ARGS:
    d, name, q = a.split('='); Q = [(int(x), float(y)) for x, y in (z.split(':') for z in q.split(','))]; pc = [round(20 * (1 - u / 21)) * 5 for _, u in Q]; P, F = [{l: ak.load(f'{d}_L{l}_one_{o}') for l, _ in Q} for o in ('placedhalf', 'placed')]; X = []
    for l, _ in Q: S = real(d, l); X += [fade(S[0][0]), fade(S[1][0])]                                        # the real hits, two takes per strength
    make = lambda l, u, j, P=P: fade(ak.hit(P[l][0], P[l][1], -17. - u, np.random.default_rng(70 + j), 1., .6))
    for l, _ in Q: X += [make(l, 0., 0), make(l, 0., 1)]                                                       # hardest hit, predicted from every place
    for l, _ in Q: X += [make(l, 0., 0, F), make(l, 0., 1, F)]                                                 # the same with the setting's full change of tone
    for m in (0, 2):
        for l, u in Q: X += [make(Q[m][0], u, 0), make(Q[m][0], u, 1)]                                         # all strengths, from the hardest and from about 80%
    A[d] = sprite(X); J.append([d, name, pc])
page = open(HERE + '/kit_page.html').read(); head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page[:page.index('<main')]); main = re.search(r'<main[^>]*>', page).group(0); js = page[page.index('/*DATA*/') + len('/*DATA*/'):page.index('let flip,picks;')]
body = f'''<h1>{title}</h1><p class="u">BlastTracker. Use headphones.</p>
<p>Two real, muffled kicks that the muffled kick setting has never met. Each copy learned from ONE real hit and was told where in the velocity range it sat. It never heard the harder hits. Every button plays two hits.</p>
<p>Half and full: how much of the setting's change of tone is used.</p>
<p><label><input type="radio" name="g" value="same" checked> Same loudness</label><label><input type="radio" name="g" value="nat"> Natural loudness</label></p>
''' + ''.join(f'<h2>{n}</h2><div class="card" id="{d}"></div>' for d, n, _ in J)
tail = f'const J={json.dumps(J)};' + '''
J.forEach(([d,n,pc])=>{const K=pc.length,two=i=>[2*i,2*i+1],w=(b,i)=>two(b*K+i),low=pc.map((p,i)=>[p,i]).slice(1),up=[...pc.keys()].reverse();
row(d,'The real hardest hit',[['Real',d,two(0),.6,mode]]);
row(d,'Guessed from a softer hit, half',low.map(([p,i])=>['From '+p+'%',d,w(1,i),.6,mode]));
row(d,'Guessed from a softer hit, full',low.map(([p,i])=>['From '+p+'%',d,w(2,i),.6,mode]));
row(d,'No guessing: the softer hit turned up',low.map(([p,i])=>['Real '+p+'%',d,two(i),.6,mode]));
low.forEach(([p,i])=>row(d,'From '+p+'%: learned from, guess, real',[['Play twice',d,[2*i,2*(K+i),0,2*i,2*(K+i),0],.6,mode]]));
row(d,'Soft to hard',[['Real',d,up.map(i=>2*i),.6,mode],['Copy from '+pc[2]+'%',d,up.map(i=>2*(4*K+i)),.6,mode],['Copy from '+pc[0]+'%',d,up.map(i=>2*(3*K+i)),.6,mode]])});
'''
html = head + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A)) + js + tail + '</script></body></html>'; f = L + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB', J)
