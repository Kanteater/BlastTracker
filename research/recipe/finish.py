"""Clipping and crunch put on after the fit, and the pitch drop switch: all the sounds for the page.   python finish.py <name> [behaviour] [where the recording sits, %]   (modifier-venv)   -> ../out/recipe/finish_<name>.npz
Keys: <velocity>|<seed>|<clipping and crunch on><pitch drop follows velocity>"""
import sys; from behave import *
DRIVE = 1.5          # dB into the ceiling: closest to both tracker kicks, and pinned to it as often as they are
def coarse(r, k):
    """crunch, k times coarser: sampler rate / k, and log2(k) bits fewer"""
    return dict(r, rate=r['rate'] / k, bits=r['bits'] - math.log2(k))
if __name__ == '__main__':
    name = sys.argv[1]; kind = sys.argv[2] if len(sys.argv) > 2 else 'muffled kick'; at = float(sys.argv[3]) if len(sys.argv) > 3 else 80.; r = load(OUT + name + '.npz'); n0 = r['n']; st = life(r) if life(r) > 4 else 1.; r = handles(r, sec=max(.8, (r['n'] - LEAD) / SR)); q = dict(r, rate=T(11025.), bits=T(8.), top=T(.45)); f = OUT + name + '_fin.npz'; own = os.path.exists(f)
    if own: q.update({k: T(float(v)) for k, v in np.load(f).items() if k in FIN})
    h = lambda p, s, z, **k: hit(z, kind, .21 * (p - at), s, stretch=st, **k); o = dict(at=at, own=own); d = handles(q, drive=DRIVE)
    o['clean'] = play(r, seed=5); o['full'] = play(d, seed=5); o['cut'] = o['full'][:n0] * np.r_[np.ones(n0 - 660), np.linspace(1, 0, 660) ** 2]          # cut: stops where the recording stops
    for i, z in enumerate((r, d)):
        for p in range(10, 101, 5):
            for w in (0, 1):
                if p in (20, 40, 60, 80, 90, 100) or w: o[f'{p}|0|{i}{w}'] = h(p, 300 + p, z, follow=float(w)); o[f'{p}|1|{i}{w}'] = h(p, 500 + p, z, follow=float(w))
    c = {k: v for k, v in q.items() if k not in ('rate', 'bits')}
    for g in (1.5, 6, 12, 20): o[f'clip{g}'] = h(at, 5, handles(c, drive=g), vary=0)
    for k in (1, 2, 4): o[f'crunch{k}'] = h(at, 5, coarse(dict(q, top=q['top'] * 4, bits=q['bits'] + 2), k), vary=0)
    for p in (20, 60, 100): o[f'hot{p}'] = h(p, 300 + p, handles(c, drive=12))
    if not own: o['both'] = h(at, 5, coarse(handles(q, drive=12), 2), vary=0)
    S = load(OUT + 'snare.npz'); o['snare'] = hit(S, 'snare', 1., 7, stretch=1.); np.savez(OUT + f'finish_{name}.npz', **{k: np.asarray(v, np.float32) for k, v in o.items()}); lp = lambda y, a, b: 10 * np.log10((np.abs(np.fft.rfft(y)) ** 2)[int(a * len(y) / SR):int(b * len(y) / SR)].sum() / (y ** 2).sum() / len(y) * 2 + 1e-12)
    print(name, len(o) - 2, 'sounds, broken:', [k for k, v in o.items() if not np.isfinite(v).all()]); [print(f'  {t:22s}', ' | '.join(f'{p}%: ' + ' '.join(f'{lp(o[f"{p}|0|{s}"].astype(float), a, b):4.0f}' for a, b in ((300, 1000), (1000, 3000), (3000, 12000))) for p in (20, 40, 60, 80, 100))) for t, s in (('clean', '01'), ('clipping and crunch', '11'))]
