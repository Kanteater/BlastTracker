"""Page to choose test kicks from: FL Studio's kicks that come at several velocities (converted by flwav.py into ~/dev/FL Kicks).   python fl_page.py"""
import base64, glob, io, json, os, re, numpy as np, soundfile as sf
from slap import kweight
ROOT = os.path.expanduser('~/dev/FL Kicks/Drums/Kits/'); LEN = .7; SR = 44100; N = int(LEN * SR)
num = lambda f: [int(z) for z in re.findall(r'\d+', os.path.basename(f))]
KITS = [('Groove Bias', 'Groove Bias/kick 1 v*.wav', 1, 'very muffled: lows gone in 50 ms'), ('Rock', 'Rock/kick ??.wav', 0, 'muffled: 60 ms, close mic'), ('Jayce Lewis', 'Jayce Lewis/JL Kick Direct 1 *.wav', -1, 'muffled: 60 ms, close mic'),
        ('HQ Rock', 'HQ Rock Kit/Kick 1 HQ Rock *.wav', -1, 'muffled: 70 ms, room sound included'), ('HQ Metal', 'HQ Metal Kit/Kick 1 HQ Metal *.wav', -1, 'in between: 100 ms, much more click'), ('HQ Jazz', 'HQ Jazz Kit/Kick 1 HQ Jazz *.wav', -1, 'ringy: 130 ms'), ('HQ Funk', 'HQ Funk Kit/Kick 1 HQ Funk *.wav', -1, 'ringy: 240 ms')]
if __name__ == '__main__':
    D = []; H = ''
    for i, (name, pat, k, say) in enumerate(KITS):
        F = sorted(glob.glob(ROOT + pat), key=lambda f: num(f)[k]); X = []
        for f in F:
            x, sr = sf.read(f, always_2d=True); assert sr == SR; x = x.mean(1); a = max(int(np.nonzero(np.abs(x) > .05 * np.abs(x).max())[0][0]) - 200, 0); y = np.r_[x[a:a + N], np.zeros(N)][:N]; y[-4000:] *= np.linspace(1, 0, 4000) ** 2; X.append(y / kweight(y))
        X = np.array(X); b = io.BytesIO(); sf.write(b, (X / np.abs(X).max() * .9).ravel(), SR, 'PCM_16', format='WAV'); n = len(F); D.append(dict(w=base64.b64encode(b.getvalue()).decode(), n=n)); run = lambda q: json.dumps(q)
        H += f'<section class="card"><h2>{name}</h2><p>{n} velocities. {say[0].upper() + say[1:]}.</p><div class="row">' + ''.join(f'<button data-k="{i}" data-s="{run(q)}" aria-label="{name}, {t}">{t}</button>' for t, q in (('Softest', [0, 0]), ('Middle', [n // 2, n // 2]), ('Hardest', [n - 1, n - 1]), ('Soft to hard', list(range(n))))) + '</div></section>'
        print(f'{name}: {n} hits, {os.path.basename(F[0])} ... {os.path.basename(F[-1])}')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>FL Studio kicks with velocities</title>
<style>:root{color-scheme:dark}body{font:16px/1.45 system-ui;max-width:680px;margin:24px auto;padding:0 16px;background:#111;color:#dcdcdc}h1{font-size:26px}h2{font-size:18px;margin:0}.card{background:#1a1a1a;border-radius:10px;padding:12px 14px;margin:10px 0}.card p{margin:2px 0 8px;color:#9c9c9c}.row{display:flex;flex-wrap:wrap;gap:8px}button{font:inherit;padding:8px 14px;border:1px solid #3a3a3a;border-radius:8px;background:transparent;color:inherit;cursor:pointer}button.on{background:#2768b0;color:#fff}button:focus-visible{outline:2px solid #4a95e6}</style>
<h1>FL Studio kicks with velocities</h1><p>Real hits, all brought to the same loudness, so you hear the change of tone only. Use headphones.</p>''' + H + '''<script>
const D=''' + json.dumps(D) + ''',LEN=''' + str(LEN) + ''';let ac,mg,live=[],B={};
function out(){if(!mg){mg=ac.createGain();mg.gain.value=.7;mg.connect(ac.destination)}return mg}
async function get(k){if(!B[k]){const s=atob(D[k].w),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);B[k]=await ac.decodeAudioData(u.buffer)}return B[k]}
function stop(){live.forEach(s=>{try{s.stop()}catch(e){}});live=[];document.querySelectorAll('.on').forEach(b=>b.classList.remove('on'))}
document.querySelectorAll('button').forEach(b=>b.onclick=async()=>{ac??=new AudioContext();if(ac.state!='running')await ac.resume();const q=await get(b.dataset.k),S=JSON.parse(b.dataset.s);stop();b.classList.add('on');const t=ac.currentTime+.05,gap=.5;S.forEach((j,i)=>{const s=ac.createBufferSource(),g=ac.createGain();s.buffer=q;s.connect(g).connect(out());g.gain.setValueAtTime(1,t+i*gap);if(i<S.length-1)g.gain.setTargetAtTime(0,t+(i+1)*gap-.01,.004);s.start(t+i*gap,j*LEN,LEN);live.push(s);if(i==S.length-1)s.onended=()=>{if(live.includes(s)){live=[];b.classList.remove('on')}}})});
</script></html>'''
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'listen', 'FL Studio kicks with velocities.html'); open(f, 'w').write(page); print(round(len(page) / 1e6, 1), 'MB')
