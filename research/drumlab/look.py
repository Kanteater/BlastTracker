import pickle, sys, numpy as np, core, kicks
from copy_tones import R, LEAD, PRE
s, H = pickle.load(open(f'{kicks.OUT}/patch_{sys.argv[1]}.pkl', 'rb'))
print('per hit: strength, pulse width ms, force dB'); print('  '.join(f"{h['layer']}:{h['p'][1]:.1f}/{h['p'][2]:.0f}" for h in H))
B = [(25, 60), (60, 150), (150, 300), (300, 600), (600, 1000)]; T = [(0, 15), (15, 40), (40, 120), (120, 400)]; import copy_tones as ct
print('what is left over (% of that hit\'s energy in the band and time slot), unseen hits / in brackets: how loud that slot is, dB below the band-weighted total')
for l in (1, 3, 5):
    print(' strength', l)
    for lo, hi in B:
        o = f'   {lo:4d}-{hi:<5d}'
        for a, b in T:
            q = slice(int((LEAD + a / 1e3) * R), int((LEAD + b / 1e3) * R)); v = []; w = []
            for h in H:
                if h['layer'] == l and h['rep'] % 2:
                    r = core.bp(s.res(h, h['p']), R, lo, hi, 2)[q]; y = core.bp(PRE(h['y']) / h['rms'], R, lo, hi, 2)[q]; v.append((r ** 2).sum() / (y ** 2).sum()); w.append((y ** 2).sum())
            o += f'{100 * np.median(v):7.0f}% [{core.db(np.median(w)):4.0f}]'
        print(o)
