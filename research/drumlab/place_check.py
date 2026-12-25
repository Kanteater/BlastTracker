"""A drum copied from ONE hit somewhere in the range (place.sh): how close do its other strengths come to the real ones?
python place_check.py <drum> <strength:dB below the hardest> ...      first one = the hardest.   Loudness is taken out: only tone counts. Levels per band and moment, dB."""
import sys, numpy as np, core, kicks, noise as nz, anykick as ak, stray
B = np.arange(1, 13)          # 60 Hz to 16 kHz, against the whole hit
def table(X): M = np.array([ak.parts(x, nz.LEAD, bg) for x, bg in X]); return M
def real(drum, l):
    bad = stray.known(drum + '24'); X = [h for h in nz.real((l,), drum + '24') if (l, h['rep']) not in bad]; o = []
    for h in X: c = first(h['x']); x = np.roll(h['x'], int(nz.LEAD * nz.SR) - c); e = ak.env13(x); o.append((x, e[:, -300:].mean(1)))
    return o
def first(x): e = core.bp(x, nz.SR, 40, 200, 2) ** 2; return int(np.argmax(e > .02 * e.max()))
def mean(M): return core.db(np.nanmean(10 ** (M / 10), 0))
def even(M, W=None):
    """Loudness out: the same total energy over all bands and moments."""
    dur = np.array([b - a for a, b in ak.PART])[:, None]; return M - core.db((10 ** (np.nan_to_num(M, nan=-140) / 10) * dur).sum((-2, -1), keepdims=True))
def off(A, T): k = np.isfinite(T) & (T > np.nanmax(T) - 60); D = np.where(np.isfinite(A), A, -140.) - T; return np.sqrt((np.clip(D[k], -25, 25) ** 2).mean()), D
MOVE = np.arange(-6, 6.01, .5)
def tables(X):
    """The mean table for every start point from -6 to +6 ms: hard and soft hits begin differently, so every comparison may pick the start that suits it best."""
    return [even(mean(table([(np.roll(x, int(q * nz.SR / 1e3)), bg) for x, bg in X]))) for q in MOVE]
def near(F, T): d = [off(A, T)[0] for A in F]; k = int(np.argmin(d)); return d[k], F[k]
if __name__ == '__main__':
    drum = sys.argv[1]; Q = [(int(a), float(b)) for a, b in (q.split(':') for q in sys.argv[2:] if ':' in q)]; OUT = ([q[4:] for q in sys.argv if q.startswith('out=')] + ['placed'])[0]; X = {l: real(drum, l) for l, _ in Q}; T = {l: even(mean(table(X[l]))) for l, _ in Q}; W = {l: tables(X[l]) for l, _ in Q}; top = Q[0][0]; pc = [round(100 * (1 - u / 21)) for _, u in Q]
    self = np.mean([near(tables([X[top][i]]), even(mean(table([z for j, z in enumerate(X[top]) if j != i]))))[0] for i in range(len(X[top]))]); print(f'{drum}: real hardest hits differ from each other by {self:.1f} dB. Off from the real hits, dB, columns = strength asked for: ' + ' '.join(f'{p}%' for p in pc)); shift = lambda x: np.roll(x, int(nz.LEAD * nz.SR) - first(x)); AM = (0., .25, .5, .75, 1.); up = []; down = []
    for (l, u), p in zip(Q, pc):
        s, v, i = ak.load(f'{drum}_L{l}_one_{OUT}'); G = {w: tables([(shift(ak.hit(s, v, -17. - w, np.random.default_rng(60 + j), 1.)), np.zeros(13)) for j in range(6)]) for _, w in Q}
        print(f'  from {p:3d}%   copy ' + ' '.join(f'{near(G[w], T[k])[0]:5.1f}' for k, w in Q) + '     the recording itself, only louder or quieter ' + ' '.join(f'{near(W[l], T[k])[0]:5.1f}' for k, w in Q))
        part = lambda a, w: [B0 + a * (B1 - B0) for B0, B1 in zip(G[u], G[w])]          # only a share of the setting's change
        r = {k: [near(part(a, w), T[k])[0] for a in AM] for k, w in Q}; print('              share of the setting 0 25 50 75 100%: ' + '   '.join(f'to {q}%: ' + ' '.join(f'{z:.1f}' for z in r[k]) for (k, w), q in zip(Q, pc) if k != l))
        up += [r[k] for k, w in Q if w < u]; down += [r[k] for k, w in Q if w > u]
        if u: D = near(G[0.], T[top])[1] - T[top]; print('              hardest hit, copy minus real: click ' + ' '.join(f'{d:3.0f}' for d in D[0, 1:]) + ' burst ' + ' '.join(f'{d:3.0f}' for d in D[1, 1:]) + ' 13-28 ms ' + ' '.join(f'{d:3.0f}' for d in D[2, 1:]))
    print('  average off at a share of 0 25 50 75 100%: going up ' + ' '.join(f'{z:.1f}' for z in np.mean(up, 0)) + ' | going down ' + ' '.join(f'{z:.1f}' for z in np.mean(down, 0)))
