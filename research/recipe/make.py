"""One sample in, a drum for the plugin out. The plugin runs this in the background (Source/DrumMaker.h).   (bp-venv; the fitting itself runs in modifier-venv)
python make.py <sample> <behaviour> <how hard the hit is, %> <name of the drum> <folder for the drum> <job folder> [<a soft hit of the same thing> <how hard that is, %>]
sample: a sound file, or file.it:3 for sample 3 of a tracker song
behaviour: 'muffled kick', 'open kick', 'snare' or 'even snare' (measure.py), 'tom' (behave.py; made like a kick), 'closed hat' (behave.py; also made like a kick, but nobody minds its low end), or 'open hat', which goes another way: hundreds of steady notes instead of tones (hats_open.py, hats_make.py), in about 15 seconds. Everything else is worked out from the sample, the same way for every sound:
snares go the way of drop.py (three starts, wires, click), kicks the way of single.py and fits.sh (three starts). Sounds that live longer than .8 s are fitted for as long as they last, 5 s at most (a tom 1.2 s: after that it only fades evenly, which it goes on doing by itself, and fitting three seconds of it takes 25 minutes); for such a snare the fitter also has to find its loud, short tones next to the quiet, slow ones of its tail (LONG in fit.py).
Tells how it's going in <job folder>/status.json: progress 0 - 1, text, seconds left, and at the end 'done' (the file) or 'error'. Stops when <job folder>/cancel appears or the program that started it is gone.
Its work stays in ../out/recipe/made/ (never in git): <id>.npy (what it learned from), <id>.npz (recipe)."""
import sys, os, re, json, time, subprocess, signal, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../out/recipe/made/'; PY = os.path.expanduser('~/dev/modifier-venv/bin/python')
STEPS = {'start': .02, 'pass 0': .06, 'pass 1': .11, 'pass 2': .21, 'pass 3': .34, 'pass 4': .55, 'done': 1.}          # how much of a fit is behind it at each line of its log
AWAY = ['/usr/sbin/taskpolicy', '-c', 'utility']          # tells macOS to keep this work out of the way of anything that matters more, such as REAPER's audio
try: AWAY = AWAY if subprocess.run(AWAY + ['/usr/bin/true'], capture_output=True).returncode == 0 else []
except OSError: AWAY = []
class Stop(Exception): pass
class Fail(Exception): pass
class Job:
    def __init__(o, folder): o.folder = folder; o.t = time.time(); o.kids = []; o.parent = os.getppid(); o.p = 0.; o.text = ''; o.left = None
    def tell(o, p=None, text=None, **k):
        o.p = max(o.p, p or 0.); o.text = text or o.text; e = time.time() - o.t
        if o.p > .12: left = e / o.p * (1 - o.p); o.left = left if o.left is None else .8 * o.left + .2 * left          # a slowly moving guess, so that it doesn't jump about
        f = o.folder + '/status.json'; json.dump(dict(progress=round(o.p, 3), text=o.text, left=None if o.left is None else round(o.left), seconds=round(e), **k), open(f + '.new', 'w')); os.replace(f + '.new', f)
    def run(o, *a, log):
        while sum(p.poll() is None for p in o.kids) >= int(os.environ.get('BLASTTRACKER_AT_ONCE') or 99):          # a limit for when the computer is busy with other things; normally none, and all three starts run side by side
            if os.path.exists(o.folder + '/cancel') or os.getppid() != o.parent: raise Stop
            time.sleep(.25)
        p = subprocess.Popen([*AWAY, PY, *map(str, a)], cwd=HERE, env=ENV, stdout=open(log, 'w'), stderr=subprocess.STDOUT, start_new_session=True); o.kids.append(p); return p
    def wait(o, ps, watch=lambda: None):
        while any(p.poll() is None for p in ps):
            if os.path.exists(o.folder + '/cancel') or os.getppid() != o.parent: raise Stop
            watch(); time.sleep(.25)
    def clean(o):
        for p in o.kids:
            if p.poll() is None:
                try: os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError: pass
        for p in o.kids: p.wait()
