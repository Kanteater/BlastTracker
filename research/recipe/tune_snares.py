"""After the fit: the stick's click, and the ring of a typical hit instead of the one that happened to be fitted.   python tune_snares.py <name>   (modifier-venv)   -> ../out/recipe/extra_<name>.npz
Hits of the same strength: the same layer where a kit's layers are clean, otherwise every hit about as loud. With a single sample there is nothing to compare: the click is tuned to it alone and the ring stays as it is."""
import sys
from behave import *; import wires as W, tick as K, ring; from snare_render import DRUMS, MORE
OWN = dict(dry='4_1', snare='7_1', snsm='28_1', naked='4_1', unruly='4_1', rusty='8_2')
def extra(n):
    X = np.load(OUT + f'extra_{n}.npz'); return dict(click=dict(at=float(X['at']), db=X['db'], bed=X['bed']), typical=X['typical'])
if __name__ == '__main__':
    torch.set_num_threads(1); n = sys.argv[1]; AT, CH, LD, RG = DRUMS[n]; r = load(OUT + n + '.npz'); x = np.load(OUT + n + '.npy'); w = W.read(r, x, AT); R = np.load(OUT + n + '_all.npz'); g = {k: level(R[k]) for k in R.files}; lay = OWN[n].split('_')[0]
    takes = [R[k] for k in R.files if (k.split('_')[0] == lay if n in ('naked', 'dry') else abs(g[k] - g[OWN[n]]) < 1.6)]; ty = ring.typical(r, x, takes, spots(np.exp(num(r['lf'])), r)); kw = dict(stretch=1., w=w, choke=CH, loud=LD, at=AT, loose=RG, typical=ty)
    m, c, up, low = K.tune(K.read(r, x, w), takes, lambda c: [hit(r, 'snare', 0., 100 * AT + 50 + i, click=c, **kw) for i in range(6)]); np.savez(OUT + f'extra_{n}.npz', at=c['at'], db=c['db'], bed=c['bed'], typical=ty)
    print(n, f'{len(takes)} takes, click at {1e3 * c["at"]:.1f} ms; still missing in four octaves, dB: spike', np.round(up, 1), ' right after', np.round(low, 1))
