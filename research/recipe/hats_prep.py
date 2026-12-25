"""Hat hits to learn from: one hard hit per hat, as targets for fit.py.   python hats_prep.py   (bp-venv)   -> ../out/recipe/hats/<name>.npy
The hit is the one in the middle of the second loudest layer, so there are harder and softer real ones to compare with. Never SM Drums (private tests only)."""
from toms_sets import *
OUT = os.path.dirname(os.path.abspath(__file__)) + '/../out/recipe/hats/'
PICK = {'closed_dry': ('dp closed', .8), 'closed_rusty': ('rusty closed', .8), 'closed_unruly': ('unruly closed', .8), 'open_dry': ('dp open', 4.), 'open_rusty': ('rusty open', 4.), 'open_unruly': ('unruly open', 4.)}
def down(x, db=60):
    """where the sound is `db` under its loudest, s"""
    e = np.sqrt(np.convolve(x ** 2, np.ones(441) / 441, 'same')); return (np.flatnonzero(e > e.max() * 10 ** (-db / 20))[-1] - LEAD) / SR
if __name__ == '__main__':
    from scipy.signal import butter, sosfilt
    for n, (h, most) in PICK.items():
        H = HATS[h]; L = [level(cut(p, .8)[0]) for p, *_ in H]; o = np.argsort(L)[::-1]; i = o[len(H) // 6]; x, end = cut(H[i][0], most); x = sosfilt(butter(2, 20, 'high', fs=SR, output='sos'), x); s = min(max(.25, down(x)), most, end - .01); m = LEAD + int(s * SR); x = x[:m]; x[-880:] *= np.linspace(1, 0, 880) ** 2; k = .5 / np.abs(x).max(); np.save(OUT + n + '.npy', x * k); np.save(OUT + n + '_gain.npy', k)
        print(f'{n:14s} {os.path.basename(H[i][0])}: {max(L) - L[i]:.1f} dB under the loudest of {len(H)}, {s:.2f} s of sound')
