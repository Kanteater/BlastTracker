"""Copies against a real kick at five strengths.  python check.py <patch file, e.g. rusty_full> [copies]
Loudness matched for the table (every hit lined up on its own start), then: loudness itself, slide of the middle pitch, how much single hits scatter."""
import sys, time, pickle, numpy as np, core, kicks, noise as nz, render as rd, anykick as ak, stray
from slap import kweight
SR = nz.SR; FB = [(25, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4200), (4200, 8000), (8000, 16000)]; TW = [(-.002, .004), (.004, .012), (.012, .03), (.03, .06), (.06, .12)]
def table(x, c): x = x / kweight(x); return np.array([[core.db((core.bp(x, SR, lo, hi, 3)[int((c + a) * SR):int((c + b) * SR)] ** 2).mean()) for a, b in TW] for lo, hi in FB])
def middle(x, c): y = np.array([core.bp(x, SR, lo, hi, 2) ** 2 for lo, hi in FB[:6]]); f = np.log2([np.sqrt(a * b) for a, b in FB[:6]]); return [float((lambda e: (e * f).sum() / e.sum())(np.sqrt(y[:, int((c + t) * SR):int((c + t + .01) * SR)].mean(1)))) - np.log2(60) for t in (0, .01, .02, .03, .05, .08)]
def real(name, l, full='rusty', clean=True):
    P = {(h['layer'], h['rep']): h['p'] for h in pickle.load(open(f'{kicks.OUT}/thump_{full}.pkl', 'rb'))[1]}; bad = stray.known(name) if clean else (); return [(h['x'], nz.LEAD + P[l, h['rep']][0] / 1e3) for h in nz.real((l,), name) if (l, h['rep']) not in bad]
if __name__ == '__main__':
    t0 = time.time(); s, v, i = ak.load(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 12; mark = ak.load(sys.argv[1].split('_')[0] + '_full')[1].mark; o = lambda a: ' '.join(f'{q:5.2f}' for q in a); print(sys.argv[1])
    for l in (2, 5, 8, 11, 14):
        R = real(i['name'], l); g = mark[l - 1]; C = [rd.hiss(s, int(.6 * SR), np.random.default_rng(q)) + ak.hit(s, v, g, np.random.default_rng(100 + q)) for q in range(n)]; a, c = np.array([table(*r) for r in R]), np.array([table(x, nz.LEAD) for x in C]); D = c.mean(0) - a.mean(0); bg = np.array([[core.db((core.bp(x / kweight(x), SR, lo, hi, 3)[-5000:] ** 2).mean()) for lo, hi in FB] for x, _ in R]).mean(0)
        print(f'strength {l}: loudness {core.db(np.mean([kweight(x) ** 2 for x in C])) - core.db(np.mean([kweight(x) ** 2 for x, _ in R])):+.1f} dB | copy minus real by band and time {[f"{1e3 * p:.0f}-{1e3 * q:.0f}" for p, q in TW]}, blank = under the hiss')
        for (lo, hi), d, r, b in zip(FB, D, a.mean(0), bg): print(f'   {lo:5d}-{hi:<6d}' + ''.join(f'{x:+8.1f}' if y > b + 6 else '       .' for x, y in zip(d, r)))
        print('   slide, octaves above 60 Hz at 0 10 20 30 50 80 ms: real ' + o(np.mean([middle(*r) for r in R], 0)) + ' | copy ' + o(np.mean([middle(x, nz.LEAD) for x in C], 0))); print('   scatter of the first 30 ms, dB by band: real ' + o(a[:, :, :3].mean(2).std(0, ddof=1)) + ' | copy ' + o(c[:, :, :3].mean(2).std(0, ddof=1)))
    print(f'({time.time() - t0:.0f}s)')
