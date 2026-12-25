"""Listening page: a finished copy with clipping and decimation as an effect at the end (crush_fit.py), against the sample and the same copy without it.   python crush_page.py <name> <original wav> <title for the page>
Needs any_<name>_crush_muffled and any_<name>_crush_open."""
import os, io, re, sys, json, base64, numpy as np, soundfile as sf, core, noise as nz, anykick as ak
from scipy.signal import resample_poly
from slap import kweight
HERE = os.path.dirname(os.path.abspath(__file__)); L = HERE + '/../listen/'; SR = nz.SR; N = int(.6 * SR); name, wav, title = sys.argv[1:4]; SET = ('old', 'muffled', 'open'); P = {k: ak.load(f'{name}_crush_{f}') for k, f in zip(SET, ('muffled', 'muffled', 'open'))}; G = [0, -3, -6, -9, -12, -15, -19]; NAME = ['Hardest'] + [f'{-g} dB softer' for g in G[1:]]
x, sr = sf.read(wav); g = np.gcd(sr, SR); x = resample_poly(np.r_[x, np.zeros(sr)], SR // g, sr // g); work = nz.real((1,), name + '24')[0]['x']; a = int(np.argmax(np.correlate(x[:SR // 3], work[400:400 + 8000], 'valid'))); assert a < 1500; orig = np.r_[np.zeros(400), x][a:a + N]; orig *= np.abs(work).max() / np.abs(orig).max()          # lined up with the copies, the tiny tick before the strike kept
def fade(y): y = np.r_[y, np.zeros(N)][:N].copy(); y[-6000:] *= np.linspace(1, 0, 6000) ** 2; y[:60] *= np.linspace(0, 1, 60); return y
TOP, RATE, BITS = P['muffled'][0].crush; ONE = P['muffled'][0].clip if getattr(P['muffled'][0], 'clip', 0) else TOP
def copy(k, g, seed, vary=1., fx='own'):
    """fx: 'own' = the effect as saved, None = without it, or (ceiling, rate, bits)."""
    s, v, _ = P[k]; keep = s.crush; s.crush = None if k == 'old' or fx is None else keep if fx == 'own' else fx; y = ak.hit(s, v, -17. + g, np.random.default_rng(seed), vary); s.crush = keep; return fade(y)
def b64(y): b = io.BytesIO(); sf.write(b, y, SR, 'PCM_16', format='WAV'); return base64.b64encode(b.getvalue()).decode()
def sprite(X, nat=None):
    """same = loudness matched; nat = as loud as played (or as loud as the clip given in nat)."""
    k = np.array([kweight(q) for q in X]); pk = np.array([np.abs(q).max() for q in X]); same = pk / k; same = same / same.max(); n = np.array([k[j] / k[i] if j is not None else 1. for i, j in enumerate(nat or [None] * len(X))]) * pk; return dict(wav=b64(np.concatenate([q / p * .95 for q, p in zip(X, pk)])), same=[round(float(v), 5) for v in same], nat=[round(float(v), 5) for v in n / n.max()], n=len(X))
loud = {g: kweight(copy('muffled', g, 5)) for g in range(-20, 2)}; down = lambda g: fade(orig) * np.interp(g, sorted(loud), [loud[q] for q in sorted(loud)]) / kweight(fade(orig))          # the sample turned down exactly as much as a real hit of that strength
mids = lambda y: core.bp(y, SR, 300, 3500, 3); PEAK = 1.02 * np.abs(copy('muffled', 0, 1, 0., None)).max(); five = [fade(orig)]          # no clipping = the ceiling sits at the hit's own peak
five += [copy('muffled', 0, 1, 0., f) for f in (None, (TOP, SR, 24), (PEAK, RATE, BITS), 'own')]
A = dict(hard=sprite(five), mids=sprite([mids(y) for y in five]), clip=sprite([copy('muffled', 0, 1, 0., (c, RATE, BITS)) for c in (PEAK, 1.05 * ONE, TOP, .6 * ONE)]), grit=sprite([copy('muffled', g, 1, 0., (TOP,) + c) for g in (0, -9) for c in ((SR, 24), (RATE, BITS), (9000., 6), (6000., 4))]), by=sprite([copy(k, g, 40 + 2 * j + i) for k in SET for j, g in enumerate(G) for i in (0, 1)]))
def loop(step, hits, n):
    """The same hits three ways, as loops of equal length whose tails run round to the start."""
    o = []
    for k in ('sample',) + SET:
        y = np.zeros(int(n * step * SR) + 2 * N)
        for i, (p, g) in enumerate(hits): c = down(g) if k == 'sample' else copy(k, g, 300 + i); j = int(p * step * SR); y[j:j + N] += c
        m = int(n * step * SR); y[:2 * N] += y[m:m + 2 * N] if m >= 2 * N else 0; o.append(y[:m])
    top = max(np.abs(q).max() for q in o); return [b64(q / top * .9) for q in o]
r = np.random.default_rng(9); B = dict(beat=loop(60 / 104 / 4, [(0, -1), (6, -10), (8, -3), (10, -8), (15, -13), (16, -1), (19, -9), (22, -6), (24, -2), (27, -12), (30, -7), (31, -4)], 32), double=loop(60 / 180 / 4, [(i, (-1 if i % 8 == 0 else -4 if i % 2 == 0 else -7) + 1.1 * r.standard_normal()) for i in range(32)], 32))
page = open(HERE + '/kit_page.html').read(); head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page[:page.index('<main')]); main = re.search(r'<main[^>]*>', page).group(0); js = page[page.index('/*DATA*/') + len('/*DATA*/'):page.index('let flip,picks;')]
body = f'''<h1>{title}</h1><p class="u">BlastTracker. Use headphones.</p>
<p>The old copy, untouched, with clipping and a decimator added at the very end. Nothing in the drum itself was changed or learned again.</p>
<h2>1. The hardest hit</h2><p>The second row leaves only the mids.</p><div class="card" id="hard"></div>
<h2>2. How much of each</h2><p>Two knobs, everything else the same.</p><div class="card" id="knobs"></div>
<h2>3. Strength by strength</h2><p>Two hits per button. Only the hardest ones reach the ceiling. <label><input type="radio" name="g" value="same" checked> Same loudness</label><label><input type="radio" name="g" value="nat"> Natural loudness</label></p><div class="card" id="by"></div>
<h2>4. Switch while it plays</h2><p>Kick only, mixed strengths. "Sample" is the plain sample turned down for softer hits.</p>
<div class="card"><div class="row"><b>Pattern</b><button data-l="beat">Slow beat</button><button data-l="double">Fast double kick</button><button id="halt">Stop</button></div><div class="row" id="which" role="group" aria-label="Which kick you hear"><b>You hear</b><button data-w="0" aria-pressed="true" class="pick">Sample</button><button data-w="1" aria-pressed="false">Old copy</button><button data-w="2" aria-pressed="false">With effect, muffled</button><button data-w="3" aria-pressed="false">With effect, open</button></div></div>
'''
tail = '''const S='''+json.dumps(NAME)+''',K=S.length;
[['Whole sound','hard'],['Mids only','mids']].forEach(([w,k])=>row('hard',w,[...['Sample','Old copy','+ clipping','+ decimator','+ both'].map((t,i)=>[t,k,[i],.6,'same']),['Sample, both, twice',k,[0,4,0,4],.6,'same']]));
row('knobs','Clipping',['Off','Light','Like the sample','Heavy'].map((t,i)=>[t,'clip',[i],.6,'same']));
['Decimator','Decimator, softer hit'].forEach((w,j)=>row('knobs',w,['Off','Like the sample','Rougher','Wrecked'].map((t,i)=>[t,'grit',[4*j+i],.6,'same'])));
S.forEach((w,j)=>row('by',w,['Old copy','With effect, muffled','With effect, open'].map((c,i)=>[c,'by',[2*(i*K+j),2*(i*K+j)+1],.6,mode])));
let hear=0,loops=[],lb={};
async function dec(k){if(!lb[k])lb[k]=await Promise.all(D.loops[k].map(w=>{const s=atob(w),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return ac.decodeAudioData(u.buffer)}));return lb[k]}
const stop0=stop;stop=function(){stop0();loops=[]};
document.querySelectorAll('[data-l]').forEach(b=>b.onclick=async()=>{ac??=new AudioContext();if(ac.state!='running')await ac.resume();const q=await dec(b.dataset.l);stop();b.classList.add('on');const t=ac.currentTime+.08;loops=q.map((z,i)=>{const s=ac.createBufferSource(),g=ac.createGain();s.buffer=z;s.loop=true;g.gain.value=i==hear?1:0;s.connect(g).connect(out());s.start(t);live.push(s);return g})});
$('#halt').onclick=()=>stop();
document.querySelectorAll('[data-w]').forEach(b=>b.onclick=()=>{hear=+b.dataset.w;document.querySelectorAll('[data-w]').forEach(z=>{const o=z==b;z.classList.toggle('pick',o);z.setAttribute('aria-pressed',o)});loops.forEach((g,i)=>g.gain.setTargetAtTime(i==hear?1:0,ac.currentTime,.006))});
'''
html = head + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A, loops=B)) + js + tail + '</script></body></html>'; f = L + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB')
