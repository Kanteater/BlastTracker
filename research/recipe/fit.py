"""The fitter: listens to one recording and writes its recipe.   python fit.py <name> [start number 0-2] [passes] [steps] [recipe to go on from]   (modifier-venv)   -> ../out/recipe/<name>_s<start>.npz
Nothing here knows what kind of sound it is given.

Score = how likely the recording is, if the tones are exact and the noise is random with the recipe's loudness: at every point of three spectrograms, log S + |X - tones|^2 / S, S = expected noise power
(Whittle's likelihood). So noise is never compared wave by wave, only by how loud it should be, and a tone is worth having only if it explains the wave better than noise of the same loudness would.
1 Measure: tones are picked one by one, where a fading sine explains most (matching pursuit with damped sines: Goodwin & Vetterli 1999).   2 Polish: everything together, small nudges (Adam), blurry at first. From the third round on every step also plays the recipe softer and harder (stress).
3 Simplify: a tone stays only if turning it into noise makes the score clearly worse (cost below).   Then new tones are looked for where the match is worst, and so on."""
import sys, os, time, numpy as np, torch, math
from engine import *
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../out/recipe/'; DB = 10 / math.log(10); BW = FC * (2 ** (1 / 6) - 2 ** (-1 / 6)); FLOOR = (.5 * 10 ** (-84 / 20)) ** 2
RINGS = os.environ.get('RINGS') == '1'          # set by make.py for a tom: main_note() finds the first tone and the slide. If no single note stands out, everything goes on as without it
LONG = os.environ.get('LONG_SNARE') == '1'          # set by make.py for a snare that still sounds after .8 s; without these two nothing here changes
COST = [float(v) for v in os.environ.get('COST', '6,5,8,18').split(',')]
def cost(f): return np.interp(np.log(f), np.log([100, 500, 1500, 3000]), COST)          # what a tone must gain, in nats. Low down the ear hears single tones, higher up a crowd of them is hiss. Real drums ring the same way on every hit up to about 1.2 kHz; made of hiss, that ring sounds like gravel
def hush(f):
    """the ear's threshold (Terhardt), as extra power allowed under what we can hear: very low and very high errors don't count"""
    k = np.maximum(f, 15) / 1e3; return 10 ** (.7 * np.clip(3.64 * k ** -.8 - 6.5 * np.exp(-.6 * (k - 3.3) ** 2) + 1e-3 * k ** 4 - 3.4, 0, 55) / 10)
