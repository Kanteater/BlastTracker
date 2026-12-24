"""What every listening page shares: clips, rows of buttons, the dark page around them (bp-venv)."""
import os, io, sys, json, base64, numpy as np, soundfile as sf
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, H + '/../drumlab'); from bands import *; from slap import kweight; OUT = H + '/../out/recipe/'; A = {}; K = {}
def loud(y): w = int(.4 * SR); return np.sqrt(np.mean([kweight(np.r_[y[i:i + w], np.zeros(max(0, w - len(y[i:]))), np.zeros(64)]) ** 2 for i in range(0, max(1, min(len(y), int(1.6 * SR)) - w + 1), w)]))
def clip(key, y, d=0.):
    """d = how loud it should be played at natural loudness, dB"""
    if key in A: return key
    y = np.asarray(y, float)[LEAD - 90:].copy(); y = y[:int(.7 * SR)] if len(y) < SR else y; m = min(len(y) // 5, 4000); y[-m:] *= np.linspace(1, 0, m) ** 2; y[:60] *= np.linspace(0, 1, 60); p = np.abs(y).max(); b = io.BytesIO(); sf.write(b, y / p * .97, SR, 'PCM_16', format='FLAC'); A[key] = base64.b64encode(b.getvalue()).decode(); l = loud(y); K[key] = [p / l, p / l * 10 ** (d / 20)]; return key
ROWS = {}; row = lambda sec, title, *b: ROWS.setdefault(sec, []).append([title, [q for q in b if q]]); B = lambda t, keys, gap=.6: [t, keys if isinstance(keys, list) else [keys], gap]
def wav(y): b = io.BytesIO(); sf.write(b, y, SR, 'PCM_16', format='FLAC'); return base64.b64encode(b.getvalue()).decode()
def beat(step, steps, hits, snare, voices, sn, dB=lambda p: .21 * (p - 100)):
    """the same pattern once per voice, as FLACs that loop. hits: (step, strength in %). voices: functions (number of the hit, strength) -> wave. A new kick cuts the last one off, as on a tracker channel; the snare sn is the same in all of them"""
    o = []; N = int(steps * step * SR); sn = sn[LEAD - 90:].astype(float); sn = sn / kweight(np.r_[sn, np.zeros(9000)])
    for f in voices:
        y = np.zeros(N + 2 * SR)
        for i, (s, p) in enumerate(hits): p = int(np.clip(5 * round(p / 5), 10, 100)); q = f(i, p)[LEAD - 90:].astype(float).copy(); q[-2000:] *= np.linspace(1, 0, 2000); q = q / kweight(np.r_[q, np.zeros(9000)]) * 10 ** (dB(p) / 20); j = int(s * step * SR); y[j:j + 132] *= np.linspace(1, 0, 132); y[j + 132:] = 0; y[j:j + len(q)] += q[:len(y) - j]
        y[:2 * SR] += y[N:N + 2 * SR]; y = y[:N]
        for s, g in snare: j = int(s * step * SR); y[np.arange(j, j + len(sn)) % N] += .8 * g * sn
        o.append(y)
    m = max(np.abs(q).max() for q in o); return [wav(q / m * .9) for q in o]
def card(i): return f'<div class="card" id="{i}"></div>'
def switch(text, on=True): return f'<label class="sw"><input type="checkbox" data-sw{" checked" if on else ""}> {text}</label>'
def save(title, body, loops):
    # testing a page: set window.MUTE = true right after loading it, before the first click, and reload it afterwards. Otherwise the test plays through the speakers
    """writes ../listen/<title>.html. Switches: a ~ in a clip's name becomes a 0 or 1 for every switch on the page; a loop then holds the recording first, and after it one voice for every combination (00, 01, 10, 11), then whatever data-w=2 and up should play"""
    ms = max((v[0] for v in K.values()), default=1); mn = max((v[1] for v in K.values()), default=1); D = dict(audio=A, gain={k: [round(v[0] / ms, 5), round(v[1] / mn, 5)] for k, v in K.items()}, rows=ROWS, loops=loops)
    kit = open(H + '/../drumlab/kit_page.html').read(); css = kit[kit.index('<style>'):kit.index('</style>') + 8]; vp = open(H + '/../drumlab/velocity_page.py').read(); live = vp[vp.index('let hear=0'):vp.index("'''\nhtml = head")]
    html = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><meta name="viewport" content="width=device-width,initial-scale=1">{css}<style>h3{{font-size:16px;margin:22px 0 0}}.sw{{display:inline-block;margin:4px 22px 4px 0;font-weight:600;cursor:pointer}}.sw input{{width:18px;height:18px;vertical-align:-3px;margin-right:6px}}summary{{cursor:pointer;margin:6px 0;color:var(--u)}}</style></head><body><main>
{body}</main><script>
const D={json.dumps(D)};const $=s=>document.querySelector(s);let ac,buf={{}},live=[],timers=[],mg;const out=()=>{{if(!mg){{mg=ac.createGain();mg.gain.value=window.MUTE?0:.7;mg.connect(ac.destination)}}return mg}};
const raw=w=>{{const s=atob(w),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return ac.decodeAudioData(u.buffer)}};
async function get(k){{ac??=new AudioContext();if(ac.state!='running')await ac.resume();return buf[k]??=await raw(D.audio[k])}}
function stop(){{live.forEach(n=>{{try{{n.stop()}}catch(e){{}}}});live=[];timers.forEach(clearTimeout);timers=[];document.querySelectorAll('button.on').forEach(b=>b.classList.remove('on'))}}
const sws=[...document.querySelectorAll('input[data-sw]')],sw=()=>sws.map(i=>+i.checked).join('');
async function play(btn,keys,gap){{keys=keys.map(k=>k.replace('~',sw()));const q=await Promise.all(keys.map(get)),m=+$('input[name=g]:checked').value;stop();btn.classList.add('on');const t0=ac.currentTime+.06;q.forEach((b,j)=>{{const s=ac.createBufferSource(),g=ac.createGain();s.buffer=b;g.gain.value=D.gain[keys[j]][m];s.connect(g).connect(out());s.start(t0+j*gap);live.push(s)}});timers.push(setTimeout(()=>btn.classList.remove('on'),((q.length-1)*gap+q[q.length-1].duration+.1)*1000))}}
for(const id in D.rows)for(const[t,bs]of D.rows[id]){{const r=document.createElement('div');r.className='row';r.innerHTML='<b></b>';r.firstChild.textContent=t;for(const[l,k,gap]of bs){{const b=document.createElement('button');b.textContent=l;b.setAttribute('aria-label',t+': '+l);b.onclick=()=>play(b,k,gap);r.append(b)}}document.getElementById(id).append(r)}}
{live}
if(sws.length){{const tune=()=>{{const w=+$('[data-w][aria-pressed=true]').dataset.w;hear=w==1?1+parseInt(sw(),2):w?2**sws.length+w-1:0;loops.forEach((g,i)=>g.gain.setTargetAtTime(i==hear?1:0,ac.currentTime,.006))}};sws.forEach(i=>i.addEventListener('change',tune));document.querySelectorAll('[data-w]').forEach(b=>b.addEventListener('click',tune));tune()}}</script></body></html>'''
    f = H + '/../listen/' + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB,', len(A), 'clips')
