"""Does ONE recorded hit, turned into a recipe, predict the drum's other hits?   python check.py <name>   (bp-venv, after guess.py)
Tone only (all at the same loudness), 13 bands x 6 moments up to 350 ms, dB; cells more than 45 dB under the loudest or near the noise floor are left out.
Against: the hit itself only turned up or down, and for the kick the old kick engine and the overlay (keep the recording, change its tone)."""
import os, sys, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from bands import *; from sounds import *; OUT = H + '/../out/recipe/'
def tab(X): return 10 * np.log10(np.mean([10 ** ((table(x, MT) - level(x)) / 10) for x in X], 0))
def rows(name, V, T, ok, g, own):
    print(f'\n{name}: average miss over the other hits, dB            all   first 110 ms   110-350 ms | hits by strength, soft to hard')
    K = sorted(T, key=lambda k: g[k]); K = [k for k in K if k not in own]
    for v, G in V.items(): D = {k: np.where(ok[k], np.abs(G[k] - T[k]), np.nan) for k in K}; a = lambda s: np.mean([np.nanmean(D[k][:, s]) for k in K if np.isfinite(D[k][:, s]).any()]); print(f'  {v:44s} {a(slice(None)):5.1f} {a(slice(0, 4)):9.1f} {a(slice(4, 6)):12.1f}       | ' + ' '.join(f'{np.nanmean(D[k]):4.1f}' for k in K))
    print('  strength, dB under the hit it learned from' + ' ' * 40 + '| ' + ' '.join(f'{g[k]:4.0f}' for k in K))
def bias(G, T, ok, K): return np.nanmean([np.where(ok[k], G[k] - T[k], np.nan) for k in K], 0)
def show(t, B): print('  ' + t); [print(f'    {EB[b]:5.0f}-{EB[b + 1]:<6.0f}' + ' '.join('    .' if np.isnan(v) else f'{v:5.1f}' for v in B[b])) for b in range(len(FM))]
if __name__ == '__main__':
    name = sys.argv[1]; kind, own, given = SOUNDS[name]; R = np.load(OUT + name + '_all.npz'); G = np.load(OUT + f'guess_{name}.npz'); L = {k: level(R[k]) for k in R.files}; g = strengths(name, L); T = {k: tab([R[k]]) for k in L}; ok = {}
    for k in L: x = R[k]; N = table(np.r_[np.zeros(LEAD), x[-int(.12 * SR):]], np.array([0, .12]))[:, :1] - L[k]; ok[k] = (T[k] > T[k].max() - 45) & (T[k] > N + 6)
    V = {'NEW: recipe + behaviour': {k: tab(G[k]) for k in L}, 'the hit itself, volume only': {k: T[own] for k in L}}
    if 'kick' in kind:
        sys.path.insert(0, H + '/../drumlab'); os.chdir(H + '/../drumlab'); import noise as nz, anykick as ak, overlay as ov; al = lambda y: np.roll(y, LEAD - int(np.argmax(np.abs(y) > .05 * np.abs(y).max())) + 22); top = -17. - (4.1 if name == 'kick' else 3.5 if name == 'groove' else 3.9)
        if name in OLD:
            s, v, _ = ak.load(OLD[name] + '_one_placedhalf'); old = {k: [al(ak.hit(s, v, top + g[k], np.random.default_rng(60 + j), 1., .8)) for j in range(6)] for k in L}; V['old kick engine'] = {k: tab(o) for k, o in old.items()}; np.savez(OUT + f'old_{name}.npz', **{k: np.array([np.r_[q, np.zeros(35721)][:35721] for q in o]).astype(np.float32) for k, o in old.items()})
        O = ov.Overlay(np.r_[np.zeros(ov.LEAD), R[own][LEAD:]], up=-17. - top); lay = {k: [al(O.hit(top + g[k], np.random.default_rng(j))) for j in range(4)] for k in L}; V['overlay on the recording'] = {k: tab(o) for k, o in lay.items()}; np.savez(OUT + f'overlay_{name}.npz', **{k: np.array([np.r_[q, np.zeros(35721)][:35721] for q in o[:2]]).astype(np.float32) for k, o in lay.items()})
    if '_' in own: V['(another real hit of the same strength)'] = {k: tab([R[k.split('_')[0] + '_' + str(int(k.split('_')[1]) % (3 if name == 'sm' else 4) + 1)]]) for k in L}
    out = [k for k in L if k.split('_')[0] == own.split('_')[0]] + ([str(q) for q in range(1, 6)] if name == 'groove' else []); rows(name + (' (hits 1-5 left out, defective)' if name == 'groove' else ''), V, T, ok, g, out); soft = [k for k in L if g[k] < -4 and k not in out]; hard = [k for k in L if g[k] > 1 and k not in out]
    if len(sys.argv) > 2:
        for t, K in (('softer hits, NEW minus real, by band and moment (10 30 60 110 200 350 ms)', soft), ('harder hits, NEW minus real', hard)): show(t, bias(V['NEW: recipe + behaviour'], T, ok, K))
