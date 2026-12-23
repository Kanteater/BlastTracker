"""Labelled side-by-side page: the same twelve pairs as a blind-test page, soft to hard, nothing hidden.
python side_page.py "Kick copy test 5 (muffled).html" "Kick side by side (muffled).html" 1,3,...   (last: copies the user took for the real drum, as index in the blind clips; optional)"""
import os, io, re, sys, json, base64, numpy as np, soundfile as sf, core
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 44100; L = HERE + '/../listen/'; src = open(L + sys.argv[1]).read(); D = json.loads(re.search(r'const D=(\{.*?\});const \$', src, re.S).group(1)); B = D['audio']['blind']; w = sf.read(io.BytesIO(base64.b64decode(B['wav'])))[0].reshape(B['n'], -1); fooled = [int(q) for q in sys.argv[3].split(',')] if len(sys.argv) > 3 else []
def sprite(X):                                                                            # already loudness matched clips -> one file
    X = [x / max(np.abs(y).max() for y in X) * .9 for x in X]; pk = [np.abs(x).max() for x in X]; b = io.BytesIO(); sf.write(b, np.concatenate([x / p * .95 for x, p in zip(X, pk)]), SR, 'PCM_16', format='WAV'); return dict(wav=base64.b64encode(b.getvalue()).decode(), same=[round(float(p / .95), 5) for p in pk], n=len(X))
def ring(x, lo, hi):                                                                      # only the ring after the hit, in one range
    c = int(np.argmax(np.abs(x) > .05 * np.abs(x).max())); y = core.bp(x, SR, lo, hi, 3); y[:c + int(.03 * SR)] = 0; n = int(.02 * SR); y[c + int(.03 * SR):][:n] *= np.linspace(0, 1, n) ** 2; return y / np.sqrt((y ** 2).sum())
P = [dict(p=p, s=D['strengths'][p], kind=D['kind'][p], fooled=p in fooled) for p in sorted(range(len(D['strengths'])), key=lambda p: (D['kind'][p], D['strengths'][p]))]
x = [w[2 * q['p'] + j] * B['same'][2 * q['p'] + j] for q in P for j in (0, 1)]; k = [i for i, q in enumerate(P) if q['kind'] == 0 and q['s'] == 7][0]; o = [i for i, q in enumerate(P) if q['kind'] == 1 and q['s'] == 7][0]
A = dict(pairs=sprite(x), low=sprite([ring(x[i], 100, 250) for i in (2 * k, 2 * k + 1, 2 * o + 1)]), mid=sprite([ring(x[i], 250, 1500) for i in (2 * k, 2 * k + 1, 2 * o + 1)]))
head = src[:src.index('<main')]; main = re.search(r'<main[^>]*>', src).group(0); js = src[src.index(';const $=') + 1:src.index('let flip,picks;')]
body = '''<h1>Side by side: real drum and copies</h1><p class="u">Muffled kick, Big Rusty. The same twelve pairs as your last blind test, labelled, soft to hard, at matched loudness. Headphones.</p>
<h2>1. Full copy against the real drum</h2><p>Measured from all of this drum's strengths.</p><div class="card" id="full"></div>
<h2>2. One-hit copy against the real drum</h2><p>Knows a single hard hit. The rest is borrowed from the first kick.</p><div class="card" id="one"></div>
<h2>3. The flutter on its own</h2><p>Your pair 3 (strength 7), with the hit itself cut away and only the ring left, turned up. Is one of these the flutter you heard?</p><div class="card" id="flutter"></div>
'''
tail = '''D.pairs.forEach((q,i)=>{const r=[2*i],c=[2*i+1],w=row(q.kind?'one':'full',`Strength ${q.s} of ${D.top}`,[['Real','pairs',r,.6,'same'],['Copy','pairs',c,.6,'same'],['Real, copy, real, copy','pairs',[...r,...c,...r,...c],.7,'same']]);if(q.fooled){const e=document.createElement('small');e.className='u';e.textContent='In the test you took the copy for the real one';w.append(e)}});
[['Low ring (100 to 250 Hz)','low'],['Mid ring (250 to 1500 Hz)','mid']].forEach(([t,k])=>row('flutter',t,[['Real',k,[0],.6,'same'],['Full copy',k,[1],.6,'same'],['One-hit copy',k,[2],.6,'same']]));
'''
html = re.sub(r'<title>.*?</title>', '<title>Kick side by side, muffled kick</title>', head) + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A, pairs=P, top=D['top'])) + ';' + js + tail + '</script></body></html>'; open(L + sys.argv[2], 'w').write(html); print(round(len(html) / 1e6, 1), 'MB', [(q['s'], q['kind'], q['fooled']) for q in P], 'loudest', {k: max(a['same']) for k, a in A.items()})
