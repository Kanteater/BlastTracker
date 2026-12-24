"""Plays a dropped snare for the listening page and the check.   python drop_render.py <name> ...   (modifier-venv, after drop.py)   -> ../out/recipe/drop/<name>_play.npz, keys <strength %>|<take>
hand|...: the same recipe with the numbers per drum that were set by hand for the benchmark, to see how much of the difference they explain"""
import sys
from behave import *; from drop import open_, OUT as DO; from patterns import PAT; from snare_render import DRUMS, MORE
if __name__ == '__main__':
    torch.set_num_threads(1)
    for n in sys.argv[1:]:
        r, at, kw = open_(n); P = lambda p, i, **k: np.float32(hit(r, 'snare', .21 * (p - at), 100 * p + i, **dict(kw, **k))); need = {(p, 0) for p in (10, 25, 40, 60, 80, 100)} | {(p, i) for p in (40, 80, 100) for i in range(8)} | {(p, i) for q in ('ghost', 'blast') for i, (s, p) in enumerate(PAT[q][2])}; o = {f'{p}|{i}': P(p, i) for p, i in sorted(need)}
        if n in DRUMS: _, c, l, g = DRUMS[n]; h = dict(choke=c, loud=l, loose=g, **MORE.get(n, {})); o.update({f'hand|{p}|{i}': P(p, i, **h) for p in (40, 100) for i in range(8)})
        np.savez(DO + n + '_play.npz', **o); print(n, len(o), 'sounds', 'broken' if any(not np.isfinite(v).all() for v in o.values()) else 'all fine')
