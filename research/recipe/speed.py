"""How long does one fitting step take?   [DEV=mps] python speed.py <name>      (mps = the Mac's GPU, only from the Terminal panel)"""
import sys; from fit import *
torch.set_num_threads(int(os.environ.get('THREADS', 3))); x = np.load(OUT + sys.argv[1] + '.npy'); sc = Score(x); m = len(knots(len(x))); o = []
for K in (12, 40, 80, 160):
    r = add(empty(x, .002), [(0, f, 5., 0, 1e-3, 0., 0) for f in np.geomspace(40, 4000, K)], m); polish(sc, r, 3); t = time.time(); _, L = polish(sc, r, 10); o.append((time.time() - t) / 10)
print(f'{sys.argv[1]} on {DEV}: seconds per step with 12 / 40 / 80 / 160 tones: ' + ' / '.join(f'{q:.3f}' for q in o) + f' (score {L:.4f})', flush=True)
