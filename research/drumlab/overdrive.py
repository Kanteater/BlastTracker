"""For samples that were recorded too hot (flat tops): the thump as a CLEAN bending kick pushed into a hard clipper. Softer hits then clip less by themselves.
python overdrive.py <recording set> <thump file to start from> <out> [tones] [drive to start with]   -> ../out/kicks/thump_<out>.pkl   (one-hit thump files with a bend that has its own fall time)"""
import sys, pickle, time, numpy as np, core, kicks, noise as nz, engine as E, onepatch
from scipy.optimize import least_squares
from scipy.signal import resample_poly, butter, sosfiltfilt
sys.modules['__main__'].Line = onepatch.Line; SR = 44100; R = 8820; N = int(.32 * R); BAND = butter(2, [25, 1100], 'bandpass', fs=R, output='sos'); LOW = butter(3, 1300, fs=R, output='sos')
def run(q, K, m, top):
    """q = start ms, contact ms, log bend, log fall, log pitches, log fades, cos sizes, sin sizes, two push sizes."""
    F, D = E.pulse(N, R, nz.LEAD + q[0] / 1e3, q[1] / 1e3); a = 10 ** (-17 / 20); Z, _ = E.body(F, R, np.exp(q[4:4 + K]), np.exp(q[4 + K:4 + 2 * K]), a, np.exp(q[2]), m, 2, np.ones(K), np.exp(q[3])); F, D = [sosfiltfilt(LOW, v) for v in (F, D)]; A = a * np.concatenate([Z.real, Z.imag, [F / 300, D / 3e5]]); return np.clip(q[4 + 2 * K:] @ A, -top, top)
if __name__ == '__main__':
    t = time.time(); name, src, out = sys.argv[1:4]; K = int(sys.argv[4]) if len(sys.argv) > 4 else 4; push = float(sys.argv[5]) if len(sys.argv) > 5 else 2.; x = nz.real((1,), name)[0]['x']; top = float(np.sort(np.abs(x))[-200:].mean()); y = sosfiltfilt(BAND, resample_poly(x, 1, SR // R)[:N]); s, H = pickle.load(open(f'{kicks.OUT}/thump_{src}.pkl', 'rb')); p = H[0]['p']; k0 = len(s.f); o = np.argsort(-np.hypot(s.c[0][:k0], s.c[0][k0:2 * k0]) / s.d)[:K]; c = s.c[0]
    # f0 = resting pitch of the thump, as thump.py found it
    f0 = s.f[0]; f = np.r_[s.f[o], f0 * np.arange(2, 2 + K)][:K]; d = np.r_[s.d[o], np.full(K, 30.)][:K]; cc = np.r_[c[:k0][o], np.zeros(K)][:K]; cs = np.r_[c[k0:2 * k0][o], np.zeros(K)][:K]; i = np.argmin(np.abs(f - f0)); f[[0, i]], d[[0, i]], cc[[0, i]], cs[[0, i]] = f[[i, 0]], d[[i, 0]], cc[[i, 0]], cs[[i, 0]]
    q0 = np.r_[p[0], p[1], np.log(s.B), np.log(s.fall), np.log(f), np.log(np.maximum(d, 12)), push * cc, push * cs, push * c[2 * k0:]]; W = lambda z: np.diff(z, prepend=0) * R / (2 * np.pi * 150) + z; e = np.linalg.norm(W(y)); z = np.abs(q0[4 + 2 * K:]).max() * .2 + 1e-9
    lo = np.r_[-6, 3, 0, 2, np.full(K, 3.), np.full(K, 1.), np.full(2 * K + 2, -np.inf)]; hi = np.r_[8, 20, 8, 6.5, np.full(K, 6.9), np.full(K, 6.5), np.full(2 * K + 2, np.inf)]
    r = least_squares(lambda q: W(sosfiltfilt(BAND, run(q, K, s.m, top)) - y) / e, np.clip(q0, lo + 1e-6, hi - 1e-6), x_scale=np.r_[.2, 1, .3, .2, np.full(K, .03), np.full(K, .3), np.full(2 * K + 2, z)], diff_step=1e-4, bounds=(lo, hi), max_nfev=150, loss='linear'); q = r.x
    s.f, s.d, s.sh = np.exp(q[4:4 + K]), np.exp(q[4 + K:4 + 2 * K]), np.ones(K); s.B, s.fall = np.exp(q[2]), np.exp(q[3]); s.c = np.array([q[4 + 2 * K:], 0 * q[4 + 2 * K:]]); s.clip = top; s.lp = 900.; H[0]['p'] = np.array([q[0], q[1], -17.]); H[0].pop('A', None); pickle.dump((s, H), open(f'{kicks.OUT}/thump_{out}.pkl', 'wb'))
    print(f'{K} tones, drive start {push}: left over {200 * r.cost:.1f}% | bend {s.B:.0f} fall {s.fall:.0f}/s, contact {q[1]:.1f} ms, start {q[0]:.1f} ms, clips at {top:.3f} | ' + ' '.join(f'{a:.0f}/{8.686 * b:.0f}' for a, b in zip(s.f, s.d)) + f' ({time.time() - t:.0f}s)')
