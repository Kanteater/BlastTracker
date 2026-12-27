"""Drag and drop: one recording in, a playable snare out. No numbers per drum, nobody helps.   python drop.py <file.wav|flac, or song.it:sample number, or song.it:number@C-5> <name> [how hard the hit is, %; 80]   (bp-venv; about 2 - 5 minutes)
1 load: mono, 44.1 kHz, starts at the strike, ends where the sound has fallen 60 dB for good, after .8 s at the latest (it rings on by itself). make.py, which the plugin runs, gives long snares up to 5 s.   2 fit: three starts side by side, the best one stays (fit.py, best.py). If it found less than 80 % of the low end as a wave, three more. A sample that stops while it still sounds is fitted only up to there and rings out by itself.   3 the wires are read from the recording (wires.py).
4 click: the strike is made as sharp as in this one recording (tick.py); clipped tops and an old sampler's rate are read from the file and put on after the fit, like pedals (behave.finished).   5 what one hit can't show (how the drum changes with force, how hits differ) = the typical snare below, the same for every sound.
-> ../out/recipe/drop/<name>.npz (recipe), .npy (what it learned from), <name>_extra.npz (click)
Polishing by ear afterwards:   python drop.py set <name> gate=end release=.24   -> <name>_set.json; open_() plays the snare with it from then on. "set <name>" alone: as fitted"""
import sys, os, re, json, subprocess, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../out/recipe/drop/'
# the average of the six measured kits, rounded: how much the wires choke the ring on soft hits, how much the loudest hits crack instead of hiss. slide 0 and amount 1: only one drum of six asked for anything else
TYPICAL = dict(choke=.4, loud=.5, slide=0., amount=1.); LEAD = 441; SR = 44100
def cut(p, down=60., most=.8):
    import soundfile as sf; from math import gcd; from scipy.signal import resample_poly, butter, sosfilt
    fin = {}; m = re.match(r'(.*\.it):(\d+)(?:@(.+))?$', p, re.I)
    if m: import itsample; v, rate, note = itsample.as_heard(m.group(1), int(m.group(2)), m.group(3)); x, sr = itsample.smooth(v, rate), SR; fin.update(rate=rate, bits=8.); print(f'sample {m.group(2)} played as {itsample.NOTE(note)}: {rate:.0f} values a second')
    else: x, sr = sf.read(p, always_2d=True); x = v = x.mean(1)
    g = gcd(sr, SR); x = resample_poly(x, SR // g, sr // g) if sr != SR else x; x = sosfilt(butter(2, 20, 'high', fs=SR, output='sos'), x); i = max(0, int(np.argmax(np.abs(x) > .05 * np.abs(x).max())) - 22); x = np.r_[np.zeros(LEAD), x][i:]; x[:LEAD // 2] *= np.linspace(0, 1, LEAD // 2)
    pin = np.abs(v) > .985 * np.abs(v).max(); pin[1:-1] &= pin[:-2] | pin[2:]; end = 20 * np.log10(np.abs(x[-int(.015 * SR):]).max() / np.abs(x).max() + 1e-9)          # flat tops: neighbours both at the ceiling
    if m or pin.mean() > .03: fin.update(top=.5, share=pin.mean())
    if end > -45 and len(x) < LEAD + most * SR: return x[:len(x) - 132] / np.abs(x).max() * .5, fin, True          # cut off while it still sounds: the sudden stop isn't part of the drum
    e = np.sqrt(np.convolve(x ** 2, np.ones(441) / 441, 'same')); n = min(int(np.flatnonzero(e > e.max() * 10 ** (-down / 20))[-1]) + 441, LEAD + int(most * SR)); whole = n < len(x) - 400; n = max(n, LEAD + int(.25 * SR)); x = np.r_[x, np.zeros(max(0, n - len(x)))][:n]; m = min(880, n // 8)
    if whole: x[-m:] *= np.linspace(1, 0, m) ** 2
    return x / np.abs(x).max() * .5, fin, False
def finish(name, at):
    """steps 3 and 4, in modifier-venv"""
    from behave import hit, load, torch; import wires as W, tick as K
    torch.set_num_threads(1); r = load(OUT + name + '.npz'); x = np.load(OUT + name + '.npy'); w = W.read(r, x, at); m, c, up, low = K.tune(K.read(r, x, w), [x], lambda c: [hit(r, 'snare', 0., int(100 * at) + 50 + i, stretch=1., w=w, at=at, click=c, **TYPICAL) for i in range(6)]); np.savez(OUT + name + '_extra.npz', at=c['at'], db=c['db'], bed=c['bed'], hard=at)
    print(f'{name}: {len(r["lf"])} tones, wires after {1e3 * w["on"]:.0f} ms, main note {w["f0"]:.0f} Hz, click at {1e3 * c["at"]:.1f} ms; click still off by (four octaves, dB)', np.round(up, 1))
DRIVE = 1.5          # dB into the ceiling, as on the tracker kicks
KNOBS = ('wires', 'loose', 'gate', 'release', 'rattle', 'choke', 'loud', 'slide', 'amount')          # what can be set by ear, as behave.hit() names it
CUT = dict(gate='end', release=.24)          # where a sample that stops while it still sounds starts from, until the user sets something else (their setting for Znare)
def ends(name): return (len(np.load(OUT + name + '.npy')) - LEAD) / SR
def mine(name):
    """what the user set by ear. gate=end closes the wires where the recording stops, so it moves along when the same sample is played lower (longer) or higher (shorter)"""
    f = OUT + name + '_set.json'; g = OUT + name + '_fin.npz'; v = json.load(open(f)) if os.path.exists(f) else dict(CUT) if os.path.exists(g) and np.load(g)['stops'] else {}; return dict(v, gate=ends(name)) if v.get('gate') == 'end' else v
def open_(name, pedals=False, polish=True):
    """a dropped snare, ready to play: hit(r, 'snare', dB, seed, **kw). pedals: with the clipping and crunch that were read from the file. polish: with what the user set by ear"""
    from behave import load, handles, T, FIN; import wires as W
    r = r0 = load(OUT + name + '.npz'); f = dict(np.load(OUT + name + '_fin.npz')) if os.path.exists(OUT + name + '_fin.npz') else {}; own = {q: T(float(f[q])) for q in FIN if q in f} if pedals else {}; long = f.get('stops', False) and (r['n'] - LEAD) / SR < .8
    if long or own: r = handles(dict(r, **own), sec=.8 if long else (r['n'] - LEAD + .5) / SR, drive=DRIVE if own else 0.)
    X = np.load(OUT + name + '_extra.npz'); at = float(X['hard']); return r, at, dict(dict(TYPICAL, stretch=1., at=at, w=W.read(r0, np.load(OUT + name + '.npy'), at), click=dict(at=float(X['at']), db=X['db'], bed=X['bed'])), **(mine(name) if polish else {}))
if __name__ == '__main__':
    if sys.argv[1] == 'set': v = {k: q if (k, q) == ('gate', 'end') else float(q) for k, q in (a.split('=') for a in sys.argv[3:])}; assert os.path.exists(OUT + sys.argv[2] + '.npz') and set(v) <= set(KNOBS), f'no such snare, or not one of {KNOBS}'; json.dump(v, open(OUT + sys.argv[2] + '_set.json', 'w')); print(sys.argv[2], v or 'as fitted'); sys.exit()
    if sys.argv[1] == 'finish': finish(sys.argv[2], float(sys.argv[3])); sys.exit()
    if sys.argv[1] == 'choose hat': from best import pick; pick('drop/' + sys.argv[2], [int(v) for v in sys.argv[3:]], 0.); sys.exit()
    if sys.argv[1] == 'choose tom': from best import pick; w = pick('drop/' + sys.argv[2], [int(v) for v in sys.argv[3:]]); sys.exit(0 if w >= .95 else 4 if w >= .8 else 3)          # a tom is nearly all low end: worth three more starts, but no complaint
    if sys.argv[1] == 'choose': from best import pick; sys.exit(0 if pick('drop/' + sys.argv[2], [int(v) for v in sys.argv[3:]]) >= .8 else 3)
    p, name = sys.argv[1:3]; at = float(sys.argv[3]) if len(sys.argv) > 3 else 80.; t = time.time(); os.makedirs(OUT, exist_ok=True); x, fin, stops = cut(p); np.save(OUT + name + '.npy', x); np.savez(OUT + name + '_fin.npz', stops=stops, **fin); print(name, 'stops while it still sounds' if stops else 'rings out', '| clipping and crunch read from the file:', {k: round(float(v), 3) for k, v in fin.items()} or 'none', flush=True); q = 'drop/' + name; PY = os.path.expanduser('~/dev/modifier-venv/bin/python'); env = dict(os.environ, OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1', OMP_NUM_THREADS='1', THREADS='1', KMP_WARNINGS='0', PYTHONWARNINGS='ignore'); run = lambda *a, **k: subprocess.Popen([PY, *map(str, a)], cwd=HERE, env=env, **k)
    show = lambda o: print('\n'.join(l for l in o.split('\n') if l and 'OMP' not in l), flush=True)
    for starts in ((0, 1, 2), (0, 1, 2, 3, 4, 5)):
        new = [s for s in starts if s >= len(starts) - 3]
        for s in new:
            if os.path.exists(f'{OUT}{name}_s{s}.npz'): os.remove(f'{OUT}{name}_s{s}.npz')          # so a crash can never pass off an old recipe as a new one
        J = [run('fit.py', q, s, 5, 60, stdout=open(f'{OUT}{name}_s{s}.log', 'w'), stderr=subprocess.STDOUT) for s in new]
        if any([j.wait() for j in J]): sys.exit(f'{name}: a fit failed, see {OUT}{name}_s*.log')
        j = run('drop.py', 'choose', name, *starts, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); show(j.communicate()[0])
        if j.returncode == 0: break
        if j.returncode != 3: sys.exit(1)
        print(f'{name}: the low end is not right yet' + (', trying three more' if len(starts) == 3 else ': listen closely, this one may need another sample'), flush=True)
    j = run('drop.py', 'finish', name, at, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); show(j.communicate()[0])
    if j.returncode: sys.exit(1)
    print(f'{name}: {(len(x) - LEAD) / SR:.2f} s of sound, done in {time.time() - t:.0f} s')
