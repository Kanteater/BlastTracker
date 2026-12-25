"""One ring for all hits of a band: sizes follow a gentle curve against force; each hit then only departs from it as far as its recording insists.
python ring_shared.py <band>   (after ring.py)   -> adds 'c', 'kap', 'dev' to ../out/kicks/ring_<n>.pkl.  Shared part fitted on even repeats, judged on odd ones."""
import sys, pickle, time, numpy as np, core, kicks, ring as rg
def powers(g): u = np.clip((g + 22) / 10, -2, .7); return np.array([1., u, u * u])
if __name__ == '__main__':
    t0 = time.time(); n = int(sys.argv[1]); lo, hi, R, dur, _ = rg.BANDS[n]; name = f'{kicks.OUT}/ring_{n}.pkl'; q = pickle.load(open(name, 'rb')); f, d, b = q['f'], q['d'], q['b']; X = rg.data(lo, hi, R, dur, (1, 2, 3, 4, 5)); K = len(f)
    g = np.array([h['g'] for h in X]); L = np.array([h['layer'] for h in X]); raw = np.array([core.db((h['e'] / np.linalg.norm(h['W'])) ** 2) for h in X]); kap, lev = np.polyfit(g[L > 1] + 22, raw[L > 1], 1)
    for h in X: h['Q'] = rg.basis(h, f, d, b).astype(float); h['a'] = 10 ** (kap * (h['g'] + 22) / 20); h['u'] = powers(h['g'])
    def shared(S, lam=3e-3):
        G = 0; v = 0
        for h in S: M = np.concatenate([w * h['Q'] for w in h['u']]) * h['a'] / h['e']; wt = .3 if h['layer'] == 1 else 1.; G = G + wt * M @ M.T; v = v + wt * M @ h['y']
        D = np.diag(G)[:2 * K]; return np.linalg.solve(G + lam * np.diag(np.r_[D, 3 * D, 3 * D]), v).reshape(3, 2 * K)
    S = [h for h in X if h['rep'] % 2 == 0]; U = [h for h in X if h['rep'] % 2]; c = shared(S)
    def left(H, c, i0, i1, dev=False):
        o = []
        for h in H: s = slice(int(i0 * R), int(i1 * R)); r = h['y'] - (h['u'] @ c + (h['dev'] if dev else 0)) @ h['Q'] * h['a'] / h['e']; o.append((r[s] ** 2).sum() / (h['y'][s] ** 2).sum())
        return 100 * np.median(o)
    T = [(0, .03), (.03, .08), (.08, dur)]; txt = f'{lo}-{hi} Hz (level grows {kap:.2f} dB per dB of force): left over with one shared ring, unseen hits, 9-39 / 39-89 / later ms: '
    for l in (2, 3, 4, 5): txt += f' s{l} ' + '/'.join(f'{left([h for h in U if h["layer"] == l], c, *w):.0f}' for w in T)
    q['c'] = shared(X); q['kap'] = kap; q['dev'] = {}
    for h in X: M = h['Q'] * h['a'] / h['e']; r = h['y'] - (h['u'] @ q['c']) @ M; G = M @ M.T; h['dev'] = np.linalg.solve(G + .05 * np.diag(np.diag(G)), M @ r); q['dev'][h['layer'], h['rep']] = h['dev'][:K] + 1j * h['dev'][K:]
    txt += ' | with each hit\'s own departure: ' + ' '.join(f's{l} ' + '/'.join(f'{left([h for h in X if h["layer"] == l], q["c"], *w, dev=True):.0f}' for w in T) for l in (3, 5)); q['c'] = q['c'][:, :K] + 1j * q['c'][:, K:]
    pickle.dump(q, open(name, 'wb')); print(txt + f' ({time.time() - t0:.0f}s)')
