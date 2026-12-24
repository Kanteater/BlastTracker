"""Listening page for overlay.py: a recording played like a drum.
python overlay_page.py <file.wav 44.1 kHz> <start of the strike in ms> "<title>" "<what it is, one sentence>" """
import os, io, re, sys, json, base64, numpy as np, soundfile as sf, overlay as ov
from slap import kweight
HERE = os.path.dirname(os.path.abspath(__file__)); SR = ov.SR; LEAD = ov.LEAD; wav, ms, title, what = sys.argv[1:5]; x = ov.read(wav, float(ms)); LEN = len(x) / SR; PC = (100, 80, 60, 40, 20); C = ['Recording, only turned up or down', 'Kick dynamics', 'Kick dynamics, double tone change']
full = [ov.Overlay(x), ov.Overlay(x, much=1.)]; xs = x[:LEAD + int(1.2 * SR)]; short = [ov.Overlay(xs), ov.Overlay(xs, much=1.)]; force = lambda p: -17. - .21 * (100 - p)
def loud(y): w = int(.4 * SR); return np.sqrt(np.mean([kweight(y[i:i + w]) ** 2 for i in range(0, min(len(y), int(1.6 * SR)) - w + 1, w)]))          # over the first 1.6 s
def b64(y): b = io.BytesIO(); sf.write(b, y, SR, 'PCM_16', format='WAV'); return base64.b64encode(b.getvalue()).decode()
A = {}; Y = {}; level = {}
for p in PC: Y[f'a{p}'] = full[0].hit(force(p), np.random.default_rng(p)); Y[f'b{p}'] = full[1].hit(force(p), np.random.default_rng(p)); level[p] = loud(Y[f'a{p}'])          # one volume per velocity for all versions: that of the standard one
Y['raw'] = x; K = {k: loud(y) for k, y in Y.items()}; pk = {k: np.abs(y).max() for k, y in Y.items()}
for k, y in Y.items(): A[k] = dict(wav=b64(y / pk[k] * .95), same=[pk[k] / K[k]], nat=[pk[k] * level.get(int(k[1:]) if k != 'raw' else 80, 1) / K[k]])
for p in PC: A[f'r{p}'] = dict(of='raw', same=[pk['raw'] / K['raw']], nat=[pk['raw'] * level[p] / K['raw']])
for m in ('same', 'nat'):
    top = max(a[m][0] for a in A.values())
    for a in A.values(): a[m] = [round(float(a[m][0] / top), 5)]
def loop(step, hits, n):
    """Every new hit cuts the last one off, as on one tracker channel."""
    o = [np.zeros(int(n * step * SR)) for _ in C]; N = len(o[0])
    for i, (a, p) in enumerate(hits):
        s = int(a * step * SR); e = int(hits[i + 1][0] * step * SR) if i + 1 < len(hits) else N; m = min(e - s, len(xs) - LEAD); h = short[0].hit(force(p), np.random.default_rng(700 + i)); l = kweight(h); w = np.ones(m); w[-130:] = np.linspace(1, 0, 130); w[:40] = np.linspace(0, 1, 40)
        for k, y in enumerate((xs, h, short[1].hit(force(p), np.random.default_rng(700 + i)))): o[k][s:s + m] += (y / kweight(y) * l)[LEAD - 40:LEAD - 40 + m] * w
    top = max(np.abs(q).max() for q in o); return [b64(q / top * .9) for q in o]
r = np.random.default_rng(9); S16 = 60 / 104 / 4
B = dict(same=loop(.5, [(i, 80) for i in range(8)], 8), beat=loop(S16, [(0, 100), (6, 50), (8, 88), (10, 62), (15, 38), (16, 100), (19, 50), (22, 75), (24, 88), (27, 38), (30, 62), (31, 75)], 32), blast=loop(60 / 190 / 4, [(i, float(np.clip((95 if i % 8 == 0 else 80 if i % 2 == 0 else 62) + 6 * r.standard_normal(), 20, 100))) for i in range(32)], 32))
page = open(HERE + '/kit_page.html').read(); head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page[:page.index('<main')]); main = re.search(r'<main[^>]*>', page).group(0); js = page[page.index('/*DATA*/') + len('/*DATA*/'):page.index('let flip,picks;')]; assert 'LEN=.6' in js; js = js.replace('LEN=.6', f'LEN={LEN:.3f}')
body = f'''<h1>{title}</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>{what} The recording itself is kept. Only the way a muffled kick changes from soft to hard, and from hit to hit, is laid over it.</p>
<h2>1. One at a time, full length</h2><p>A new click stops the last one. <label><input type="radio" name="g" value="same"> Same loudness</label><label><input type="radio" name="g" value="nat" checked> Natural loudness</label></p><div class="card" id="by"></div>
<h2>2. Switch while it plays</h2><p>Each new hit cuts off the last one.</p>
<div class="card"><div class="row"><b>Pattern</b><button data-l="same">Same velocity, 8 times</button><button data-l="beat">Slow beat</button><button data-l="blast">Fast double kick</button><button id="halt">Stop</button></div><div class="row" id="which" role="group" aria-label="Which version you hear"><b>You hear</b>{"".join(f'<button data-w="{i}" aria-pressed="{str(i == 0).lower()}"{" class=pick" if i == 0 else ""}>{q}</button>' for i, q in enumerate(C))}</div></div>
'''
src = open(HERE + '/velocity_page.py').read(); live = src[src.index('let hear=0'):src.index("'''\nhtml = head")]
tail = 'for(const k in D.audio)if(D.audio[k].of)D.audio[k].wav=D.audio[D.audio[k].of].wav;\nconst C=' + json.dumps(C) + ',S=' + json.dumps(list(PC)) + f''';
row('by','Your recording',[['Play','raw',[0],{LEN:.2f},mode]]);
S.forEach(p=>row('by',p+'%'+(p==80?' (where the recording sits)':''),C.map((c,i)=>[c,'rab'[i]+p,[0],{LEN:.2f},mode])));
''' + live
html = head + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A, loops=B)) + js + tail + '</script></body></html>'; f = HERE + '/../listen/' + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB')
print('natural loudness, dB: ' + ' '.join(f'{p}% {20 * np.log10(level[p] / level[100]):.1f}' for p in PC))
