"""Closed hats: the ordinary recipe (fit.py) with a closed hat's behaviour.   (modifier-venv)   python hats_closed.py   -> ../out/recipe/hats/closed_hits.npz
The behaviour: hats_summary.py's setting (average of three real kits; the kit played here is one of them, so this is not a blind test) and about 1 dB of variation, each band by itself."""
import os, sys, numpy as np, torch; torch.set_num_threads(1)
import behave as H; from engine import *; from bands import FM, MM, level, table
HATS = os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/hats/'; S = np.load(HATS + 'hat_setting_closed.npz')['slope']
def ready(vary=1.):
    s = np.nan_to_num(S); v = np.zeros((len(FM),) + s.shape); v[np.arange(len(FM)), np.arange(len(FM))] = vary; H._B['closed hat|slope'] = s; H._B['closed hat|vary'] = v.reshape(len(FM), -1)
P = (100, 80, 60, 40, 20)
if __name__ == '__main__':
    ready(); print('setting, dB per dB, 8-16 kHz:', np.round(S[-1], 2)); o = {}
    for n in ('closed_dry', 'closed_rusty', 'closed_unruly'):
        r = load(HATS + n + '_s0.npz'); x = np.load(HATS + n + '.npy'); own = H.hit(r, None, 0., 0); A, B = table(x), table(own); k = A > A.max() - 45; print(f'{n}: {len(r["lf"])} tones, rebuilt {np.abs(A - B)[k].mean():.1f} dB off by band and moment')
        for i in range(8): o[f'{n}|v{i}'] = H.hit(r, 'closed hat', 0., 10 + i, stretch=1.)
        for p in P:
            for i in range(4): o[f'{n}|{p}|{i}'] = H.hit(r, 'closed hat', .21 * (p - 90), 100 * p + i, stretch=1.)
        o[n + '|x'] = x
    np.savez(HATS + 'closed_hits.npz', **o)
