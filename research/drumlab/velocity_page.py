"""Listening page: one sample placed somewhere in the velocity range, against an earlier copy that took it for the hardest hit. Everything goes by velocity.
python velocity_page.py <name> <original wav> <title for the page>          needs any_<name>_crush_at80 (now), any_<name>_one_at80 (now, without clipping and decimator) and any_<name>_crush_muffled (earlier)
Other copies: three more arguments: "<copy>=<label>;<copy>=<label>;<copy>=<label>" (the second one is the reference), "<intro in HTML>", and "<copy>=<label>" for one more single hit in part 1 (or ""). Then a new hit also cuts the last one off in the loops, as on one tracker channel."""
import os, io, re, sys, json, base64, numpy as np, soundfile as sf, core, noise as nz, anykick as ak
from scipy.signal import resample_poly
from slap import kweight
HERE = os.path.dirname(os.path.abspath(__file__)); L = HERE + '/../listen/'; SR = nz.SR; N = int(.6 * SR); name, wav, title = sys.argv[1:4]; SET = ('old', 'now', 'dry'); OWN = len(sys.argv) > 4; PAIR = [q.split('=') for q in (sys.argv[4] if OWN else 'crush_muffled=Earlier;crush_at80=Now;one_at80=Now, no clip or decimator').split(';')]; LAB = [q[1] for q in PAIR]; MORE = sys.argv[6].split('=') if OWN and sys.argv[6] else None; P = {k: ak.load(f'{name}_{f[0]}') for k, f in zip(SET, PAIR)}; PC = [100, 90, 80, 70, 60, 45, 30]; G = [-.21 * (100 - p) for p in PC]; HERE80 = -P['now'][0].up; NAME = [f'{p}%' for p in PC]
x, sr = sf.read(wav); g = np.gcd(sr, SR); x = resample_poly(np.r_[x, np.zeros(sr)], SR // g, sr // g); work = nz.real((1,), name + '24')[0]['x']; a = int(np.argmax(np.correlate(x[:SR // 3], work[400:400 + 8000], 'valid'))); assert a < 1500; orig = np.r_[np.zeros(400), x][a:a + N]; orig *= np.abs(work).max() / np.abs(orig).max()          # lined up with the copies, the tiny tick before the strike kept
def fade(y): y = np.r_[y, np.zeros(N)][:N].copy(); y[-6000:] *= np.linspace(1, 0, 6000) ** 2; y[:60] *= np.linspace(0, 1, 60); return y
def copy(k, g, seed, vary=1.): s, v, _ = P[k]; return fade(ak.hit(s, v, -17. + g, np.random.default_rng(seed), vary))
if MORE: P['more'] = ak.load(f'{name}_{MORE[0]}')
def b64(y): b = io.BytesIO(); sf.write(b, y, SR, 'PCM_16', format='WAV'); return base64.b64encode(b.getvalue()).decode()
def sprite(X, nat=None):
    """same = loudness matched; nat = as loud as played (or as loud as the clip given in nat)."""
    k = np.array([kweight(q) for q in X]); pk = np.array([np.abs(q).max() for q in X]); same = pk / k; same = same / same.max(); n = np.array([k[j] / k[i] if j is not None else 1. for i, j in enumerate(nat or [None] * len(X))]) * pk; return dict(wav=b64(np.concatenate([q / p * .95 for q, p in zip(X, pk)])), same=[round(float(v), 5) for v in same], nat=[round(float(v), 5) for v in n / n.max()], n=len(X))
loud = {g: kweight(copy('now', g, 5)) for g in range(-20, 2)}; down = lambda g: fade(orig) * np.interp(g, sorted(loud), [loud[q] for q in sorted(loud)]) / kweight(fade(orig))          # the sample turned down exactly as much as a real hit of that strength
A = dict(spot=sprite([fade(orig), copy('now', HERE80, 1, 0.), copy('now', 0, 1, 0.)] + ([copy('more', HERE80, 1, 0.)] if MORE else [])), by=sprite([copy(k, g, 40 + 2 * j + i) for k in SET for j, g in enumerate(G) for i in (0, 1)]))
def loop(step, hits, n):
    """The same hits three ways, as loops of equal length whose tails run round to the start."""
    o = []
    for k in ('sample',) + SET:
        y = np.zeros(int(n * step * SR) + 2 * N)
        for i, (p, g) in enumerate(hits):
            c = down(g) if k == 'sample' else copy(k, g, 300 + i); j = int(p * step * SR)
            if OWN: q = min(132, j); y[j - q:j] *= np.linspace(1, 0, q); y[j:] = 0
            y[j:j + N] += c
        m = int(n * step * SR); y[:2 * N] += y[m:m + 2 * N] if m >= 2 * N else 0; o.append(y[:m])
    top = max(np.abs(q).max() for q in o); return [b64(q / top * .9) for q in o]
r = np.random.default_rng(9); B = dict(beat=loop(60 / 104 / 4, [(0, -1), (6, -10), (8, -3), (10, -8), (15, -13), (16, -1), (19, -9), (22, -6), (24, -2), (27, -12), (30, -7), (31, -4)], 32), double=loop(60 / 180 / 4, [(i, (-1 if i % 8 == 0 else -4 if i % 2 == 0 else -7) + 1.1 * r.standard_normal()) for i in range(32)], 32))
page = open(HERE + '/kit_page.html').read(); head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page[:page.index('<main')]); main = re.search(r'<main[^>]*>', page).group(0); js = page[page.index('/*DATA*/') + len('/*DATA*/'):page.index('let flip,picks;')]
body = f'''<h1>{title}</h1><p class="u">BlastTracker. Use headphones.</p>
{sys.argv[5] if OWN else '<p><b>Now:</b> muffled kick, sample placed at 80%, half the change of tone. <b>Earlier:</b> sample taken for the hardest hit, full change of tone. Both end in clipping and the decimator.</p>'}
<h2>1. Above the sample</h2><div class="card" id="spot"></div>
<h2>2. Velocity by velocity</h2><p>Two hits per button. <label><input type="radio" name="g" value="same" checked> Same loudness</label><label><input type="radio" name="g" value="nat"> Natural loudness</label></p><div class="card" id="by"></div>
<h2>3. Soft to hard</h2><p>All seven velocities in a row.</p><div class="card" id="run"></div>
<h2>4. Switch while it plays</h2><p>Kick only, mixed velocities. "Sample" is the plain sample turned down for softer hits.</p>
<div class="card"><div class="row"><b>Pattern</b><button data-l="beat">Slow beat</button><button data-l="double">Fast double kick</button><button id="halt">Stop</button></div><div class="row" id="which" role="group" aria-label="Which kick you hear"><b>You hear</b><button data-w="0" aria-pressed="true" class="pick">Sample</button>{"".join(f'<button data-w="{i + 1}" aria-pressed="false">{q}</button>' for i, q in enumerate(LAB))}</div></div>
'''
tail = '''const S='''+json.dumps(NAME)+',K=S.length,C='+json.dumps(LAB)+',MORE='+json.dumps(MORE and MORE[1])+''';
row('spot','One hit',[['Sample','spot',[0],.6,'same'],['Copy at 80%','spot',[1],.6,'same'],['Copy at 100%','spot',[2],.6,'same'],['All three, twice','spot',[0,1,2,0,1,2],.6,'same'],...(MORE?[[MORE,'spot',[3],.6,'same']]:[])]);
S.forEach((w,j)=>row('by',w,C.map((c,i)=>[c,'by',[2*(i*K+j),2*(i*K+j)+1],.6,mode])));
C.forEach((c,i)=>row('run',c,[['Soft to hard','by',[...S.keys()].reverse().map(j=>2*(i*K+j)),.45,mode]]));
let hear=0,loops=[],lb={};
async function dec(k){if(!lb[k])lb[k]=await Promise.all(D.loops[k].map(w=>{const s=atob(w),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return ac.decodeAudioData(u.buffer)}));return lb[k]}
const stop0=stop;stop=function(){stop0();loops=[]};
document.querySelectorAll('[data-l]').forEach(b=>b.onclick=async()=>{ac??=new AudioContext();if(ac.state!='running')await ac.resume();const q=await dec(b.dataset.l);stop();b.classList.add('on');const t=ac.currentTime+.08;loops=q.map((z,i)=>{const s=ac.createBufferSource(),g=ac.createGain();s.buffer=z;s.loop=true;g.gain.value=i==hear?1:0;s.connect(g).connect(out());s.start(t);live.push(s);return g})});
$('#halt').onclick=()=>stop();
document.querySelectorAll('[data-w]').forEach(b=>b.onclick=()=>{hear=+b.dataset.w;document.querySelectorAll('[data-w]').forEach(z=>{const o=z==b;z.classList.toggle('pick',o);z.setAttribute('aria-pressed',o)});loops.forEach((g,i)=>g.gain.setTargetAtTime(i==hear?1:0,ac.currentTime,.006))});
'''
html = head + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A, loops=B)) + js + tail + '</script></body></html>'; f = L + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB')
