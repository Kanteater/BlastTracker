"""The listening page for the first recipes.   python page.py   (bp-venv, after render.py)   -> ../listen/First recipes.html"""
import os, io, sys, json, base64, numpy as np, soundfile as sf
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, H + '/../drumlab'); from bands import *; from sounds import *; from slap import kweight; OUT = H + '/../out/recipe/'
P = dict(np.load(OUT + 'page.npz')); RE = {n: np.load(OUT + n + '_all.npz') for n in SOUNDS}; GU = {n: np.load(OUT + f'guess_{n}.npz') for n in SOUNDS}; OLDK = {n: np.load(OUT + f'old_{n}.npz') for n in OLD}
NAME = dict(groove='Groove Bias kick', sm='SM Drums kick', kick='Rock kick', snare='Snare, 14-inch birch', explosion='Your explosion'); A = {}; K = {}
def loud(y): w = int(.4 * SR); return np.sqrt(np.mean([kweight(np.r_[y[i:i + w], np.zeros(max(0, w - len(y[i:]))), np.zeros(64)]) ** 2 for i in range(0, max(1, min(len(y), int(1.6 * SR)) - w + 1), w)]))
def clip(key, y, d=0.):
    """d = how loud it should be played at natural loudness, dB"""
    if key in A: return key
    y = np.asarray(y, float)[LEAD - 90:].copy(); y = y[:int(.7 * SR)] if len(y) < SR else y; m = min(len(y) // 5, 4000); y[-m:] *= np.linspace(1, 0, m) ** 2; y[:60] *= np.linspace(0, 1, 60); p = np.abs(y).max(); b = io.BytesIO(); sf.write(b, y / p * .97, SR, 'PCM_16', format='FLAC'); A[key] = base64.b64encode(b.getvalue()).decode(); l = loud(y); K[key] = [p / l, p / l * 10 ** (d / 20)]; return key
ROWS = {}; row = lambda sec, title, *b: ROWS.setdefault(sec, []).append([title, [q for q in b if q]]); B = lambda t, keys, gap=.6: [t, keys if isinstance(keys, list) else [keys], gap]
for n in ('groove', 'sm', 'kick', 'snare', 'explosion'):
    x = np.load(OUT + n + '.npy'); g = 0 if n != 'explosion' else 4.8; row('same', NAME[n], B('Recording', clip(n + ':x', x), g), B('Recipe', clip(n + ':own', P[n + ':own']), g), B('Recipe, only the tones', clip(n + ':tones', P[n + ':tones']), g), B('Recipe, only the noise', clip(n + ':noise', P[n + ':noise']), g))
PICK = dict(groove=['12', '11', '10', '9', '8', '7', '6'], sm=['31_2', '27_2', '23_2', '19_2', '15_2', '11_2'], snare=['9_2', '8_2', '7_2', '6_2', '4_2', '2_2', '1_2'], kick=['27', '19', '13', '9', '6', '3']); info = {}
for n, L in PICK.items():
    g = strengths(n, {k: level(RE[n][k]) for k in RE[n].files}); top = max(g.values()); own = SOUNDS[n][1]; V = [('Real', lambda k: RE[n][k]), ('Recipe', lambda k: GU[n][k][0])] + ([('Old kick engine', lambda k: OLDK[n][k][0])] if n in OLD else []) + [('Recording, only turned', lambda k: RE[n][own])]
    for lab, f in V:
        for k in L: clip(f'{n}:{lab}:{k}', f(k), g[k] - top)
    for lab, _ in V: row('run_' + n, lab, B('Soft to hard', [f'{n}:{lab}:{k}' for k in reversed(L)], .5))
    for k in L: row('by_' + n, f'{max(100 * (1 + (g[k] - top) / 21), 1):.0f}%' + (' (the hit it learned from)' if k == own else ''), *[B(lab, [f'{n}:{lab}:{k}'] * 2) for lab, _ in V])
for n in ('groove', 'sm', 'snare'): row('vary', NAME[n], B('One recording, 8 times', [n + ':x'] * 8, .3), B('Recipe, 8 hits', [clip(f'{n}:v{s}', P[f'{n}:v{s}']) for s in range(8)], .3))
row('vary', NAME['explosion'], B('Recipe, 3 hits', [clip(f'explosion:v{s}', P[f'explosion:v{s}']) for s in range(3)], 3.))
for p in (100, 80, 60, 40, 20): row('boom', f'{p}%' + (' (where the recording sits)' if p == 80 else ''), B('Recipe', clip(f'explosion:p{p}', P[f'explosion:p{p}'], .21 * (p - 100)), 4.8), B('Recording, only turned', clip(f'explosion:x{p}', np.load(OUT + 'explosion.npy'), .21 * (p - 100)), 4.8))
HN = [('long', 'Ring much longer'), ('short', 'Ring much shorter'), ('soft', 'Soft beater'), ('hard', 'Hard beater'), ('big', 'Much bigger'), ('small', 'Much smaller'), ('bend', 'Big pitch drop'), ('square', 'Square waves'), ('flam', 'Four quick strikes'), ('hiss', 'Noise way up'), ('dry', 'No noise at all')]
for k, t in HN: row('hand', t, *[B(dict(sm='Kick', snare='Snare', explosion='Explosion')[n], clip(f'{n}:{k}', P[f'{n}:{k}']), 5.) for n in ('sm', 'snare', 'explosion')])
row('hand', 'Untouched, to compare', *[B(dict(sm='Kick', snare='Snare', explosion='Explosion')[n], n + ':own', 5.) for n in ('sm', 'snare', 'explosion')])
for k in P:
    if k.startswith('mix:'): t = k[4:]; row('mix', t[0].upper() + t[1:], B('Play', clip(k, P[k]), 3.))
def beat(step, bars, hits):
    """hits: (step, drum, position 0-1 from the softest to the hardest hit shown). -> the same beat from real hits, from recipes, from one recording each"""
    o = []; N = int(bars * 16 * step * SR); ref = {}
    for v in range(3):
        y = np.zeros(N + 2 * SR)
        for i, (s, n, q) in enumerate(hits):
            L = PICK[n][::-1]; k = L[int(round(q * (len(L) - 1)))]; g = strengths(n, {j: level(RE[n][j]) for j in RE[n].files}); top = max(g.values()); x = (RE[n][k], GU[n][k][i % 6], RE[n][SOUNDS[n][1]])[v].astype(float); x = x[LEAD - 90:LEAD + int(.6 * SR)].copy(); x[-3000:] *= np.linspace(1, 0, 3000); x = x / kweight(np.r_[x, np.zeros(9000)]) * 10 ** ((g[k] - top) / 20) * (1.15 if n == 'snare' else 1); j = int(s * step * SR); y[j:j + len(x)] += x
        y[:2 * SR] += y[N:N + 2 * SR]; o.append(y[:N])
    m = max(np.abs(q).max() for q in o); w = []
    for q in o: b = io.BytesIO(); sf.write(b, q / m * .9, SR, 'PCM_16', format='FLAC'); w.append(base64.b64encode(b.getvalue()).decode())
    return w
rock = [(0, 'groove', 1), (4, 'snare', .85), (6, 'groove', .55), (7, 'snare', .1), (8, 'groove', .85), (10, 'groove', .6), (12, 'snare', 1), (15, 'snare', .2), (16, 'groove', 1), (19, 'groove', .45), (20, 'snare', .9), (23, 'snare', .1), (25, 'groove', .7), (26, 'groove', .85), (28, 'snare', 1), (29, 'snare', .3), (30, 'snare', .5), (31, 'snare', .7)]
r = np.random.default_rng(3); fast = [(i, 'sm', float(np.clip((.95 if i % 8 == 0 else .8 if i % 2 == 0 else .62) + .1 * r.standard_normal(), 0, 1))) for i in range(32)] + [(i, 'snare', float(np.clip(.88 + .1 * r.standard_normal(), 0, 1))) for i in (4, 12, 20, 28)]
roll = [(i, 'snare', float(np.clip(.1 + .85 * i / 31 + .06 * r.standard_normal(), 0, 1))) for i in range(32)]
LO = dict(rock=beat(60 / 100 / 4, 2, rock), fast=beat(60 / 170 / 4, 2, fast), roll=beat(60 / 150 / 4, 2, roll))
ms = max(v[0] for v in K.values()); mn = max(v[1] for v in K.values()); D = dict(audio=A, gain={k: [round(v[0] / ms, 5), round(v[1] / mn, 5)] for k, v in K.items()}, rows=ROWS, loops=LO)
kit = open(H + '/../drumlab/kit_page.html').read(); css = kit[kit.index('<style>'):kit.index('</style>') + 8]; vp = open(H + '/../drumlab/velocity_page.py').read(); live = vp[vp.index('let hear=0'):vp.index("'''\nhtml = head")]
sec = lambda i: f'<div class="card" id="{i}"></div>'; drum = lambda n, t: f'<h3>{NAME[n]}</h3><p class="u">{t}</p>' + sec('run_' + n) + f'<details><summary>One velocity at a time</summary>{sec("by_" + n)}</details>'
html = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>First recipes</title><meta name="viewport" content="width=device-width,initial-scale=1">{css}<style>h3{{font-size:16px;margin:22px 0 0}}summary{{cursor:pointer;margin:6px 0;color:var(--u)}}</style></head><body><main>
<h1>First recipes</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>Everything called Recipe is made from scratch: tones, noise and a strike. No recording plays in it. Each recipe was written by the same fitter from <b>one</b> recorded hit.</p>
<p><label><input type="radio" name="g" value="0" checked> Same loudness</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. Is it the same sound?</h2>{sec('same')}
<h2>2. From one hit, all the others</h2><p>The recipe only heard one hit. Its softer and harder hits are guesses. Real is the actual drum at those velocities.</p>
{drum('groove', 'Hits 6 to 12, without the odd lowest ones.')}{drum('sm', 'The kick that changes most with velocity.')}{drum('snare', 'A real snare hardly changes its tone, and neither does the recipe.')}{drum('kick', 'The one that barely changes with velocity.')}
<h2>3. Switch while it plays</h2>
<div class="card"><div class="row"><b>Pattern</b><button data-l="rock">Rock beat</button><button data-l="fast">Fast double kick</button><button data-l="roll">Snare, soft to loud</button><button id="halt">Stop</button></div><div class="row" id="which" role="group" aria-label="Which version you hear"><b>You hear</b><button data-w="0" aria-pressed="true" class="pick">Real hits</button><button data-w="1" aria-pressed="false">Recipes</button><button data-w="2" aria-pressed="false">One recording each</button></div></div>
<h2>4. Every hit is a new one</h2>{sec('vary')}
<h2>5. The explosion, soft to hard</h2><p>It behaves like a muffled kick, stretched to its own length. There is no right answer here.</p>{sec('boom')}
<h2>6. Handles pushed too far</h2><p>On purpose. The question is whether they fall apart in a good way or a bad way.</p>{sec('hand')}
<h2>7. Mixed recipes</h2><p>The tones and strike of one sound with the noise of another.</p>{sec('mix')}
</main><script>
const D={json.dumps(D)};const $=s=>document.querySelector(s);let ac,buf={{}},live=[],timers=[],mg;const out=()=>{{if(!mg){{mg=ac.createGain();mg.gain.value=.7;mg.connect(ac.destination)}}return mg}};
const raw=w=>{{const s=atob(w),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return ac.decodeAudioData(u.buffer)}};
async function get(k){{ac??=new AudioContext();if(ac.state!='running')await ac.resume();return buf[k]??=await raw(D.audio[k])}}
function stop(){{live.forEach(n=>{{try{{n.stop()}}catch(e){{}}}});live=[];timers.forEach(clearTimeout);timers=[];document.querySelectorAll('button.on').forEach(b=>b.classList.remove('on'))}}
async function play(btn,keys,gap){{const q=await Promise.all(keys.map(get)),m=+$('input[name=g]:checked').value;stop();btn.classList.add('on');const t0=ac.currentTime+.06;q.forEach((b,j)=>{{const s=ac.createBufferSource(),g=ac.createGain();s.buffer=b;g.gain.value=D.gain[keys[j]][m];s.connect(g).connect(out());s.start(t0+j*gap);live.push(s)}});timers.push(setTimeout(()=>btn.classList.remove('on'),((q.length-1)*gap+q[q.length-1].duration+.1)*1000))}}
for(const id in D.rows)for(const[t,bs]of D.rows[id]){{const r=document.createElement('div');r.className='row';r.innerHTML='<b></b>';r.firstChild.textContent=t;for(const[l,k,gap]of bs){{const b=document.createElement('button');b.textContent=l;b.setAttribute('aria-label',t+': '+l);b.onclick=()=>play(b,k,gap);r.append(b)}}document.getElementById(id).append(r)}}
{live}</script></body></html>'''
f = H + '/../listen/First recipes.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB,', len(A), 'clips; loudest needed gain', round(ms, 1), 'quietest', round(min(v[0] for v in K.values()), 1))
