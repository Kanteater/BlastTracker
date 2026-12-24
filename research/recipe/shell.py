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
def card(i): return f'<div class="card" id="{i}"></div>'
def save(title, body, loops):
    """writes ../listen/<title>.html"""
    ms = max(v[0] for v in K.values()); mn = max(v[1] for v in K.values()); D = dict(audio=A, gain={k: [round(v[0] / ms, 5), round(v[1] / mn, 5)] for k, v in K.items()}, rows=ROWS, loops=loops)
    kit = open(H + '/../drumlab/kit_page.html').read(); css = kit[kit.index('<style>'):kit.index('</style>') + 8]; vp = open(H + '/../drumlab/velocity_page.py').read(); live = vp[vp.index('let hear=0'):vp.index("'''\nhtml = head")]
    html = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><meta name="viewport" content="width=device-width,initial-scale=1">{css}<style>h3{{font-size:16px;margin:22px 0 0}}summary{{cursor:pointer;margin:6px 0;color:var(--u)}}</style></head><body><main>
{body}</main><script>
const D={json.dumps(D)};const $=s=>document.querySelector(s);let ac,buf={{}},live=[],timers=[],mg;const out=()=>{{if(!mg){{mg=ac.createGain();mg.gain.value=.7;mg.connect(ac.destination)}}return mg}};
const raw=w=>{{const s=atob(w),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return ac.decodeAudioData(u.buffer)}};
async function get(k){{ac??=new AudioContext();if(ac.state!='running')await ac.resume();return buf[k]??=await raw(D.audio[k])}}
function stop(){{live.forEach(n=>{{try{{n.stop()}}catch(e){{}}}});live=[];timers.forEach(clearTimeout);timers=[];document.querySelectorAll('button.on').forEach(b=>b.classList.remove('on'))}}
async function play(btn,keys,gap){{const q=await Promise.all(keys.map(get)),m=+$('input[name=g]:checked').value;stop();btn.classList.add('on');const t0=ac.currentTime+.06;q.forEach((b,j)=>{{const s=ac.createBufferSource(),g=ac.createGain();s.buffer=b;g.gain.value=D.gain[keys[j]][m];s.connect(g).connect(out());s.start(t0+j*gap);live.push(s)}});timers.push(setTimeout(()=>btn.classList.remove('on'),((q.length-1)*gap+q[q.length-1].duration+.1)*1000))}}
for(const id in D.rows)for(const[t,bs]of D.rows[id]){{const r=document.createElement('div');r.className='row';r.innerHTML='<b></b>';r.firstChild.textContent=t;for(const[l,k,gap]of bs){{const b=document.createElement('button');b.textContent=l;b.setAttribute('aria-label',t+': '+l);b.onclick=()=>play(b,k,gap);r.append(b)}}document.getElementById(id).append(r)}}
{live}</script></body></html>'''
    f = H + '/../listen/' + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB,', len(A), 'clips')
