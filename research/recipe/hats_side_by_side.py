"""The hats in the user's folder next to the samples they were made from, played by the plugin's own engine with the settings they load with.
python hats_side_by_side.py [folder with the drums]   (bp-venv, after Tests/build_drum_test.sh)   -> ../listen/Hats, side by side.html"""
import warnings; warnings.filterwarnings('ignore')
import sys, os, json; import itsample as I, hats_check as C; from toms_sets import HATS, cut; from hats_open import *; from shell import clip, row, B, card, save, wav; from slap import kweight
D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/dev/BlastTracker Drums/Hats'); J = os.path.expanduser('~/dev/Mods/JMIND.IT'); C.SEC = 2.2
def tracker(i, note=None):
    """a sample from the song as the plugin's sample player gives it"""
    v, r, n = I.as_heard(J, i, note); t = np.arange(int(len(v) * SR / r) - 2) * r / SR; return np.r_[np.zeros(LEAD), np.interp(t, np.arange(len(v)), v)]
def old(i): v, r, n = I.as_heard(J, i); return np.r_[np.zeros(LEAD), I.held(v, r)]          # as an old player gives it, every value held: what the drum learned from
OLD = dict(clip=7.5, crunch=50)          # what these two started with until 26 December 2026
def pad(y, s): n = LEAD + int(s * SR); y = np.r_[y, np.zeros(max(0, n - len(y)))][:n].copy(); y[-1500:] *= np.linspace(1, 0, 1500); return y
def start(p): return json.load(open(p)).get('start') or {}
def play(p, S, seeds, **k): return C.live(p, [(float(np.clip(s, 0, 100)), 0, int(q), 15, k) for s, q in zip(S, seeds)])[0]
KITS = {'rusty closed': ('Big Rusty, closed', 'Closed hat, Big Rusty', 80), 'rusty tight': ('Big Rusty, tight', 'Tight hat, Big Rusty', 80), 'rusty open': ('Big Rusty, open', 'Open hat, Big Rusty', 90), 'unruly closed': ('Unruly, closed', 'Closed hat, Unruly', 80), 'unruly tight': ('Unruly, tight', 'Tight hat, Unruly', 80), 'unruly open': ('Unruly, open', 'Open hat, Unruly', 90), 'dp closed': ('Echo-free room, closed', 'Closed hat, Dynamic Percussion', 80), 'dp open': ('Echo-free room, open', 'Open hat, Dynamic Percussion', 90)}
if __name__ == '__main__':
    JM = {}
    for k, i, n, t, s in (('c', 5, 'Closed hat, jmind.it', 'Closed', .5), ('o', 4, 'Open hat, jmind.it', 'Open', 1.)):
        p = f'{D}/{n}.blastdrum'; real = pad(tracker(i), s); on = start(p); JM[k] = (p, real, on, s)
        row('jm', t, B('Real sample', clip(k + ':x', real)), B('BlastTracker now', clip(k + ':y', pad(play(p, [80], [3], **on)[0], s))), B('BlastTracker before', clip(k + ':z', pad(play(p, [80], [3], **OLD)[0], s))), B('Real sample, old player', clip(k + ':h', pad(old(i), s))))
        g = .28 if k == 'c' else .6
        row('jrep', t, B('Real sample', [clip(k + ':x', real)] * 4, g), B('BlastTracker now', [clip(f'{k}:y{q}', pad(play(p, [80], [q], **on)[0], s)) for q in range(10, 14)], g), B('BlastTracker before', [clip(f'{k}:z{q}', pad(play(p, [80], [q], **OLD)[0], s)) for q in range(10, 14)], g))
        row('jsoft', t, *[B(f'{v} %', clip(f'{k}:s{v}', pad(play(p, [v], [20], **on)[0], s), .21 * (v - 80))) for v in (100, 60, 30)], B('Real sample', clip(k + ':x', real)))
    for h, (t, n, at) in KITS.items():
        long = 2.1 if 'open' in h else .75; X = [x for x in (cut(q, long)[0] for q, *_ in HATS[h]) if np.abs(x).max() > 1e-4]; L = np.array([level(x) for x in X]); o = np.argsort(L)[::-1]; i = o[len(o) // 6]; p = f'{D}/{n}.blastdrum'; R = L - L[i]; j = int(np.argmin(np.abs(R - max(R.min(), -14.)))); on = start(p)
        for sec, m, d in (('hard', i, 0.), ('soft', j, R[j])): row(sec, t, B('Real hit', clip(f'{h}:x{m}', pad(X[m], long), d)), B('BlastTracker', clip(f'{h}:y{m}', pad(play(p, [at + d / .21], [5], **on)[0], long), d)))
        print(h, 'soft one', round(float(R[j])), 'dB', on, flush=True)
    # the song's own kick and snare around the two jmind hats
    kick, sn = tracker(1), tracker(2); unit = lambda x: x[LEAD - 90:] / kweight(np.r_[x[LEAD - 90:], np.zeros(20000)]); st = 60 / 112 / 4; N = int(32 * st * SR); V = []
    H = [(a, 'o' if a in (14, 30) else 'c', 0. if a % 4 == 0 else -5.) for a in range(0, 32, 2)] + [(a, 'c', -10.) for a in (7, 23, 27)]; H.sort()
    for w in range(3):
        y = np.zeros(2 * N)
        for a, z in [(a, 1.5 * unit(kick)) for a in (0, 6, 10, 16, 22, 26)] + [(a, 1.25 * unit(sn)) for a in (4, 12, 20, 28)]: k = int(a * st * SR); y[k:k + len(z)] += z
        for q, (a, k, d) in enumerate(H):
            p, real, on, s = JM[k]; z = real * 10 ** (d / 20) if w == 0 else pad(play(p, [80 + d / .21], [100 + q], **(on if w == 1 else OLD))[0], s); ref = real if w == 0 else pad(play(p, [80], [3], **(on if w == 1 else OLD))[0], s)
            z = (.8 if k == 'c' else .9) * z[LEAD - 90:] / kweight(np.r_[ref[LEAD - 90:], np.zeros(20000)]); end = int(((H[q + 1][0] if q + 1 < len(H) else 32) - a) * st * SR) + 200; z = z[:end].copy(); f = min(200, len(z)); z[-f:] *= np.linspace(1, 0, f); k0 = int(a * st * SR); y[k0:k0 + len(z)] += z          # a new hat cuts the last one off, as in the song
        y[:N] += y[N:]; V.append(y[:N])
    V = [V[1], V[0], V[2]]; m = max(np.abs(y).max() for y in V)
    save('Hats, side by side', f'''<h1>Hats, side by side</h1><p class="u">BlastTracker is the drum from your Hats folder, played by the plugin's own engine with the settings it loads with. Start quiet.</p>
<p><label><input type="radio" name="g" value="0" checked> Same loudness, to compare the sound</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. jmind</h2><p>One hit. "Before" is with the old Clipping and Crunch settings. "Real sample" is how the plugin plays the sample itself. "Old player" is the same sample played rougher and brighter, the way the drum learned it.</p>{card('jm')}
<h2>2. jmind, four in a row</h2>{card('jrep')}
<h2>3. jmind, other strengths</h2><p>The strengths are BlastTracker. There is only one real sample, so all but the hard one are its guess.</p>{card('jsoft')}
<h2>4. jmind in a beat</h2><p>With the song's own kick and snare.</p><div class="card"><div class="row"><b>Play</b><button data-l="beat">Beat</button><button id="halt">Stop</button></div><div class="row"><b>Hats</b><button data-w="1" aria-pressed="false">Real sample</button><button data-w="0" aria-pressed="true" class="pick">BlastTracker now</button><button data-w="2" aria-pressed="false">BlastTracker before</button></div><p class="u">Change it while it plays.</p></div>
<h2>5. The other hats, hard hit</h2>{card('hard')}
<h2>6. The other hats, soft hit</h2><p>The closed ones have never heard these.</p>{card('soft')}
''', dict(beat=[wav(y / m * .9) for y in V]))
