"""Cymbals from one real hit each, played by the plugin's own engine.   (bp-venv, after Tests/build_drum_test.sh)
python cymbals.py make <name> ... -> $TMPDIR/cymbals/<name>.blastdrum, _play.npz    python cymbals.py page -> ../listen/First cymbals.html"""
import warnings; warnings.filterwarnings('ignore')
import sys, os, glob, re, json, numpy as np; import hats_check as C, hats_make, hats_open as O; from toms_sets import dp, vl, cut; from bands import SR, LEAD, level, table
T = os.environ.get('TMPDIR', '/tmp') + '/cymbals/'; os.makedirs(T, exist_ok=True); R = 'BigRustyDrums/Samples/'; P = (100, 70, 40, 15); SEC = 5.
def one(prefix): L = [(int(re.search(r'vl(\d+)', p).group(1)), p) for p in sorted(glob.glob(f'{os.path.expanduser("~/dev/PluginMakin2/DrumKits")}/{R}{prefix}*.flac', recursive=True))]; return [(p, l, 1) for l, p in L]
def group(g, k): return [q for q in dp('CYM/' + g) if os.path.basename(q[0]).startswith(k)] if k else dp('CYM/' + g)
SETS = json.load(open(T + 'sets.json')) if os.path.exists(T + 'sets.json') else {}
def real(n):
    X = [cut(p, SEC)[0] for p in SETS[n]]; L = np.array([level(x) for x in X]); o = np.argsort(L)[::-1]; i = o[len(o) // 6]; return X, L, i
if __name__ == '__main__' and sys.argv[1] == 'make':
    for n in sys.argv[2:]:
        X, L, i = real(n); x = X[i][:LEAD + 4 * SR]; r = O.learn(x / np.abs(x).max() * .5); p = hats_make.write(r, n, T, 90.); C.SEC = SEC; J = [(q, 0, 10 * q + j, 15, {}) for q in P for j in range(2)] + [(90, 0, 1, 15, {})]; Y, say = C.live(p, J); np.savez(T + n + '_play.npz', **{f'{q}|{j}': y for (q, _, s, *_), y, j in zip(J, Y, [k % 2 for k in range(len(J))])})
        A = table(x) - level(x); B = table(Y[-1][:len(x)]) - level(Y[-1]); k = A > A.max() - 45; print(f'{n}: {np.abs(A - B)[k].mean():.1f} dB off; real levels', np.round(np.sort(L - L[i])[::-1][[0, len(L) // 2, -1]]), '; ' + say.split('; ')[-1], flush=True)
if __name__ == '__main__' and sys.argv[1] == 'page':
    import shell as W; from shell import clip, row, B, card, save, wav; from slap import kweight
    NAME = dict(crash='Crash, 17 inch', sizzle='Crash with sizzle, 17 inch', crash2='Crash, second kit', china='China, 18 inch', china2='China, second kit', splash='Splash', ride='Ride, 22 inch', bell='Ride bell'); dB = lambda p: .21 * (p - 100); Y = {n: np.load(T + n + '_play.npz') for n in NAME}; X = {}
    def fade(y, sec): y = y[:LEAD + int(sec * SR)].copy(); m = min(len(y), int(.4 * SR)); y[-m:] *= np.linspace(1, 0, m) ** 1.5; return y
    for n in NAME:
        Z, L, i = real(n); X[n] = {p: Z[int(np.argmin(np.abs(L - L[i] - .21 * (p - 90))))] for p in (*P, 90)}; X[n]['own'] = Z[i]
        row('one', NAME[n], B('Real', clip(n + ':x', Z[i], 0)), B('From scratch', clip(n + ':y', Y[n]['90|0'], 0)))
        row('run', NAME[n], *[B(t, [clip(f'{n}:{v}:{p}', fade(f(p), 1.5), dB(p)) for p in P], 1.2) for v, t, f in (('y', 'From scratch', lambda p: Y[n][f'{p}|0']), ('x', 'Real', lambda p: X[n][p]), ('v', 'Recording, volume only', lambda p: Z[i]))])
        t = lambda y: table(y[:LEAD + 3 * SR]) - level(y); d = lambda a, b: np.abs(a - b)[t(X[n]['own']) > t(X[n]['own']).max() - 45].mean(); print(f'{NAME[n]}: off from the real one at 40 % {d(t(Y[n]["40|0"]), t(X[n][40])):.1f} (recording, volume only {d(t(Z[i]), t(X[n][40])):.1f}), at 15 % {d(t(Y[n]["15|0"]), t(X[n][15])):.1f} ({d(t(Z[i]), t(X[n][15])):.1f}); 8-16 kHz at 15 % against the hard one, first .1 s: real {(t(X[n][15]) - t(Z[i]))[-1, :6].mean():+.0f}, ours {(t(Y[n]["15|0"]) - t(Y[n]["90|0"]))[-1, :6].mean():+.0f} dB')
    kick, sn = np.load(W.OUT + 'groove.npy'), np.load(W.OUT + 'snare.npy'); unit = lambda x: x[LEAD - 90:] / kweight(np.r_[x[LEAD - 90:], np.zeros(20000)]); LO = {}
    def mix(step, steps, hits, get):
        N = int(steps * step * SR); y = np.zeros(N)
        for s, w, g in [(s, unit(kick), 1.6 * g) for s, g in hits['kick']] + [(s, unit(sn), 1.4 * g) for s, g in hits['snare']] + [(s, unit(get(n, p, j)), .6 * a * 10 ** (dB(p) / 20)) for j, (s, n, p, a) in enumerate(hits['cym'])]: k = int(s * step * SR); np.add.at(y, np.arange(k, k + len(w)) % N, g * w)
        return y
    rock = dict(kick=[(0, 1), (6, .7), (8, .9), (16, 1), (22, .7), (24, .9), (27, .6)], snare=[(4, 1), (12, 1), (20, 1), (28, 1)], cym=[(0, 'crash', 100, 1.3)] + [(s, 'ride', 70 if s % 4 == 0 else 40, 1) for s in range(4, 32, 2)] + [(30, 'splash', 70, .9)])
    metal = dict(kick=[(s, .9) for s in range(32)], snare=[(8, 1.2), (24, 1.2)], cym=[(s, 'china', 100 if s % 8 == 0 else 70, 1) for s in range(0, 24, 4)] + [(24, 'sizzle', 100, 1.2), (28, 'sizzle', 70, 1)])
    for q, st, h in (('rock', 60 / 100 / 4, rock), ('metal', 60 / 180 / 4, metal)):
        a = [mix(st, 32, h, lambda n, p, j: Y[n][f'{p}|{j % 2}']), mix(st, 32, h, lambda n, p, j: X[n][p])]; m = max(np.abs(v).max() for v in a); LO[q] = [wav(v / m * .9) for v in a]
    save('First cymbals', f'''<h1>First cymbals</h1><p class="u">BlastTracker. Use headphones, and start quiet: cymbals are loud and sharp.</p>
<p>"From scratch" is the plugin's engine: no recording plays. Each cymbal was worked out from <b>one</b> real hit, by the same steps as the open hats.</p>
<p><label><input type="radio" name="g" value="0"> Same loudness</label><label><input type="radio" name="g" value="1" checked> Natural loudness</label></p>
<h2>1. One hard hit, ringing out</h2>{card('one')}
<h2>2. In a beat</h2><div class="card"><div class="row"><b>Play</b><button data-l="rock">Crash and ride</button><button data-l="metal">China, double kick</button></div><div class="row"><b>Cymbals</b><button data-w="0" aria-pressed="true" class="pick">From scratch</button><button data-w="1" aria-pressed="false">Real</button><button id="halt">Stop</button></div><p class="u">Change it while it plays. The kick and snare are the same recordings in both.</p></div>
<h2>3. Hard to soft</h2><p>100, 70, 40 and 15%.</p>{card('run')}
''', LO)
