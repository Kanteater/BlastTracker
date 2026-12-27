"""How much of a behaviour table foretells a kick best: none, half, all?   python half_check.py   (modifier-venv, about a minute; needs targets.py and the fits)
Three kicks that measure.py never uses, each from one hit, against their other real hits. Miss in dB as in check.py, for all strengths and for hits more than 4 dB softer. Result: DRUM_MANUAL.md, 4.5"""
from behave import *; from sounds import *; from bands import *; import numpy as np
torch.set_num_threads(2)
def tab(X): return 10 * np.log10(np.mean([10 ** ((table(x, MT) - level(x)) / 10) for x in X], 0))
A = (0., .25, .5, .75, 1., 1.25)
for name in ('sm', 'groove', 'kick'):
    kind, own, given = SOUNDS[name]; R = np.load(OUT + name + '_all.npz'); L = {k: level(R[k]) for k in R.files}; g = strengths(name, L); r = load(OUT + name + '.npz'); T = {k: tab([R[k]]) for k in L}; ok = {}
    for k in L: x = R[k]; N = table(np.r_[np.zeros(LEAD), x[-int(.12 * SR):]], np.array([0, .12]))[:, :1] - L[k]; ok[k] = (T[k] > T[k].max() - 45) & (T[k] > N + 6)
    out = [k for k in L if k.split('_')[0] == own.split('_')[0]] + ([str(q) for q in range(1, 6)] if name == 'groove' else []); K = [k for k in L if k not in out]; soft = [k for k in K if g[k] < -4]
    m = lambda G, S: np.mean([np.nanmean(np.where(ok[k], np.abs(G[k] - T[k]), np.nan)) for k in S]); print(name, kind, 'tones', len(r['lf']), 'hits', len(K), 'soft', len(soft), '| volume only: all %.2f soft %.2f' % (m({k: T[own] for k in K}, K), m({k: T[own] for k in K}, soft)), flush=True)
    for a in A: G = {k: tab([hit(r, kind, g[k], 60 + s, stretch=1., amount=a) for s in range(3)]) for k in K}; print('   amount %.2f  all %.2f  soft %.2f' % (a, m(G, K), m(G, soft)), flush=True)
