"""Listening page for a one-hit copy under different behaviour settings.   python one_page.py <name> <original wav> <title for the page>   needs any_<name>_one_open.pkl and any_<name>_one_muffled.pkl"""
import os, io, re, sys, json, base64, numpy as np, soundfile as sf, core, noise as nz, anykick as ak
from scipy.signal import resample_poly
from slap import kweight
HERE = os.path.dirname(os.path.abspath(__file__)); L = HERE + '/../listen/'; SR = nz.SR; N = int(.6 * SR); name, wav, title = sys.argv[1:4]; SET = ('open', 'muffled'); P = {k: ak.load(f'{name}_one_{k}') for k in SET}; G = [-19, -14, -9, -4, 0]
x, sr = sf.read(wav); g = np.gcd(sr, SR); x = resample_poly(np.r_[x, np.zeros(sr)], SR // g, sr // g); work = nz.real((1,), name + '24')[0]['x']; a = int(np.argmax(np.correlate(x[:SR // 3], work[400:400 + 8000], 'valid'))); assert a < 1500; orig = np.r_[np.zeros(400), x][a:a + N]; orig *= np.abs(work).max() / np.abs(orig).max()          # lined up with the copies, the tiny tick before the strike kept
def fade(y): y = np.r_[y, np.zeros(N)][:N].copy(); y[-6000:] *= np.linspace(1, 0, 6000) ** 2; y[:60] *= np.linspace(0, 1, 60); return y
def copy(k, g, seed, vary=1., **o): s, v, _ = P[k]; r = np.random.default_rng(seed); return fade(ak.hit(s, v, -17. + g, r, vary, **o))
def b64(y): b = io.BytesIO(); sf.write(b, y, SR, 'PCM_16', format='WAV'); return base64.b64encode(b.getvalue()).decode()
def sprite(X, nat=None):
    """same = loudness matched; nat = as loud as played (or as loud as the clip given in nat)."""
    k = np.array([kweight(q) for q in X]); pk = np.array([np.abs(q).max() for q in X]); same = pk / k; same = same / same.max(); n = np.array([k[j] / k[i] if j is not None else 1. for i, j in enumerate(nat or [None] * len(X))]) * pk; return dict(wav=b64(np.concatenate([q / p * .95 for q, p in zip(X, pk)])), same=[round(float(v), 5) for v in same], nat=[round(float(v), 5) for v in n / n.max()], n=len(X))
loud = {g: kweight(copy('open', g, 5)) for g in range(-20, 2)}; down = lambda g: fade(orig) * np.interp(g, sorted(loud), [loud[q] for q in sorted(loud)]) / kweight(fade(orig))          # the sample turned down exactly as much as a real hit of that strength
A = dict(hard=sprite([fade(orig), copy('open', 0, 1, 0.), copy('muffled', 0, 1, 0.)]), ladder=sprite([down(g) for g in G] + [copy(k, g, 20 + i) for k in SET for i, g in enumerate(G)]))
A['row'] = sprite([down(-6)] * 8 + [copy(k, -6 + .8 * np.random.default_rng(60 + i).standard_normal(), 40 + i) for k in SET for i in range(8)]); A['bend'] = sprite([copy('muffled', g, 3, 0., bend=b) for g in (0, -9) for b in (0., 1., 2.)])
s, v, _ = P['muffled']; T = ak.hit(s, v, -17., np.random.default_rng(1), 0., split=True); A['parts'] = sprite([fade(q) for q in T] + [copy('muffled', 0, 1, 0.)])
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
body = f'''<h1>{title}</h1><p class="u">BlastTracker. One sample in, a playable drum out. Use headphones: laptop speakers can't play most of a kick.</p>
<p>The copy learned its sound from this one sample. How it changes when you hit softer comes from the setting: <b>open kick</b> (your first kick) or <b>muffled kick</b> (Big Rusty).</p>
<h2>1. Is it the same kick?</h2><p>The sample against the copy at full strength.</p><div class="card" id="hard"></div>
<h2>2. Switch while it plays</h2><p>Kick only, mixed strengths. "Sample" is the plain sample turned down for softer hits, the way a normal drum machine does it.</p>
<div class="card"><div class="row"><b>Pattern</b><button data-l="beat">Slow beat</button><button data-l="double">Fast double kick</button><button id="halt">Stop</button></div><div class="row" id="which" role="group" aria-label="Which kick you hear"><b>You hear</b><button data-w="0" aria-pressed="true" class="pick">Sample</button><button data-w="1" aria-pressed="false">Open kick</button><button data-w="2" aria-pressed="false">Muffled kick</button></div></div>
<h2>3. Soft to hard</h2><p><label><input type="radio" name="g" value="same" checked> Same loudness</label><label><input type="radio" name="g" value="nat"> Natural loudness</label></p><div class="card" id="ladder"></div>
<h2>4. Eight hits in a row</h2><p>Medium hard, all at about the same strength.</p><div class="card" id="row"></div>
<h2>5. The bend control</h2><p>This sample's pitch drops more than an octave. That drop is now a real bend, so you can turn it up or down.</p><div class="card" id="bend"></div>
<h2>6. What it's made of</h2><p>If something sounds wrong, see which part it's in.</p><div class="card" id="parts"></div>
'''
tail = '''const N=['Sample','Open kick','Muffled kick'];
row('hard','Full strength',[['Sample','hard',[0],.6,'same'],['Copy','hard',[1],.6,'same'],['Sample, copy, twice','hard',[0,1,0,1],.6,'same']]);
N.forEach((w,j)=>{row('ladder',j?w:'Sample, turned down',[['Soft to hard','ladder',R(5*j,5),.6,mode],...R(5*j,5).map((i,n)=>[n+1,'ladder',[i],.6,mode])]);row('row',j?w:'Sample, repeated',[['Play eight','row',R(8*j,8),.25,'nat']])});
['Full strength','Medium'].forEach((w,j)=>row('bend',w,[['None','bend',[3*j],.6,'same'],['As in the sample','bend',[3*j+1],.6,'same'],['Double','bend',[3*j+2],.6,'same']]));
row('parts','Full strength',[['Thump','parts',[0],.6,'nat'],['Ring','parts',[1],.6,'nat'],['Slap and hiss','parts',[2],.6,'nat'],['Together','parts',[3],.6,'nat']]);
let hear=0,loops=[],lb={};
async function dec(k){if(!lb[k])lb[k]=await Promise.all(D.loops[k].map(w=>{const s=atob(w),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return ac.decodeAudioData(u.buffer)}));return lb[k]}
const stop0=stop;stop=function(){stop0();loops=[]};
document.querySelectorAll('[data-l]').forEach(b=>b.onclick=async()=>{ac??=new AudioContext();if(ac.state!='running')await ac.resume();const q=await dec(b.dataset.l);stop();b.classList.add('on');const t=ac.currentTime+.08;loops=q.map((z,i)=>{const s=ac.createBufferSource(),g=ac.createGain();s.buffer=z;s.loop=true;g.gain.value=i==hear?1:0;s.connect(g).connect(out());s.start(t);live.push(s);return g})});
$('#halt').onclick=()=>stop();
document.querySelectorAll('[data-w]').forEach(b=>b.onclick=()=>{hear=+b.dataset.w;document.querySelectorAll('[data-w]').forEach(z=>{const o=z==b;z.classList.toggle('pick',o);z.setAttribute('aria-pressed',o)});loops.forEach((g,i)=>g.gain.setTargetAtTime(i==hear?1:0,ac.currentTime,.006))});
'''
html = head + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A, loops=B)) + js + tail + '</script></body></html>'; f = L + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB | sample lined up at', a, '| loudness of soft to hard, dB', [round(float(core.db(kweight(copy('open', g, 5)) ** 2)), 1) for g in G], [round(float(core.db(kweight(copy('muffled', g, 5)) ** 2)), 1) for g in G], 'sample', round(float(core.db(kweight(fade(orig)) ** 2)), 1))
