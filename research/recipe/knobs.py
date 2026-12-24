"""Live wire knobs for dropped snares: level, decay, gate and its release.
python knobs.py render <name> ...                              (modifier-venv)  -> ../out/recipe/drop/<name>_knobs.npz: every hit in two layers (the wires, and all the rest), and what the decay knob does to the wires
python knobs.py page "<title>" <name>="<label>" ...  (bp-venv)   -> ../listen/<title>.html, which adds the layers up again as the engine does (knobs.js). Every snare keeps its own settings; labels with the same words before a comma are one sample at different notes and share them. <name>_real.json, {strength %: file}: real hits of the same drum to compare with"""
import sys, os, json, numpy as np
DRIVE = 1.5          # as in drop.py
LOOSE = (.2, .28, .4, .56, .75, 1., 1.25, 1.6)
def takes():
    from patterns import PAT
    return sorted({(p, 0) for p in (10, 25, 40, 60, 80, 100)} | {(p, i % 4) for q in ('ghost', 'blast') for i, (s, p) in enumerate(PAT[q][2])})
def grip(r, w, p, at, loud):
    """dB (one row for every LOOSE, at the knots) that the decay knob adds to the wires of a hit at p %"""
    from behave import top; import wires as W
    return np.array([W.grip(r, w, l, 10 ** (.0106 * loud * (top(p) - top(at)))) for l in LOOSE])
def render(names):
    from behave import hit, torch, knots; from drop import open_, OUT
    torch.set_num_threads(1)
    for n in names:
        r, at, kw = open_(n, polish=False); o = dict(kt=knots(r['n']), loose=LOOSE, at=at, on=kw['w']['on']); f = np.load(OUT + n + '_fin.npz'); o.update({k: f[k] for k in ('rate', 'bits', 'top') if k in f.files})
        for p, i in takes(): h = lambda v: hit(r, 'snare', .21 * (p - at), 100 * p + i, wires=v, **kw); y = h(0.); z = h(-120.); o[f'rest|{p}|{i}'] = np.float32(z); o[f'wire|{p}|{i}'] = np.float32(y - z); o[f'grip|{p}'] = np.float32(grip(r, kw['w'], p, at, kw['loud']))
        if 'top' in o:
            from engine import finish
            for p, i in takes(): o[f'full|{p}|{i}'] = np.float32(finish({k: o[k] for k in ('rate', 'bits', 'top')}, 10 ** (DRIVE / 20) * (o[f'rest|{p}|{i}'].astype(float) + o[f'wire|{p}|{i}']), .21 * (p - at)))
        np.savez(OUT + n + '_knobs.npz', **o); print(n, len(takes()), 'hits; broken:', [k for k, v in o.items() if not np.isfinite(v).all()])
def mix(K, p, i, level=0., decay=1., gate=None, release=.1):
    """the same sum as on the page, in Python"""
    from wires import shut
    y = K[f'wire|{p}|{i}'].astype(float); t = (np.arange(len(y)) - 441) / 44100; g = np.array([np.interp(np.log(decay), np.log(K['loose']), c) for c in K[f'grip|{p}'].T]); return K[f'rest|{p}|{i}'] + y * 10 ** ((level + np.interp(t, K['kt'], g) + shut(t, gate, release)) / 20)
