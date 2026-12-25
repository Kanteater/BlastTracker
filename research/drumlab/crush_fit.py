"""Clipping and decimation as an effect on a finished copy. The drum itself is never touched: only the ceiling is chosen, so that the hiss is choked as deeply as in the sample; rate and bits are given.
python crush_fit.py <name> <copy> <rate Hz> <bits> <out>       -> table, and ../out/kicks/any_<out>.pkl = the same copy with that effect at the end"""
import sys, pickle, numpy as np, core, kicks, noise as nz, anykick as ak, mids
from scipy.signal import correlate
SR = nz.SR; TOPS = [0, 1.2, 1.1, 1.05, 1., .97, .95, .92, .9, .85, .8, .7]
def score(name, copy, rate, bits, tops=TOPS, n=8):
    x = nz.real((1,), name + '24')[0]['x']; X = mids.centre(x); FX = core.db(mids.fine(x)); s, v, i = ak.load(copy); s.crush = None; Y = [ak.hit(s, v, -17. - getattr(s, 'up', 0.), np.random.default_rng(q), 0., .5) for q in range(n)]; top = getattr(s, 'clip', 0) or np.median([np.abs(y).max() for y in Y])
    lag = int(np.argmax(correlate(core.bp(x, SR, 25, 300, 2)[:9000], core.bp(Y[0], SR, 25, 300, 2)[:9000], 'full'))) - 8999; o = []
    for c in tops:
        H = [np.roll(ak.crush(y, c * top, rate, bits) if c else y, lag) for y in Y]; K = np.median([mids.centre(h) for h in H], 0); D = core.db(np.mean([mids.fine(h) for h in H], 0)) - FX; D = D - np.median(D)          # overall volume doesn't count
        o.append((c, np.sqrt((np.log2(K / X)[2:] ** 2).mean()), np.sqrt((D ** 2).mean()), np.median([mids.gaps(h) for h in H]), K))
    return X, mids.gaps(x), o, top, (s, v, i)
if __name__ == '__main__':
    name, copy, rate, bits, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; X, gx, o, top, (s, v, i) = score(name, copy, rate, bits); best = min(o[1:], key=lambda q: abs(q[3] - gx)); print(f'{copy}\n ceiling  mids off  levels off  gaps | centre of the mids at ms ' + ' '.join(f'{t:4d}' for t in mids.T) + f'\n  sample                      {gx:5.0f} |' + ' ' * 26 + ' '.join(f'{q:4.0f}' for q in X))
    for q in o: print(f'{q[0] or "none":>8}  {q[1]:.2f} oct  {q[2]:.1f} dB  {q[3]:7.0f} |' + ' ' * 26 + ' '.join(f'{z:4.0f}' for z in q[4]) + ('  <- chosen' if q is best else ''))
    s.crush = (best[0] * top, rate, bits); pickle.dump((s, v, i), open(f'{kicks.OUT}/any_{out}.pkl', 'wb'))
