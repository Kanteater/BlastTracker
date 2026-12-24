"""A drum learned from ONE hit of a kit (place.sh): how close do its guesses come to ALL the other hits of that kit?   Loudness is taken out, only tone counts (place_check.py: 12 bands x 5 moments, dB).
python kit_check.py <drum> <hit learned from> <copy name, e.g. placedhalf> [percent of every hit, softest first: 12.5,25,...]     (left out = the hits evenly spread up to 100%)
Because a kit rarely says how hard each hit was played, every real hit is also compared with the guess at ANY velocity ('best at'): do the guesses pass through the real hits at all?"""
import sys, numpy as np, core, kicks, noise as nz, anykick as ak
from place_check import real, even, mean, table, tables, near, first
def guesses(name, l, out, pcs, n=6):
    s, v, i = ak.load(f'{name}_L{l}_one_{out}'); shift = lambda x: np.roll(x, int(nz.LEAD * nz.SR) - first(x)); return {p: tables([(shift(ak.hit(s, v, -17. - .21 * (100 - p), np.random.default_rng(60 + j), 1.)), np.zeros(13)) for j in range(n)]) for p in pcs}
if __name__ == '__main__':
    drum, l0, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; L = sorted({p[1] for p in kicks.SETS[drum + '24']()}); PC = [float(q) for q in sys.argv[4].split(',')] if len(sys.argv) > 4 else [100 * (k + 1) / len(L) for k in range(len(L))]
    X = {l: real(drum, l)[-1:] for l in L}; T = {l: even(mean(table(X[l]))) for l in L}; W0 = tables(X[l0]); GR = sorted(set(PC) | set(np.arange(5, 101, 5.))); G = guesses(drum, l0, out, GR); f = lambda q: ' '.join(f'{z:5.1f}' for z in q); at = PC[L.index(l0)]
    print(f'{drum}, learned from hit {l0}, told {at:.0f}%'); print('  real hit                    ' + ' '.join(f'{l:5d}' for l in L)); print('  its place, %                ' + f(PC)); a = [near(G[p], T[l])[0] for l, p in zip(L, PC)]; b = [near(W0, T[l])[0] for l in L]; print('  guess, off by dB            ' + f(a)); print('  the hit itself, just turned ' + f(b))
    B = [min((near(G[p], T[l])[0], p) for p in GR) for l in L]; print('  best guess at any velocity  ' + f([q[0] for q in B])); print('    found at, %               ' + f([q[1] for q in B])); o = [k for k, l in enumerate(L) if l != l0]; print(f'  average over the other hits: guess {np.mean([a[k] for k in o]):.1f}, just turned {np.mean([b[k] for k in o]):.1f}, best at any velocity {np.mean([B[k][0] for k in o]):.1f}')
    nm = [f'{a}-{b}' for a, b in ak.ALLB][1:]; print('  guess minus real, average over moments, by band (' + ' '.join(nm) + ')')
    for l, p in zip(L, PC): D = near(G[p], T[l])[1]; D = np.where(T[l] > np.nanmax(T[l]) - 60, D - T[l], np.nan); print(f'    hit {l}: ' + ' '.join(f'{z:4.0f}' for z in np.nanmean(D[:, 1:], 0)))