class Score:
    def __init__(o, x):
        o.x = T(x); o.n = len(x); long = o.n > 90000; o.g = 64 if long else 16; C = Clock(o.n); tg = (np.arange(0, o.n, o.g) + o.g / 2 - LEAD) / SR; o.Ig = T(interp(tg, C.kt)).T; o.ong = T(swell(tg) * (tg >= 0)); o.R = []
        for n in ((64,) if not long else ()) + (256, 1024, 4096):          # 64 samples = 1.5 ms, only for the highs: without it a short gap between a stick's crack and what comes after it is painted over
            h = n // (2 if long else 4); w = np.hanning(n + 1)[:-1]; X = o.stft(o.x, n, h, T(w)); m = X.shape[1]; c = np.arange(m) * h; g = np.arange(0, o.n, o.g) + o.g / 2; u = (g[None] - c[:, None] + n / 2) / n; A = np.where((u > 0) & (u < 1), np.sin(np.pi * np.clip(u, 0, 1)) ** 4, 0) * o.g
            N = 1 << 17; p = weights(np.fft.rfftfreq(N, 1 / SR)); rb = np.fft.irfft(p, N); ac = np.fft.irfft(np.abs(np.fft.rfft(w, N)) ** 2, N) / (w ** 2).sum(); k = np.r_[np.arange(n), N - np.arange(n, 0, -1)]; q = np.zeros((len(FC), 2 * n)); q[:, :n] = rb[:, :n] * ac[:n]; q[:, -n:] = rb[:, -n:] * ac[-n:]; Wn = np.maximum(np.fft.rfft(q).real[:, ::2], 0)
            f = np.fft.rfftfreq(n, 1 / SR); e = 1 / (24.7 * (4.37 * f / 1e3 + 1)); e[(f < 20)] *= .3; e[f > 16000] = 0; e *= np.clip((f - 1500) / 1500, 0, 1) if n == 64 else 1.; P = X.abs() ** 2; s = num(P); j = np.arange(len(f)); lo = np.maximum(0, np.floor(j * .84 - .5).astype(int)); hi = np.minimum(len(f), np.ceil(j * 1.19 + 1.5).astype(int)); cs = np.r_[np.zeros((1, m)), np.cumsum(s, 0)]; sm = (cs[hi] - cs[lo]) / (hi - lo)[:, None]
            o.R.append(dict(n=n, h=h, w=T(w), X=X, A=T(A), W=T(Wn), e=T(e / e.sum())[:, None], sm=T(sm), fl=T(FLOOR * hush(f) * (w ** 2).sum())[:, None]))
        n = 2048; h = 512 if not long else 1024; w = np.hanning(n + 1)[:-1]; o.sw = (n, h, T(w)); o.sW = T(weights(np.fft.rfftfreq(n, 1 / SR))); u = (np.arange(0, o.n, o.g)[:, None] + o.g / 2 - np.arange(o.n // h + 1)[None] * h + n / 2) / n; o.sA = T(np.where((u > 0) & (u < 1), np.sin(np.pi * np.clip(u, 0, 1)) ** 4, 0) * o.g); P = num(o.sW @ (o.stft(o.x, *o.sw).abs() ** 2)); Q = np.pad(P, 1, mode='edge'); o.sP = {w: T(np.max([np.pad(P, ((w, w), (1, 1)), mode='edge')[w + i:w + i + P.shape[0], 1 + j:1 + j + P.shape[1]] for i in range(-w, w + 1) for j in (-1, 0, 1)], 0)) for w in range(1, 7)}
        k = np.abs(np.arange(len(FC))[None] - np.arange(len(FC))[:, None]); o.wide = T(np.maximum(0, 1 - k / 6.)); Q = np.pad(num(o.wide @ T(P)), ((0, 0), (1, 1)), mode='edge'); o.sM = T(np.min([Q[:, 1 + j:Q.shape[1] - 1 + j] for j in (-1, 0, 1)], 0)); o.se = T(P.max() * 10 ** -4.5 * hush(FC)[:, None] ** .5)
    def sN(o, f):
        """the recipe's noise in the stress test's bands: what is noise can't drop out"""
        return (o.sW @ o.sW.T) @ (o.env2(f['E']).detach() @ o.sA)
    def stress(o, f):
        """the same recipe with a longer, weaker push and with a shorter, stronger one, at the same loudness: nothing may jump out that wasn't in the recording (tones that hide behind each other do), and nothing may drop out (tones that only add up at this one strength do). A bend moves tones into other bands, so as many neighbours count as it can reach; what drops out is counted over about two octaves"""
        j = 0.; tau = torch.exp(f['ltau']); N = o.sN(f); e0 = float(fall(f, Clock(o.n))[LEAD]) * float(torch.sigmoid(f['sh']).max())
        for a, b in ((1.35, .3), (1.15, .65), (.85, 1.6)): P = o.sW @ (o.stft(tones(f, o.n, tau=tau * a, B=b) + push(f, o.n, tau * a), *o.sw).abs() ** 2); w = int(np.clip(np.ceil(abs(1.5 * np.log2((1 + e0) / (1 + b * e0)))), 1, 6)); over = 10 * torch.log10((P + o.se) / (o.sP[w] + o.se)); lost = 10 * torch.log10((o.sM + o.se) / (o.wide @ (P + N) + o.se)); j = j + (torch.relu(over - 1.) ** 2 + torch.relu(lost - 1.) ** 2).mean()
        return .15 * j
    def stft(o, y, n, h, w): return torch.stft(y, n, h, window=w, center=True, pad_mode='constant', return_complex=True)
    def env2(o, E): return torch.exp(E @ o.Ig / DB) * o.ong
    def cells(o, y, V, q, blur=1e-3):
        S = q['W'].T @ (V @ q['A'].T) + blur * q['sm'] + q['fl']; D = q['X'] - o.stft(y, q['n'], q['h'], q['w']); return torch.log(S) + (D.real ** 2 + D.imag ** 2) / S
    def __call__(o, y, V, blur=1e-3): return sum((o.cells(y, V, q, blur) * q['e']).sum(0).mean() for q in o.R) / len(o.R)
    def nats(o, y, V, f):
        """real evidence around the pitch f, at the resolution that suits a third of an octave there; one number per resolution"""
        r = []
        for q in o.R: F = np.arange(q['X'].shape[0]) * SR / q['n']; k = (F > f / 1.6 - SR / q['n']) & (F < f * 1.6 + SR / q['n']); r.append(float(o.cells(y, V, dict(q, X=q['X']))[k].sum() * q['h'] / q['n']))
        return np.array(r)
def white(r, b, dec):
    """a band's power over time, as if it were part of white noise"""
    n = len(r); y = np.fft.irfft(np.fft.rfft(r) * Clock(n).W[b], n); m = max(33, int(1.2 / BW[b] * SR)) | 1; w = np.hanning(m + 2)[1:-1]; w /= w.sum(); N = 1 << int(np.ceil(np.log2(n + m))); p = np.fft.irfft(np.fft.rfft(y ** 2, N) * np.fft.rfft(w, N), N)[m // 2:m // 2 + n]; return np.maximum(p, 0)[::dec] / (weights(np.linspace(0, SR / 2, 8193))[b].mean())
DEC = np.r_[3., 6, 11, 18, 28, 42, 65, 100, 160, 260]
def look(x, y, r, alpha, used):
    """where would one more fading sine explain most? -> list of (gain, pitch, fade, bends?, size, phase)"""
    n = len(x); C = Clock(n); e = x - y; X = np.fft.rfft(e); F = np.fft.rfftfreq(n, 1 / SR); Q = np.cumsum(num(bend(r, C))) / SR; tau = math.exp(float(r['ltau'])); E = np.einsum('bk,kn->bn', num(r['E']), C.In); found = []; up3 = 3 * np.log2(1 + num(bend(r, C))); Z = 1e-3 * np.array([white(x, b, 1) for b in range(len(FC))]) + FLOOR
    for b in range(1, len(FC) - 3):
        fc = FC[b]; D = 16 if fc < 700 else 4 if fc < 3000 else 1; H = lambda top: np.clip((np.log2(np.maximum(F, 1) / fc) + .75) / .2, 0, 1) * np.clip((.75 + min(top, np.log2(18000 / D / fc)) - np.log2(np.maximum(F, 1) / fc)) / .2, 0, 1); rb = np.fft.irfft(X * H(0), n)[LEAD::D]; t = np.arange(len(rb)) * D / SR; s = 10 ** (E[b, LEAD::D] / 10) * alpha + Z[b, LEAD::D]
        N = 1 << int(np.ceil(np.log2(len(rb) * 6))); fr = np.fft.rfftfreq(N, D / SR); k = np.flatnonzero((fr > fc * 2 ** (-1 / 6)) & (fr <= fc * 2 ** (1 / 6))); up = (1 - np.exp(-t / tau) * (1 + t / tau))
        if len(k) < 2: continue
        q = Q[LEAD::D]
        for warp in ((0, 1) if fc < 700 and q[-1] * fc > .05 else (0,)):
            if warp:          # follow the tone down its slide: on a clock that runs faster while the pitch is higher it stands still, and what it has to beat is the noise wherever it is at that moment
                tt = t + q; u = np.arange(int(tt[-1] * SR / D) + 1) * D / SR; ti = np.interp(u, tt, t); g0 = np.gradient(ti, u); rb = np.fft.irfft(X * H(up3[LEAD] / 3), n)[LEAD::D]; at = np.minimum(b + np.round(up3[LEAD::D]).astype(int), len(FC) - 1); a = LEAD + np.arange(len(t)) * D; s = 10 ** (E[at, a] / 10) * alpha + Z[at, a]
                N = 1 << int(np.ceil(np.log2(len(u) * 6))); fr = np.fft.rfftfreq(N, D / SR); k = np.flatnonzero((fr > fc * 2 ** (-1 / 6)) & (fr <= fc * 2 ** (1 / 6)))
            for d in DEC:
                g = up * np.exp(-d * t); z = rb * g / s
                if warp: z = np.interp(u, tt, z) * g0
                A = np.fft.rfft(z, N)[k] * D; v = (g * g / s).sum() * D; L = np.abs(A) ** 2 / v; i = int(np.argmax(L)); found.append((L[i], fr[k[i]], d, warp, 2 * np.abs(A[i]) / v, np.angle(A[i]), b))
    out = []
    for c in sorted(found, reverse=True):
        if c[0] < cost(c[1]): continue
        if all(abs(math.log2(c[1] / o[1])) > .2 or LONG and apart(c, o) for o in out) and all(abs(c[1] - f) > .6 * min(c[2], 30) / math.pi for f in used): out.append(c)
    return out
def apart(c, o):
    """c is a loud, short tone and o a quiet, slow one: they explain different moments, so o can't stand in for c. The longer a sound, the more there is to gain from its quiet tail:
    with 1.5 s of a real snare a tone at 190 Hz, 54 dB under the main note at 178, won over it in every round, and the main note never got in (that is why snares were cut at .8 s)"""
    return c[2] > 4 * o[2] and c[4] > 4 * o[4]
def empty(x, tau):
    n = len(x); m = len(knots(n)); i = np.minimum((LEAD + knots(n) * SR).astype(int), n - 1); E = np.array([10 * np.log10(white(x, b, 1)[i] + FLOOR / 30) for b in range(len(FC))]); K = 0
    return dict(lf=T(np.zeros(K)), ld=T(np.zeros(K)), la=T(np.zeros(K)), ph=T(np.zeros(K)), sh=T(np.zeros(K)), G=T(np.zeros((K, m))), E=T(E), ltau=T(math.log(tau)), push=T(np.zeros(2)), lB=T(-6.), lk=T(math.log(30.)), b=T(np.zeros(m)), n=n)
def full(r): a = torch.exp(r['la']); return dict({k: v for k, v in r.items() if k not in ('la', 'ph')}, c=torch.stack([a * torch.cos(r['ph']), a * torch.sin(r['ph'])], 1))
def add(r, C, m):
    return dict(r, lf=torch.cat([r['lf'], T([math.log(c[1]) for c in C])]), ld=torch.cat([r['ld'], T([math.log(c[2]) for c in C])]), la=torch.cat([r['la'], T([math.log(c[4]) for c in C])]), ph=torch.cat([r['ph'], T([c[5] for c in C])]), sh=torch.cat([r['sh'], T([2. if c[3] else -2. for c in C])]), G=torch.cat([r['G'], T(np.zeros((len(C), m)))]))
def keep(r, k): return dict(r, **{q: r[q][k] for q in ('lf', 'ld', 'la', 'ph', 'sh', 'G')})
LR = dict(lf=3e-4, ld=.03, la=.03, ph=.03, sh=.05, G=.15, E=.4, ltau=.015, push=2e-3, lB=.03, lk=.03, b=.03)
def rules(r, sc, y1):
    """keeps the numbers sane: volume curves without needless bends, no deep noise band changing faster than it can, no tones that cancel each other out"""
    kt = T(knots(r['n'])); b = r['b']; G = r['G']; E = r['E']; dt = kt[1:] - kt[:-1]; j = 1e-4 * ((b[2:] - 2 * b[1:-1] + b[:-2]) ** 2).sum() + 1e-6 * (b ** 2).sum()
    if len(G): j = j + 4e-5 * ((G[:, 2:] - 2 * G[:, 1:-1] + G[:, :-2]) ** 2).sum() + 1e-5 * (G ** 2).sum(); a = (y1[:, LEAD:LEAD + 6000] ** 2).sum(); b = (y1.sum(0)[LEAD:LEAD + 6000] ** 2).sum(); j = j + .3 * torch.relu(torch.log(a / (b + 1e-9)) - .25)
    slow = torch.clamp(1 / (T(BW)[:, None] * (dt[None] + .001)), max=30.) / 30; return j + 2e-5 * ((E[:, 2:] - 2 * E[:, 1:-1] + E[:, :-2]) ** 2).sum() / 4 + 1.5e-5 * ((E[:, 1:] - E[:, :-1]) ** 2 * slow).sum()
def polish(sc, r, steps, blur=(1e-3, 1e-3), hold=(), test=False):
    P = {k: v.detach().clone().requires_grad_() for k, v in r.items() if torch.is_tensor(v) and v.numel() and k not in hold}; r = dict(r, **P); opt = torch.optim.Adam([dict(params=[v], lr=LR[k]) for k, v in P.items()], betas=(.9, .99)); base = [g['lr'] for g in opt.param_groups]
    for i in range(steps):
        z = i / max(1, steps - 1); bl = blur[0] ** (1 - z) * blur[1] ** z
        for g, l in zip(opt.param_groups, base): g['lr'] = l * min(1, (i + 1) / 10) * (1 - .9 * z ** 2)
        opt.zero_grad(); f = full(r); y1 = tones(f, r['n'], each=True); y = y1.sum(0) + push(f, r['n']); L = sc(y, sc.env2(r['E']), bl); L = L + sc.stress(f) if test and len(r['lf']) else L; (L + rules(r, sc, y1)).backward(); opt.step()
        with torch.no_grad(): P['ltau'].clamp_(math.log(2e-4), math.log(2e-2)); P['lB'].clamp_(-8, 6.) if 'lB' in P else 0; P['lk'].clamp_(math.log(2.), math.log(300.)) if 'lk' in P else 0; P['E'].clamp_(-110, 10); P['ld'].clamp_(math.log(.5), math.log(600.)) if 'ld' in P else 0
    return {k: (v.detach() if torch.is_tensor(v) else v) for k, v in r.items()}, float(L)
def earn(sc, r):
    """for every tone: how many nats worse the score gets if noise has to do its job, minus its cost"""
    f = full(r); n = r['n']; y1 = tones(f, n, each=True); y = y1.sum(0) + push(f, n); V = sc.env2(r['E']); out = []; F = np.exp(num(r['lf'])); Wm = weights(np.linspace(0, SR / 2, 8193)).mean(1)
    for k in range(len(F)):
        w = T(weights(F[k:k + 1])[:, 0]); p = (y1[k] ** 2); g = sc.g; m = len(V[0]); p = torch.nn.functional.pad(p, (0, m * g - n)).reshape(m, g).mean(1) if m * g >= n else p[:m * g].reshape(m, g).mean(1)
        s = max(1, int(1 / F[k] * SR / g)) | 1; p = torch.nn.functional.avg_pool1d(p[None, None], s, 1, s // 2)[0, 0]; out.append(max(sc.nats(y - y1[k], V + (w / T(Wm))[:, None] * p[None] * (w > 0)[:, None], F[k]) - sc.nats(y, V, F[k])) - cost(F[k]))
    return np.array(out)
def bend_guess(x, r):
    """does the pitch fall, and how? try plain falls, see which one makes the low tones easiest to explain, then redraw the best one's curve bit by bit as long as that helps"""
    best = (-1, None); m = len(knots(len(x)))
    for B in (0, .1, .25, .5, 1., 2., 4., 10., 30., 100.):
        for k in ((30.,) if B == 0 else (5., 12., 25., 50., 100.)):
            q = dict(r, lB=T(math.log(max(B, 1e-3))), lk=T(math.log(k))); s = low(x, q); best = max(best, (s * (1.03 if B == 0 else 1), (B, k)))
    s, (B, k) = best; b = np.zeros(m); q = dict(r, lB=T(math.log(max(B, 1e-3))), lk=T(math.log(k)))
    if B:
        bump = np.maximum(0, 1 - np.abs(np.arange(m)[None] - np.arange(m)[:, None]) / 2); rough = lambda c: 2e-4 * (np.diff(c, 2) ** 2).sum(); s -= rough(b)
        for step in (1., .5, .25, .12, .06):
            for _ in range(3):
                old = s
                for i in range(m):
                    for h in (step, -step): c = np.clip(b + h * bump[i], -6, 6); v = low(x, dict(q, b=T(c))) - rough(c); s, b = (v, c) if v > s else (s, b)
                if s < old + 1e-4: break
        kt = knots(len(x)); e = np.exp(math.log(B) - k * kt + b); e = np.maximum((1 + e) / (1 + e[-1]) - 1, .01); b = np.log(e) - math.log(B) + k * kt          # measured from where the pitch ends up
    return s, (B, k, b)
def low(x, r):
    n = len(x); C = Clock(n); D = 16; X = np.fft.rfft(x); F = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(X * np.clip((600 - F) / 100, 0, 1), n)[LEAD::D]; t = np.arange(len(y)) * D / SR; Q = np.cumsum(num(bend(r, C)))[LEAD::D] / SR; tt = t + Q; u = np.arange(int(tt[-1] * SR / D) + 1) * D / SR; ti = np.interp(u, tt, t); dt = np.gradient(ti, u); N = 1 << int(np.ceil(np.log2(max(len(u), 8192))) + 2); s = 0; tot = (y ** 2).sum()          # u: a clock that runs faster while the pitch is higher; on it a falling tone stands still
    for d in (6, 12, 24, 45, 80):
        g = np.exp(-d * t); z = np.interp(ti, t, y * g) * dt; s = max(s, (np.abs(np.fft.rfft(z, N)[int(18 * N * D / SR):]) ** 2).max() * 2 / (g * g).sum() / tot)
    return s
def main_note(x, r):
    """a tom is nearly all one long note that slides. The note and its slide that explain most of the low end, straight from the wave: (energy it takes away, 0 - 1; slide; tone as look() gives it). look() weighs everything by how much noise it expects, and next to a strong, slow note that misleads it: it heard a tom at 84 Hz as 71, 11 dB louder than the drum"""
    n = len(x); C = Clock(n); D = 16; X = np.fft.rfft(x); F = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(X * np.clip((600 - F) / 100, 0, 1), n)[LEAD::D]; t = np.arange(len(y)) * D / SR; tot = (y ** 2).sum(); best = (0,); up = 1 - np.exp(-t / .002)
    def solve(Q, f, d):
        w = 2 * np.pi * f * (t + Q); M = (up * np.exp(-d * t))[:, None] * np.stack([np.cos(w), -np.sin(w)], 1); c, *_ = np.linalg.lstsq(M, y, rcond=None); return 1 - ((y - M @ c) ** 2).sum() / tot, c
    def slide(B, k): return np.cumsum(num(bend(dict(r, lB=T(math.log(B)), lk=T(math.log(k))), C)))[LEAD::D] / SR
    for B in (1e-3, .05, .1, .15, .2, .25, .3, .4, .5, .7, 1.):
        for k in ((30.,) if B < .01 else (3., 4.5, 6., 8., 11., 15., 25., 50.)):
            Q = slide(B, k); tt = t + Q; u = np.arange(int(tt[-1] * SR / D) + 1) * D / SR; ti = np.interp(u, tt, t); dt = np.gradient(ti, u); N = 1 << int(np.ceil(np.log2(max(len(u), 8192))) + 2)
            for d in (1.2, 3, 6, 12, 24, 45): g = np.exp(-d * t); A = np.abs(np.fft.rfft(np.interp(ti, t, y * g) * dt, N)); lo = int(35 * N * D / SR); i = lo + int(np.argmax(A[lo:])); best = max(best, (2 * A[i] ** 2 / (g * g).sum() / tot, B, k, d, i * SR / D / N))
    _, B, k, d, f = best; s, c = solve(slide(B, k), f, d)
    for h in (.1, .05, .025, .012, .006, .003):          # closer and closer: slide, speed, pitch and fade in turn
        for _ in range(6):
            old = s
            for q in ((h, 0, 0, 0), (0, h, 0, 0), (0, 0, h / 20, 0), (0, 0, 0, 2 * h), (h, 0, -h / 10, 0), (h, h, 0, 0), (h, -h, 0, 0)):
                for z in (1, -1):
                    v = [a * math.exp(z * e) for a, e in zip((B, k, f, d), q)]; s1, c1 = solve(slide(v[0], v[1]), v[2], v[3])
                    if s1 > s: s, c, (B, k, f, d) = s1, c1, v
            if s < old + 1e-5: break
    return s, (B, k), (0., f, d, 1, float(np.hypot(*c)), float(np.arctan2(c[1], c[0])), 0)
def fit(x, start=0, passes=5, steps=60, say=print):
    global LONG
    rng = np.random.default_rng(start); sc = Score(x); n = len(x); m = len(knots(n)); r = empty(x, (.0012, .0005, .0025)[start % 3]); g, (B, k, b) = bend_guess(x, r); B, k = (B, k) if start % 3 == 0 else ((.4, 40.), (1.5, 40.))[start % 3 - 1]; free = os.environ.get('FREEB', '1') == '1'; r['lB'] = T(math.log(max(B, .03 if free else 1e-3))); r['lk'] = T(math.log(k)); hold = ('lB', 'lk', 'b') if B == 0 and not free else (); r['b'] = r['b'] if start % 3 else T(b); say(f'start {start}: bend B {B} speed {k} (one tone explains {100 * g:.0f}% of the lows)')          # free: even a sound that seems to hold its pitch may slide a little (a snare: 5 %), so never nail it down
    r['E'] = r['E'] + T(rng.normal(0, 2. if start else 0, r['E'].shape)); a = np.r_[np.geomspace(.05, 1, max(1, passes - 2)), 1, 1]
    if RINGS:
        q = dict(r, b=torch.zeros_like(r['b'])); s, (B, k), c = main_note(x, q)          # always without the freely drawn curve
        if s > .7: r = add(dict(q, lB=T(math.log(B)), lk=T(math.log(k))), [c], m); r['sh'] = T([6.]); LONG = True; LR.update(lB=.003, lk=.003, b=.003)          # a hundred cycles later a small mistake in the slide is a whole wave, so it only moves gently from here
        say(f'  main note {c[1]:.1f} Hz, drop {B:.2f}, speed {k:.1f}: explains {100 * s:.0f}% of the lows' + ('' if s > .7 else ', too little to start from'))
    for p in range(passes):
        f = full(r); y = num(tones(f, n) + push(f, n)) if len(r['lf']) else np.zeros(n); C = look(x, y, r, a[p], np.exp(num(r['lf']))); r = add(r, C, m)
        if start and len(C): j = -len(C); r = {q: (v.clone() if torch.is_tensor(v) else v) for q, v in r.items()}; r['la'][j:] += T(rng.normal(0, .15, len(C))); r['ld'][j:] += T(rng.normal(0, .25, len(C))); r['ph'][j:] += T(rng.normal(0, .2, len(C)))
        r, L = polish(sc, r, steps, (.1 * .1 ** p, .1 * .1 ** min(p + 1, 2)) if p < 2 else (1e-3, 1e-3), hold=hold, test=p >= 2); w = earn(sc, r); say(f'  pass {p}: +{len(C)} tones, score {L:.3f}, {int((w < 0).sum())} of {len(w)} did not earn their place'); r = keep(r, np.flatnonzero(w >= 0)) if len(w) else r
    r, L = polish(sc, r, steps * 2, hold=hold, test=True); w = earn(sc, r); r = keep(r, np.flatnonzero(w >= 0)); r, L = polish(sc, r, steps, hold=hold, test=True); f = full(r); K = len(r['lf']); say(f'  done: {K} tones, score {L:.4f}, with the cost of the tones {L + total(sc, r):.4f}, of that the stress test {float(sc.stress(f)):.4f}, push {1e3 * math.exp(float(r["ltau"])):.2f} ms'); return f, L + total(sc, r)
def resume(x, r, passes=5, steps=45, say=print):
    """goes on from a finished recipe: more rounds of looking for what is still missing"""
    sc = Score(x); m = len(knots(len(x))); c = num(r['c']); r = dict({k: v for k, v in r.items() if k not in ('c', 'J')}, la=T(np.log(np.hypot(*c.T) + 1e-12)), ph=T(np.arctan2(c[:, 1], c[:, 0])))
    for p in range(passes):
        f = full(r); C = look(x, num(tones(f, sc.n) + push(f, sc.n)), r, 1., np.exp(num(r['lf']))); r = add(r, C, m); r, L = polish(sc, r, steps, test=True); w = earn(sc, r); say(f'  more {p}: +{len(C)} tones, score {L:.3f}, {int((w < 0).sum())} of {len(w)} did not earn their place'); r = keep(r, np.flatnonzero(w >= 0))
    r, L = polish(sc, r, steps * 2, test=True); f = full(r); say(f'  done: {len(r["lf"])} tones, with their cost {L + total(sc, r):.4f}'); return f, L + total(sc, r)
def total(sc, r): return sum(cost(q) for q in np.exp(num(r['lf']))) / (sc.n / 2)
if __name__ == '__main__':
    torch.set_num_threads(int(os.environ.get('THREADS', 3))); name = sys.argv[1]; s = int(sys.argv[2]) if len(sys.argv) > 2 else 0; x = np.load(OUT + name + '.npy'); t = time.time(); go = (lambda say: resume(x, load(f'{OUT}{sys.argv[5]}.npz'), *(int(q) for q in sys.argv[3:5]), say=say)) if len(sys.argv) > 5 else (lambda say: fit(x, s, *(int(q) for q in sys.argv[3:5]), say=say)); f, J = go(lambda q: print(f'{name} {time.time() - t:5.0f}s {q}', flush=True)); f['J'] = T(J); save(f, f'{OUT}{name}_s{s}.npz')
