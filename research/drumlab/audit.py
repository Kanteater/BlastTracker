"""Do the recordings match their labels?  Checks by sound and by the kits' own mapping files.  python audit.py"""
import os, re, hashlib, collections, pickle, numpy as np, core, kicks
from scipy.stats import spearmanr
K = kicks.KITS
def late(p):                                     # level of the low end 0.2-0.4 s after the hit, against its first 0.1 s
    x, sr = core.load(p); x, n = core.align(x, sr); y = core.bp(x, sr, 25, 200, 2); e = lambda a, b: core.db((y[n + int(a * sr):n + int(b * sr)] ** 2).mean() if len(y) >= n + int(b * sr) else np.nan)
    return e(.2, .4) - e(0, .1)
seen = collections.defaultdict(list)
for n, f in kicks.SETS.items():
    S = f(); H = pickle.load(open(f'{kicks.OUT}/{n}.pkl', 'rb'))[0]; L = sorted({s[1] for s in S})
    for s in S: seen[hashlib.md5(core.sf.read(s[0])[0].tobytes()).hexdigest()].append(f'{n}:{s[1]}/{s[2]}')
    g = lambda k: np.array([np.nanmean([h[k] for h in H if h['layer'] == l]) if any(np.isfinite(h[k]) for h in H if h['layer'] == l) else np.nan for l in L])
    lv, ck = g('level'), g('click'); ok = np.isfinite(ck); back = [f'{L[i]}>{L[i+1]} by {lv[i]-lv[i+1]:.1f}dB' for i in range(len(L) - 1) if lv[i] > lv[i + 1]]
    gap = [np.nanmin([h['level'] for h in H if h['layer'] == b]) - np.nanmax([h['level'] for h in H if h['layer'] == a]) for a, b in zip(L, L[1:]) if any(h['layer'] == b for h in H) and any(h['layer'] == a for h in H)]
    la = [np.nanmean([late(s[0]) for s in S if s[1] == l][:6]) for l in (L[0], L[len(L) // 2], L[-1])]
    print(f"{n:16s} files {len(S):3d} used {len(H):3d} strengths {len(L):2d} | order vs loudness {spearmanr([h['layer'] for h in H], [h['level'] for h in H])[0]:.2f}, vs click {spearmanr(np.array(L)[ok], ck[ok])[0]:.2f} | steps down {back or 'none'} | neighbours overlap {sum(v < 0 for v in gap)}/{len(gap)} | ring at 0.2-0.4 s, soft/mid/hard {la[0]:.0f}/{la[1]:.0f}/{la[2]:.0f} dB")
d = [v for v in seen.values() if len(v) > 1]; print('identical recordings:', d[:12] or 'none', len(d))
# which way does the first low push go, and which mic hears the hit first?
def first(p): x, sr = core.load(p); y = core.bp(x, sr, 0, 200, 2); pk = np.abs(y[:int(.1 * sr)]).max(); i = int(np.nonzero(np.abs(y) > .25 * pk)[0][0]); return np.sign(y[i]), 1000 * i / sr
A, B = kicks.SETS['unruly20'](), {s[1:]: s[0] for s in kicks.SETS['unruly20_out']()}
F = [(first(s[0]), first(B[s[1:]])) for s in A]; print('Unruly first push, in vs out:', collections.Counter((int(a[0]), int(b[0])) for a, b in F), 'out later by %.2f ms (median)' % np.median([b[1] - a[1] for a, b in F]))
A, B = kicks.SETS['naked'](), {s[1:]: s[0] for s in kicks.SETS['naked_sub']()}
F = [(first(s[0]), first(B[s[1:]])) for s in A if s[1:] in B]; print('Naked first push, in vs sub:', collections.Counter((int(a[0]), int(b[0])) for a, b in F), 'sub later by %.2f ms' % np.median([b[1] - a[1] for a, b in F]))
# the kits' own files: does velocity go up with our strength number?
for kit, f in (('BigRusty', 'BigRustyDrums/Programs/mappings/kick_24/k_kick.sfz'), ('BigRusty open', 'BigRustyDrums/Programs/mappings/kick_24/k_nodamp_kick.sfz'), ('Unruly', 'UnrulyDrums/Programs/mappings/k20'), ('SM', 'SMDrums/Programs/mappings/smdrums_sfz_kick.sfz')):
    fs = [f'{K}/{f}'] if os.path.isfile(f'{K}/{f}') else [os.path.join(r, q) for r, _, Q in os.walk(f'{K}/{f}') for q in Q if 'clean' in q]
    for q in fs[:4]:
        V = {}; hi = None; t = open(q, errors='ignore').read()
        for m in re.finditer(r'(?:hivel=(\d+))|(?:vl(\d+)_rr\d)|(?:\\(\d\d)_Kik)', t):
            if kit == 'SM':
                if m.group(3): cur = int(m.group(3))
                elif m.group(1): V.setdefault(cur, set()).add(int(m.group(1)))
            elif m.group(1): hi = int(m.group(1))
            elif m.group(2): V.setdefault(int(m.group(2)), set()).add(hi or 127)
        v = [max(V[k]) for k in sorted(V)]; print(f'{kit:14s} {os.path.basename(q):26s} top velocity per strength: {v}')
