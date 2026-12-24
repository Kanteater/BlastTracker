"""Listening page for one sound.   python solo_page.py <name> "<title>" ["<what the recording is, HTML>"] [old copy, a file any_<..>.pkl of the old kick engine]   (bp-venv, after solo.py)   -> ../listen/<title>.html"""
from shell import *
name, title = sys.argv[1:3]; about = sys.argv[3] if len(sys.argv) > 3 else ''; P = dict(np.load(OUT + f'solo_{name}.npz')); at = int(P['at']); x = np.load(OUT + name + ('_rec' if os.path.exists(OUT + name + '_rec.npy') else '') + '.npy'); gap = .7 if len(x) < 2 * SR else 5.; dB = lambda p: .21 * (p - 100)
if len(sys.argv) > 4:
    os.chdir(H + '/../drumlab'); import anykick as ak; s, v, _ = ak.load(sys.argv[4])
    def old(p, seed): y = ak.hit(s, v, -17. + dB(p), np.random.default_rng(seed), 1.); i = int(np.argmax(np.abs(y) > .05 * np.abs(y).max())); return np.r_[np.zeros(LEAD), y][max(0, i - 22):][:LEAD + int(.6 * SR)]
else: old = None
row('same', 'One hit', B('Recording', clip('x', x), gap), B('Recipe', clip('own', P['own']), gap), *([B('Old engine, with clipper and crunch', clip('oldown', old(at, 1)), gap)] if old else [])); row('same', 'Back and forth', B('Recording, recipe, twice', ['x', 'own', 'x', 'own'], gap)); row('same', 'Taken apart', B('Only the tones', clip('tones', P['tones']), gap), B('Only the noise', clip('noise', P['noise']), gap))
V = [('Recipe', lambda p, q: P[('p', 'q')[q] + str(p)]), ('Recipe, same pitch drop at every velocity', lambda p, q: P[('f', 'g')[q] + str(p)])] + ([('Old engine', lambda p, q: old(p, 40 + p + q))] if old else []) + [('Recording, volume only', lambda p, q: x)]; L = (100, 90, 80, 60, 40, 20)
for lab, f in V:
    for p in L: [clip(f'{lab}{p}{q}', f(p, q), dB(p)) for q in (0, 1)]
    row('run', lab, B('Soft to hard', [f'{lab}{p}0' for p in reversed(L)], gap * .75))
for p in L: row('by', f'{p}%' + (' (where the recording sits)' if p == at else ''), *[B(lab, [f'{lab}{p}{q}' for q in (0, 1)], gap) for lab, _ in V])
row('vary', '8 hits in a row', B('Recording', ['x'] * 8, gap * .45), B('Recipe', [clip(f'v{s}', P[f'v{s}']) for s in range(8)], gap * .45))
HN = [('own', 'Untouched'), ('long', 'Ring much longer'), ('short', 'Ring much shorter'), ('soft', 'Soft beater'), ('hard', 'Hard beater'), ('big', 'Much bigger'), ('small', 'Much smaller'), ('bend', 'Triple pitch drop'), ('nobend', 'No pitch drop'), ('square', 'Square waves'), ('flam', 'Four quick strikes'), ('hiss', 'Noise way up'), ('dry', 'No noise at all')]
for i in range(0, len(HN), 4): row('hand', ('Handles', 'More', 'More', 'More')[i // 4], *[B(t, clip(k, P[k]), gap) for k, t in HN[i:i + 4]])
def beat(step, steps, hits, snare):
    """the same pattern with: the recording turned, the recipe, the old engine. The snare is the same recipe in all of them; a new kick cuts the last one off, as on a tracker channel"""
    o = []; N = int(steps * step * SR); sn = P['snare'][LEAD - 90:].astype(float); sn = sn / kweight(np.r_[sn, np.zeros(9000)])
    for w in range(2 + bool(old)):
        y = np.zeros(N + 2 * SR)
        for i, (s, p) in enumerate(hits):
            p = int(np.clip(5 * round(p / 5), 10, 100)); q = (x, P[('p', 'q')[i % 2] + str(p)], None)[w] if w < 2 else old(p, 300 + i); q = q[LEAD - 90:].astype(float).copy(); q[-2000:] *= np.linspace(1, 0, 2000); q = q / kweight(np.r_[q, np.zeros(9000)]) * 10 ** (dB(p) / 20); j = int(s * step * SR); y[j:j + 132] *= np.linspace(1, 0, 132); y[j + 132:] = 0; y[j:j + len(q)] += q[:len(y) - j]
        y[:2 * SR] += y[N:N + 2 * SR]; y = y[:N]
        for s, g in snare: j = int(s * step * SR); y[np.arange(j, j + len(sn)) % N] += .8 * g * sn
        o.append(y)
    m = max(np.abs(q).max() for q in o); return [wav(q / m * .9) for q in o]
r = np.random.default_rng(9); LO = dict(beat=beat(60 / 104 / 4, 32, [(0, 95), (6, 55), (8, 85), (10, 60), (15, 40), (16, 95), (19, 55), (22, 70), (24, 90), (27, 45), (30, 65), (31, 80)], []), rock=beat(60 / 112 / 4, 32, [(0, 95), (3, 55), (6, 80), (10, 85), (16, 95), (18, 60), (22, 85), (25, 70), (27, 90)], [(4, 1), (12, 1), (20, 1), (28, 1)]), double=beat(60 / 180 / 4, 32, [(i, (95 if i % 8 == 0 else 80 if i % 2 == 0 else 66) + 5 * r.standard_normal()) for i in range(32)], [(4, 1), (12, 1), (20, 1), (28, 1)]))
hear = ''.join(f'<button data-w="{i}" aria-pressed="{str(i == 0).lower()}"{" class=pick" if i == 0 else ""}>{t}</button>' for i, t in enumerate(['Recording, volume only', 'Recipe'] + (['Old engine'] if old else [])))
save(title, f'''<h1>{title}</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>{about}
<p><label><input type="radio" name="g" value="0" checked> Same loudness</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. Is it the same sound?</h2>{card('same')}<h2>2. Soft to hard</h2>{card('run')}<details><summary>One velocity at a time</summary>{card('by')}</details>
<h2>3. Switch while it plays</h2><div class="card"><div class="row"><b>Pattern</b><button data-l="beat">Kick only</button><button data-l="rock">With a snare</button><button data-l="double">Fast double kick</button><button id="halt">Stop</button></div><div class="row" id="which" role="group" aria-label="Which kick you hear"><b>You hear</b>{hear}</div></div>
<h2>4. Every hit is a new one</h2>{card('vary')}<h2>5. Handles pushed too far</h2>{card('hand')}
''', LO)
