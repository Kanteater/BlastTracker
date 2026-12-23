"""Does the measuring tool get the right answers on drums we built ourselves?  python test_fake.py [case]"""
import sys, warnings, numpy as np; sys.path.insert(0, __file__.rsplit('/', 1)[0]); warnings.filterwarnings('ignore')
import core, fake
import subprocess
CASES = dict(
  plain=dict(), trap_short_pulse=dict(width=(14., 6.), direct=1.5), bend=dict(bend=(0, 250), tau=.06), small_bend=dict(bend=(0, 80), tau=.06),
  noisy=dict(floor=-52.), dead=dict(fade=(260, 330, 400), direct=1.5), close_tones=dict(f=(41, 74, 92), fade=(35, 90, 120)), wobble=dict(jitter=.04, bend=(0, 150)),
  no_click_change=dict(click=(-24., -24.)))
def run(name, kw):
    S = np.linspace(0, 1, 6); H = []
    for i, s in enumerate(S):
        for r in range(5):
            x, sr, tr = fake.hit(s, np.random.default_rng(1000 * i + r), **kw); b = core.basics(x=x, sr=sr); H.append((s, tr, b, core.features(b)))
    ref = fake.hit.__defaults__; F0 = kw.get('f', (48, 78, 126)); D0 = kw.get('fade', (45, 70, 110)); tau = kw.get('tau', .05)
    loud = [h[2]['slow'] for h in H if h[0] >= .3]; T = core.shared_tones(loud); O = [f'\n== {name}: true tones {F0} fades {D0}']
    for K in (3, 4, 5): O.append(f'   K={K}: ' + ' '.join(f'{f:.1f}Hz/{d:.0f}' for f, d in T[K]))
    f = np.array([q[0] for q in T[4]]); d = np.array([q[1] for q in T[4]])
    # exact-tone fit, to test the fitting separately from the tone finding
    for s in S:
        Q = [core.fit_hit(h[2]['slow'], F0, h[2]['noise_rms'], d0=np.array(D0, float)) for h in H if h[0] == s]; G = [q for q in Q if q]; tr = [h[1] for h in H if h[0] == s][0]; ft = [h[3] for h in H if h[0] == s]
        m = lambda k: np.nanmean([q[k] for q in ft]); tb = 1200 * np.log2(1 + (2 ** (tr['bend'] / 1200) - 1) * np.exp(-core.T0 / tau))
        if G:
            be = np.array([q['bend'] for q in G]); fa = np.nanmedian([q['fade'] for q in G], 0)
            O.append(f"   s={s:.1f} bend true {tb:4.0f} got {np.nanmedian(be) if np.isfinite(be).any() else np.nan:5.0f} ({np.isfinite(be).sum()}/5 sure) fades {np.round(fa)} err {np.median([q['err'] for q in G]):.3f}/{np.median([q['err0'] for q in G]):.3f} | thump {m('thump_ms'):.1f} (pulse {tr['width']:.1f}) rise {m('rise_ms'):.1f} click {m('click'):.1f} (true {tr['click']:.0f}) mid {m('mid_hit'):.1f} ring {m('ring'):.1f} bright {m('bright_hit'):.0f}/{m('bright_ring'):.0f}")
        else: O.append(f'   s={s:.1f} tones: can\'t tell ({len(G)}/5)  thump {m("thump_ms"):.1f} (pulse {tr["width"]:.1f}) click {m("click"):.1f} (true {tr["click"]:.0f})')
    return '\n'.join(O)
names = sys.argv[1:] or list(CASES)
if len(names) == 1: print(run(names[0], CASES[names[0]]))
else:                                                   # one process per case (joblib's pools are blocked in the sandbox)
    P = [subprocess.Popen([sys.executable, __file__, k], stdout=subprocess.PIPE, text=True) for k in names]
    for p in P: print(p.communicate()[0], end='')