def page(title, names):
    from shell import OUT, SR, LEAD, loud, kweight, wav, save; from patterns import PAT; from drop import mine, ends, cut as whole
    H = os.path.dirname(os.path.abspath(__file__)); D = {}; cut = lambda y: np.asarray(y, float)[LEAD - 90:]; nat = lambda p: 10 ** (.21 * (p - 100) / 20); peak = 0.
    for n, label in names.items():
        K = np.load(OUT + f'drop/{n}_knobs.npz'); x = cut(np.load(OUT + f'drop/{n}.npy')); stop = int(5 * round(ends(n) * 200)); m_ = mine(n); x[-132:] *= np.linspace(1, 0, 132); q = dict(label=label, stop=stop, saved=[m_.get('wires', 0), 100 * m_.get('loose', 1), 5 * round(200 * m_['gate']) if 'gate' in m_ else 500, 1000 * m_.get('release', .1)] if m_ else None, at=float(K['at']), kt=np.round(K['kt'], 5).tolist(), loose=K['loose'].tolist(), fin={k: float(K[k]) for k in ('rate', 'bits', 'top') if k in K.files}, x=wav(x), xg=1 / loud(x), hits={}, grip={}); peak = max(peak, np.abs(x).max() / loud(x))
        for p, i in takes():
            r, w = cut(K[f'rest|{p}|{i}']), cut(K[f'wire|{p}|{i}']); m = max(np.abs(r).max(), np.abs(w).max()) * 1.02; y = r + w; f = cut(K[f'full|{p}|{i}']) if q['fin'] else y; q['hits'][f'{p}|{i}'] = dict(r=wav(r / m), w=wav(w / m), m=m, g=[nat(p) / loud(y), nat(p) / loud(f)]); q['grip'][p] = np.round(K[f'grip|{p}'], 2).tolist(); peak = max(peak, np.abs(y).max() * nat(p) / loud(y), np.abs(f).max() * nat(p) / loud(f))
        if os.path.exists(OUT + f'drop/{n}_real.json'):
            q['real'] = {}
            for p, f in json.load(open(OUT + f'drop/{n}_real.json')).items(): y = cut(whole(f)[0]); q['real'][p] = dict(x=wav(y), g=1 / loud(y)); peak = max(peak, np.abs(y).max() * nat(float(p)) / loud(y))
        D[n] = q
    k = np.load(OUT + 'sm.npy')[LEAD - 90:].astype(float); k = k / kweight(np.r_[k, np.zeros(9000)]); d = dict(names=D, norm=.6 / peak, drive=10 ** (DRIVE / 20), kick=wav(k / np.abs(k).max()), kg=float(np.abs(k).max()), pat={q: [PAT[q][0], PAT[q][1], [(s_, p, i % 4) for i, (s_, p) in enumerate(PAT[q][2])], PAT[q][3]] for q in ('ghost', 'blast')}); knob = lambda i, t, a, b, v, st, h: f'<div class="row knob"><b><label for="{i}">{t}</label></b><input type="range" id="{i}" min="{a}" max="{b}" step="{st}" value="{v}"><output id="{i}o" for="{i}"></output><span class="u">{h}</span></div>'
    save(title, f"""<h1>{title}</h1><p class="u">BlastTracker. Use headphones, and start quiet. Start a beat, then move the sliders.</p>
<style>main .card{{padding-top:8px;padding-bottom:8px}}main .row{{display:flex;flex-wrap:wrap;justify-content:flex-start;align-items:center;gap:6px;padding:7px 0}}main .row>b{{flex:0 0 76px;margin:0}}main .row button{{margin:0;padding:6px 11px}}.knob input{{flex:1 1 180px;min-width:150px;height:26px;margin:0;accent-color:#e8a33d}}.knob output{{flex:0 0 64px;font-weight:700;text-align:right}}.knob .u{{flex:1 0 100%;margin:0;font-size:14px}}h2{{margin:16px 0 6px}}</style>
<div class="card"><div class="row"><b>Snare</b>{''.join(f'<button data-n="{n}">{l}</button>' for n, l in names.items())}</div>
<div class="row"><b>You hear</b><button data-v="recipe">Recipe</button><button data-v="sample">Sample, volume only</button><button data-v="real">Real hits</button></div>
<div class="row"><b>Play</b><button data-p="ghost">Groove with ghost notes</button><button data-p="blast">Blast beat</button><button id="halt">Stop</button></div>
<div class="row"><b>Single hits</b><button data-p="one">One hit</button><button data-p="ab">Sample, then recipe, twice</button><button data-p="run">Hard to soft</button></div></div>
<h2>Snare wires</h2><div class="card">{knob('lv', 'Level', -30, 6, 0, .5, 'How loud the wires are. All the way left, they are nearly gone.')}{knob('de', 'Decay', 25, 150, 100, 1, 'How long they take to fade. 100% is what the fitter made.')}{knob('ga', 'Gate', 60, 500, 500, 5, 'They hold until this moment, then drop. All the way right, it is off.')}{knob('re', 'Release', 20, 800, 100, 10, 'How long the drop takes once the gate closes. Longer is softer.')}
<div class="row"><b>Start from</b><button data-s="saved">Start setting</button><button data-s="fit">As fitted</button><button data-s="stop">Stops where the sample does</button><button data-s="tight">Tighter</button></div></div>
<div class="card"><label class="sw"><input type="checkbox" id="fin" checked> Clipping and crunch</label></div>
<p>Your settings: <b id="say"></b></p><p class="u" id="all"></p>
<script>const W={json.dumps(d)};</script><script>{open(H + '/knobs.js').read()}</script>""", {})
if __name__ == '__main__':
    if sys.argv[1] == 'render': render(sys.argv[2:])
    else: page(sys.argv[2], dict(a.split('=', 1) for a in sys.argv[3:]))
