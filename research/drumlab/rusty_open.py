"""Big Rusty 24" undampened: same changes as the others?  And does its lowest tone bend like the anechoic kick's?"""
import sys, pickle, numpy as np, io, contextlib
import kicks, core, bend_check as bc, fake
with contextlib.redirect_stdout(io.StringIO()): import kick_compare as kc
H = pickle.load(open(f'{kicks.OUT}/rusty24_open.pkl', 'rb'))[0]; Z = pickle.load(open(f'{kicks.OUT}/rusty24.pkl', 'rb'))[0]
for h in H: h['thump'] = np.log2(kc.speed(h['slow'])); h['bright'] = np.log2(h['bright_hit'])
R = kc.D['rusty24']; top = max(h['level'] for h in R); print('hardest hit: dampened %.1f dB, undampened %.1f dB' % (top, max(h['level'] for h in H)))
print('extra change per 1 dB of loudness    ' + ''.join(f'{k:>10s}' for k in kc.F))
lo = min(h['level'] for h in H); same = [h for h in R if h['level'] >= lo - .5]
for t, S in (('dampened, all', R), ('dampened, same loudness range', same), ('undampened', H)):
    o = f'  {t:35s}'
    for k in kc.F: q = np.array([(h['level'], h[k]) for h in S if np.isfinite(h[k])]); o += f'{np.polyfit(q[:, 0], q[:, 1], 1)[0]:+10.2f}'
    print(o)
L = sorted({h['layer'] for h in H}); G = [(f'layer {l}', [(h['slow'], h['noise_rms']) for h in H if h['layer'] == l]) for l in L]; LO, HI = 20, 46
bc.show('Big Rusty undampened, lowest tone', G, LO, HI)
A = dict(f=(30.9, 71.6, 87, 104.4), fade=(55, 30, 90, 20), lev=(1, .7, .6, .5), dur=1.5)
bc.show('FAKE like it, no bend', bc.fakes(**A), LO, HI); bc.show('FAKE like it, bend 300 cents at the hardest', bc.fakes(bend=(0, 300), tau=.085, **A), LO, HI)
bc.show('Big Rusty undampened, 104 Hz tone', G, 95, 125)