ENV = dict(os.environ, OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1', OMP_NUM_THREADS='1', THREADS='1', KMP_WARNINGS='0', PYTHONWARNINGS='ignore')
def last(log): return next((l.strip() for l in reversed(open(log).read().split('\n')) if l.strip() and 'OMP' not in l), 'no message')
class Fit:
    """how far one fit is, from its log. Between two lines it creeps towards the next one, slower and slower, at the pace of the fit so far, so a long wait doesn't look stuck"""
    def __init__(o, log): o.log = log; o.t0 = o.t = time.time(); o.at = 0.
    def __call__(o):
        s = open(o.log).read(); now = max([v for k, v in STEPS.items() if k in s] or [0.])
        if now > o.at: o.at = now; o.t = time.time()
        step = min([v for v in STEPS.values() if v > o.at] or [o.at]) - o.at; whole = (o.t - o.t0) / o.at if o.at > .05 else 150.; return o.at + .9 * step * (1 - np.exp(-(time.time() - o.t) / max(1., whole * step)))
def length(p):
    """how much of a sound to learn from, s: .8 if it has died away by then, else all of it, 5 s at most"""
    import soundfile as sf; x, sr = sf.read(p, always_2d=True); x = x.mean(1); x = x[int(np.argmax(np.abs(x) > .05 * np.abs(x).max())):]; w = int(.05 * sr); e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same')); return .8 if len(x) < .8 * sr or e[int(.8 * sr):].max() < e.max() * 10 ** (-30 / 20) else 5.
def free(folder, label):
    file = os.path.join(folder, label + '.blastdrum'); k = 2
    while os.path.exists(file): file = os.path.join(folder, f'{label} {k}.blastdrum'); k += 1          # never over one that's there
    return file, os.path.basename(file)[:-len('.blastdrum')]
def look(o, sample, copy, what='This sample'):
    """what to look at: the file, or for a sample of a tracker song (file.it:3) that sample the way the song plays it. Complains if there's nothing to learn from"""
    import soundfile as sf; heard = sample
    try:
        if (t := re.match(r'(.*\.it):(\d+)$', sample, re.I)): import itsample; v, rate, _ = itsample.as_heard(t[1], int(t[2])); heard = o.folder + '/' + copy; sf.write(heard, itsample.smooth(v, rate), 44100, 'FLOAT')
        info = sf.info(heard); quiet = np.abs(sf.read(heard, always_2d=True)[0]).max() < 1e-4
    except Exception: raise Fail(('This' if what == 'This sample' else 'The soft') + " file can't be read as audio")
    if quiet: raise Fail(what + ' is silent')
    if info.duration < .02: raise Fail(what + ' is too short, there is nothing to learn from')
    return heard, info
def make_hat(o, sample, at, label, folder, soft=None, soft_at=20.):
    """an open hat, or a cymbal: what to do with the sample is the same as for the others, up to the fit. soft: a soft hit of it as well"""
    from drop import cut; import hats_open, hats_two, hats_make; x, fin, stops = cut(sample, most=4.); o.tell(.1, 'Finding its notes')
    if soft: look(o, soft, 'heard_soft.wav', 'The soft sample'); y = cut(soft, most=4.)[0]
    def tell():
        o.tell(o.p + .3, 'Finding the notes of the soft hit' if o.p < .3 else 'Putting the two together')
        if os.path.exists(o.folder + '/cancel'): raise Stop
    try: r = hats_two.two(x, y, tell=tell) if soft else hats_open.learn(x, stops=bool(stops))
    except ValueError: raise Fail('Nothing rings in ' + ('one of these samples' if soft else 'this sample. Try it as another kind of drum'))
    if os.path.exists(o.folder + '/cancel'): raise Stop
    i = re.sub(r'\W+', '_', label)[:40] + time.strftime('_%m%d_%H%M%S'); os.makedirs(OUT, exist_ok=True); np.save(OUT + i + '.npy', x); np.savez(OUT + i + '.npz', **r)
    if soft: np.save(OUT + i + '_soft.npy', y)
    o.tell(.8, 'Writing the drum'); file, name = free(folder, label); hats_make.write(r, name, folder, at, fin, soft_at); note = ['cut off while it still sounds'] * bool(stops) + ['clipping found and learned with the sound'] * ('top' in fin) + ['the two samples have little in common, listen closely'] * bool(soft and r['both'] < .25 * len(r['N']))
    o.tell(1., 'Done', done=file, note=', '.join(note)); print(file, f'{time.time() - o.t:.0f} s', note)
def make(o, sample, kind, at, label, folder, *soft):
    from drop import cut
    snare = 'snare' in kind; hat = kind == 'closed hat'; o.tell(.01, 'Reading the sample'); heard, info = look(o, sample, 'heard.wav')
    if kind == 'open hat': return make_hat(o, sample, at, label, folder, *soft)
    most = min(length(heard), 1.2 if kind == 'tom' else 5.); x, fin, stops = cut(sample, most=most); i = re.sub(r'\W+', '_', label)[:40] + time.strftime('_%m%d_%H%M%S'); os.makedirs(OUT, exist_ok=True); np.save(OUT + i + '.npy', x)
    if fin or snare: np.savez(OUT + i + '_fin.npz', stops=stops, **fin)
    if snare and most > .8: ENV['LONG_SNARE'] = '1'
    if kind == 'tom': ENV['RINGS'] = '1'
    end = .84 if snare else .9; q = '../made/' + i; bad = False
    for starts in ((0, 1, 2), (0, 1, 2, 3, 4, 5)):          # the second round only if the low end isn't right yet
        new = starts[-3:]; logs = [f'{OUT}{i}_s{s}.log' for s in new]; lo, hi = (.02, end) if len(starts) == 3 else (o.p, o.p + .8 * (end + .06 - o.p)); text = 'Learning the sound' if len(starts) == 3 else 'Trying again: the low end is not right yet'
        ps = [o.run('fit.py', 'made/' + i, s, 5, 60, log=l) for s, l in zip(new, logs)]; far = [Fit(l) for l in logs]; o.wait(ps, lambda: o.tell(lo + (hi - lo) * float(np.mean([f() for f in far])), text))
        for p, l in zip(ps, logs):
            if p.returncode: raise Fail('The fit failed: ' + last(l)[:200])
        l = f'{OUT}{i}_choose.log'; p = o.run('drop.py', 'choose hat' if hat else 'choose tom' if kind == 'tom' else 'choose', q, *starts, log=l); o.wait([p])
        if p.returncode not in (0, 3, 4): raise Fail('Choosing the best fit failed: ' + last(l)[:200])
        bad = p.returncode == 3
        if p.returncode == 0: break
    if snare:
        o.tell(end, 'Finding the wires and the click'); l = f'{OUT}{i}_finish.log'; p = o.run('drop.py', 'finish', q, at, log=l); o.wait([p], lambda: o.tell(min(.93, o.p + .004)))
        if p.returncode: raise Fail('Finding the wires failed: ' + last(l)[:200])
    o.tell(.93, 'Writing the drum'); file, name = free(folder, label); l = f'{OUT}{i}_export.log'; p = o.run('make.py', 'write', q if snare else 'made/' + i, name, folder, kind, at, log=l); o.wait([p], lambda: o.tell(min(.99, o.p + .003)))
    if p.returncode or not os.path.exists(file): raise Fail('Writing the drum failed: ' + last(l)[:200])
    note = [f'cut off while it still sounds'] * bool(stops) + ['clipping found and learned with the sound'] * ('top' in fin) + ['the low end is not quite right, listen closely'] * bad
    o.tell(1., 'Done', done=file, note=', '.join(note)); print(file, f'{time.time() - o.t:.0f} s', note)
if __name__ == '__main__':
    if sys.argv[1] == 'write':
        from export import export, torch; torch.set_num_threads(1); _, _, n, name, folder, kind, at = sys.argv; export(n, name, folder, kind, float(at)); sys.exit()
    try: os.nice(10)          # REAPER's audio always goes first
    except OSError: pass
    sample, kind, at, label, folder, job, *soft = sys.argv[1:]; soft = [soft[0], float(soft[1])] if len(soft) == 2 else []; os.makedirs(job, exist_ok=True); o = Job(job)
    try: make(o, sample, kind, float(at), label, folder, *soft)
    except Stop: o.tell(text='Stopped', stopped=True); print('stopped')
    except Fail as e: o.tell(text='Failed', error=str(e)); print('failed:', e); sys.exit(1)
    except Exception as e: import traceback; traceback.print_exc(); o.tell(text='Failed', error=f'Something went wrong: {e}'); sys.exit(1)
    finally: o.clean()
