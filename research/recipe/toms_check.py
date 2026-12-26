"""Toms the plugin made from one sample, against real hits it never heard, played by the plugin's own engine.   (bp-venv, after Tests/build_drum_test.sh)
python toms_check.py <folder with the drums> ["rusty 14" ...]   -> for several ways of behaving: dB off by band and moment on equal, softer and harder hits, and the pitch drop
The tom behaviour is judged with the drum's own kit left out of it ("tom, others"), next to the finished one ("tom")."""
import os, sys, json, tempfile; from toms_sets import *; import hats_check as C; from bands import table, FM, MM, EB; from toms_measure import track; C.SEC = 1.75
OUT = os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/'; B = dict(np.load(OUT + 'behaviour.npz')); EACH = np.load(OUT + 'tom_setting.npz')['each'];          # by kit: dp, rusty, unruly (toms_settings.py, bent by 7)
MT = np.array([0, 10, 30, 60, 110, 200, 350, 600]) / 1e3
D = {'dp hi': 'Tom high, Dynamic Percussion', 'dp med': 'Tom mid, Dynamic Percussion', 'dp lo': 'Tom low, Dynamic Percussion', 'rusty 14': 'Tom 14, Big Rusty', 'rusty 15': 'Tom 15, Big Rusty', 'rusty 18': 'Tom 18, Big Rusty', 'sm 1': 'private SM tom 1'}
def real(h):
    """all hits, their levels, loudest first, and the one it learned from"""
    X = [cut(p, 1.75)[0] for p, *_ in TOMS[h] if not p.endswith('.reapeaks')]; L = np.array([level(x) for x in X]); o = np.argsort(L)[::-1]; return X, L, o, o[len(o) // 6]
def play(p, d, seeds, at=80., **k): return C.live(p, [(float(np.clip(at + v / .21, 0, 100)), 0, int(s), 15, k) for v, s in zip(d, seeds)])[0]
def others(h):
    """the setting without the kit that h belongs to, worked out as in toms_settings.merge"""
    A = EACH[[i for i, k in enumerate(('dp', 'rusty', 'unruly')) if k != h.split()[0]]]; n = np.isfinite(A).sum(0); mean = np.where(n > 0, np.nanmean(np.where(n > 0, A, 0), 0), 0); sd = np.where(n > 1, np.nanstd(np.where(n > 0, A, 0), 0, ddof=1), .3); u = mean * mean ** 2 / (mean ** 2 + sd ** 2 / np.maximum(n, 1) + 1e-9)
    for m in range(1, 6): u[:, m] = np.where(n[:, m] == 0, u[:, m - 1], u[:, m])
    return np.nan_to_num(u)
def way(p, **k):
    """the same drum with another behaviour, as a file of its own"""
    j = json.load(open(p)); j['behaviour'].update({a: v.tolist() if isinstance(v, np.ndarray) else v for a, v in k.items()}); f = tempfile.mktemp(suffix='.blastdrum'); json.dump(j, open(f, 'w')); return f
def sharp(x, f0):
    """cents over the rest at 30-60 and 60-100 ms"""
    r = track(x, f0)[0]; m = lambda a, b: np.median(r[LEAD + int(a * SR):LEAD + int(b * SR)]); e = m(.45, .7); return np.array([1200 * np.log2(m(a, b) / e) for a, b in ((.03, .06), (.06, .1))])
if __name__ == '__main__':
    for h in sys.argv[2:] or list(D):
        p = f'{sys.argv[1]}/{D[h]}.blastdrum'
        if not os.path.exists(p): continue
        X, L, o, i = real(h); J = json.load(open(p)); f0 = J['behaviour'].get('main', 100.); tab = lambda y: table(y, MT) - level(y); R = np.array([tab(x) for x in X]); raw = table(X[i], MT); ok = raw > raw.max() - 45; rel = L - L[i]
        near = [j for j in o if j != i and abs(rel[j]) < 1.5][:8]; soft = [j for j in o if -21 < rel[j] < -4]; soft = soft[::max(1, len(soft) // 16)]; dist = lambda a, b: np.abs(a - b)[ok].mean(); M = lambda q: R[q].mean(0); apart = np.mean([dist(R[j], M([k for k in near + [i] if k != j])) for j in near]) if len(near) > 1 else np.nan
        full = np.array(J['behaviour']['slope']); low = EB[1:] <= 1.6 * f0; S = others(h); S[low] = full[0]; none = np.zeros_like(full); old = dict(free=0., drop=.04, curve=0.)
        W = {'tom': p, 'tom, others': way(p, slope=S), 'tom, straight': way(p, curve=0.), 'muffled kick': way(p, slope=B['muffled kick|slope'], **old), 'snare': way(p, slope=B['snare|slope'], **old), 'volume only': way(p, slope=none, **old)}
        cents = lambda Q: '/'.join(f'{v:.0f}' for v in np.median([sharp(y, f0) for y in Q], 0)); far = [j for j in soft if rel[j] < -8]
        print(f'\n{h}: main note {f0:.0f} Hz, {len(J["tones"])} tones; {len(near)} equal hits ({apart:.1f} dB apart), {len(soft)} softer down to {min(rel[soft]):.0f} dB, learned from {L[i] - L[o[0]]:.1f} dB under the loudest. Pitch over rest, cents at 30-60/60-100 ms: this one {cents([X[i]])}, real soft ones {cents([X[j] for j in far])}')
        q0 = play(p, [0.], [0], variation=0)[0]; e = (tab(q0) - R[i]); print(f'  rebuilt {dist(tab(q0), R[i]):.1f} dB, cents {cents([q0])}; worst bands ' + ' '.join(f'{FM[b]:.0f}Hz {np.abs(e[b][ok[b]]).mean():.1f}' for b in np.argsort([-np.abs(e[b][ok[b]]).mean() if ok[b].any() else 0 for b in range(13)])[:3]))
        for n, f in W.items():
            Y = play(f, rel[soft], range(20, 20 + len(soft))); eq = play(f, [0.] * 6, range(6)); e = np.array([dist(tab(y), R[j]) for y, j in zip(Y, soft)]); s = rel[soft]; g = lambda a, b: e[(s >= a) & (s < b)].mean() if ((s >= a) & (s < b)).any() else np.nan; bias = np.mean([tab(y) - R[j] for y, j in zip(Y, soft) if rel[j] < -8] or [none[:, :1] * np.ones(len(MT) - 1)], 0); bb = lambda a, b: np.mean([bias[k][ok[k]].mean() for k in range(13) if a <= FM[k] < b and ok[k].any()] or [np.nan])
            print(f'  {n:14s} equal {np.mean([dist(tab(y), M(near)) for y in eq]) if near else np.nan:.1f} | softer {e.mean():.1f} (to -9: {g(-9, 0):.1f}, to -14: {g(-14, -9):.1f}, below: {g(-30, -14):.1f}) | too bright by <300 {bb(0, 300):+.1f}, <1k {bb(300, 1000):+.1f}, <4.5k {bb(1000, 4500):+.1f}, above {bb(4500, 2e4):+.1f} | cents when soft {cents([y for y, j in zip(Y, soft) if rel[j] < -8])}', flush=True)
            if f != p: os.remove(f)
        print(f'  recording turned down: softer {np.mean([dist(R[i], R[j]) for j in soft]):.1f}')
