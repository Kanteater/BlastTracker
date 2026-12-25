"""ANY recording played like a drum: the recording stays, only a drum's BEHAVIOUR is laid over it. For sounds the kick engine can't rebuild from thump, ring and hiss (explosions, crashes, anything long or rumbling).
python overlay.py <file.wav> <start of the strike in ms>      -> table: level by band against velocity, and how alike two hits are

1. Tone: the same measured rule the kick engine uses (anykick.borrow: level change per band and moment against force, half of it for muffled), applied to the recording as an equaliser that moves with time.
2. Variation from hit to hit: (a) band levels wander as they do on the real drum; (b) in every third of an octave the wave is turned by a random angle, which changes its exact shape but no level and no timing;
   (c) after the strike a share of each band (fresh) is replaced by new noise with the recording's own rise and fall. So the strike stays recognisable, and the rumble never repeats.
Nothing here is read from or tuned to one sound; up (place in the velocity range), much, fresh and turn are the settings."""
import sys, numpy as np, core, noise as nz, anykick as ak
SR = nz.SR; LEAD = int(nz.LEAD * SR); THIRDS = 20. * 2 ** (np.arange(30) / 3)
class Overlay:
    def __init__(o, x, kind='muffled', up=4.2, much=None, fresh=.4, turn=.6):
        """x: mono, 44.1 kHz, strike at sample LEAD. up: dB of force below the hardest hit (80% = 4.2)."""
        b = ak.borrow(kind); much = ak.HOWMUCH.get(kind, 1.) if much is None else much; ref = -17. - up; G = np.unique(np.r_[np.linspace(-38., -16.5, 12) + up, -17.]); o.up, o.fresh, o.turn = up, fresh, turn
        o.eq = ak.Eq(G); o.eq.t = ak.trend(ak.share(ak.change(b, 'M', G - up) - ak.change(b, 'M', ref), much))          # 0 dB everywhere at the recorded velocity
        N = np.where(np.isfinite(b['off'][:, :]), b['off'], 0.); o.var = N - N.mean(0); o.n = len(x); n = o.n; F = np.fft.rfftfreq(n, 1 / SR); f = np.log2(np.maximum(F, 1.) / THIRDS[0]) * 3; o.F = F
        k = np.clip(f, 0, len(THIRDS) - 1); o.W = np.maximum(0, 1 - np.abs(k[None] - np.arange(len(THIRDS))[:, None])); X = np.fft.rfft(x); H = np.zeros((len(THIRDS), n), complex)          # thirds of an octave that add up to the recording
        for i, w in enumerate(o.W): z = np.zeros(n, complex); z[:len(X)] = 2 * X * w; z[0] /= 2; H[i] = np.fft.ifft(z)
        o.H = H.astype(np.complex64); t = np.arange(n) / SR - nz.LEAD; o.env = []; o.mix = []
        for i, c in enumerate(THIRDS):
            s = float(np.clip(1.5 / (.23 * c), .003, .12)); m = max(1, int(s * SR)); e = np.abs(H[i]) ** 2 / 2; c1 = np.cumsum(np.r_[np.zeros(m), e, np.zeros(m)]); e = (c1[2 * m - 1:] - np.r_[0, c1[:-2 * m]])[:n] / (2 * m) if len(c1) >= 2 * m + n - 1 else e          # the band's own rise and fall
            o.env.append(np.sqrt(np.maximum(e, 0)).astype(np.float32)); a = max(.03, 2 * s); o.mix.append((fresh * np.clip((t - a) / a, 0, 1)).astype(np.float32))
    def hit(o, g, rng, vary=1.):
        """g = force as in the kick engine: -17 the hardest, 21 dB down to the softest."""
        n = o.n; y = np.zeros(n)
        if vary:
            Q = np.fft.rfft(rng.standard_normal(n)); d = rng.standard_normal(len(o.var)) @ o.var / np.sqrt(len(o.var)); lev = np.interp(np.log(THIRDS), ak.MID, d)
            for i in range(len(THIRDS)):
                z = np.fft.irfft(Q * o.W[i], n); z /= np.sqrt((z ** 2).mean()) + 1e-12; a = vary * o.turn * rng.standard_normal(); m = np.clip(vary * o.mix[i], 0, 1); y += 10 ** (vary * lev[i] / 20) * (np.sqrt(1 - m) * (o.H[i] * np.exp(1j * a)).real + np.sqrt(m) * o.env[i] * z)
        else: y = o.H.real.sum(0).astype(float)
        return o.eq(y, g + o.up)
def read(file, ms):
    import soundfile as sf
    x, sr = sf.read(file, always_2d=True); assert sr == SR; x = np.r_[np.zeros(LEAD), x.mean(1)][int(ms * SR / 1e3):]; x[:LEAD // 2] *= np.linspace(0, 1, LEAD // 2); return x / np.abs(x).max() * .5
def bands(x, a, b): return np.array([core.db((core.bp(x, SR, lo, hi, 3)[LEAD + int(a * SR):LEAD + int(b * SR)] ** 2).mean() + 1e-14) for lo, hi in ak.ALLB])
if __name__ == '__main__':
    x = read(sys.argv[1], float(sys.argv[2])); o = Overlay(x); f = lambda q: ' '.join(f'{z:4.0f}' for z in q); print('bands from', ' '.join(str(b[0]) for b in ak.ALLB)); P = ((0, .03), (.03, .2), (.3, 1.5), (2, 3.5)); ref = [bands(x, *p) for p in P]
    y = o.hit(-17 - o.up, None, 0.); print(f'no variation, own velocity: differs from the recording by {core.db(((y - x) ** 2).sum() / (x ** 2).sum()):.0f} dB')
    for pc in (100, 80, 60, 40, 20):
        Y = [o.hit(-17 - .21 * (100 - pc), np.random.default_rng(j)) for j in range(3)]; al = lambda a, b: (a * b).sum() / np.sqrt((a ** 2).sum() * (b ** 2).sum()); cut = lambda q, a, b: q[LEAD + int(a * SR):LEAD + int(b * SR)]
        print(f'{pc:3d}% peak {20 * np.log10(np.abs(Y[0]).max() / np.abs(x).max()):5.1f} dB | two hits alike: strike (30 ms) {100 * al(cut(Y[0], 0, .03), cut(Y[1], 0, .03)):.0f}%, after (0.3-1.5 s) {100 * al(cut(Y[0], .3, 1.5), cut(Y[1], .3, 1.5)):.0f}%'); [print(f'     {a:.2f}-{b:.2f} s against the recording ' + f(np.mean([bands(q, a, b) for q in Y], 0) - r)) for (a, b), r in zip(P, ref)]
