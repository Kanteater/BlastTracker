"""Beater push shape: which one lets one patch cover soft hits too?  python shape.py <q> <weight for soft> <out>"""
import sys, pickle, time, numpy as np, kicks, engine as E, copy_tones as ct
q = float(sys.argv[1]); keep = E.pulse
def pulse(n, sr, t0, w, q_=1.5): return keep(n, sr, t0, w * (q / 1.5) ** .5, q)              # wider base for smoother shapes, so the widths stay comparable
E.pulse = pulse
if __name__ == '__main__':
    t = time.time(); s, H = pickle.load(open(f'{kicks.OUT}/patch_r5.pkl', 'rb')); A = [h for h in H if h['rep'] % 2 == 0]; U = [h for h in H if h['rep'] % 2]
    med = {l: np.median([h['p'] for h in H if h['layer'] == l], 0) for l in range(1, 6)}
    for h in H:                                                                             # restart hits that got stuck away from their neighbours
        if abs(h['p'][2] - med[h['layer']][2]) > 2.5 or h['layer'] == 1: h['p'] = np.array([h['p'][0] if h['layer'] > 1 else 0., med[h['layer']][1], med[h['layer']][2]])
    e1 = lambda S: ' '.join(f"{100 * np.mean([(s.res(h, h['p']) ** 2).sum() for h in S if h['layer'] == l]):5.1f}" for l in range(1, 6))
    s.gains(A)
    while time.time() - t < 30:
        for h in A: s.hit(h, 5)
        s.gains(A); s.shared(A[::2], 1)
    for h in A:                                                                             # try a few start times for every hit, keep the best
        b = []
        for d in (-2., 0., 2.): h2 = dict(h, p=h['p'] + [d, 0, 0]); b.append((s.hit(h2, 6), h2['p']))
        h['p'] = min(b, key=lambda v: v[0])[1]
    s.gains(A)
    for h in U:
        b = []
        for d in (-2., 0., 2.): h2 = dict(h, p=h['p'] + [d, 0, 0]); b.append((s.hit(h2, 6), h2['p']))
        h['p'] = min(b, key=lambda v: v[0])[1]
    print(f'shape {q}: fitted {e1(A)} | unseen {e1(U)} | width by strength ' + ' '.join(f"{np.median([h['p'][1] for h in H if h['layer'] == l]):.1f}" for l in range(1, 6)) + f' ({time.time() - t:.0f}s)')
    pickle.dump((s, H, q), open(f'{kicks.OUT}/patch_q{sys.argv[1]}.pkl', 'wb'))
