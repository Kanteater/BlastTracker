"""The listening page for toms.   python toms_page.py <folder with the drums>   (bp-venv, after Tests/build_drum_test.sh)   -> ../listen/Toms.html
Real hits against drums the plugin made from one of them, played by the plugin's own engine. SM Drums stays out (private tests only)."""
import sys; from toms_check import *; import shell as W; from shell import clip, row, B as But, card, save, wav; from slap import kweight
NAME = {'dp hi': 'High, echo-free room', 'dp med': 'Middle, echo-free room', 'dp lo': 'Low, echo-free room', 'rusty 14': '14 inch, Big Rusty', 'rusty 15': '15 inch, Big Rusty', 'rusty 18': '18 inch, Big Rusty'}; Q = {}
if __name__ == '__main__':
    fade = lambda y, s: np.r_[y[:LEAD + int(s * SR) - 4000], y[LEAD + int(s * SR) - 4000:LEAD + int(s * SR)] * np.linspace(1, 0, 4000)]
    for h in NAME:
        X, L, o, i = real(h); p = f'{sys.argv[1]}/{D[h]}.blastdrum'; R = L - L[i]; near = lambda d, R=R: int(np.argmin(np.abs(R - d))); lo = max(R.min(), -18.); Q[h] = (X, R, i, p, near, lo)
        for sec, d in (('hard', 0.), ('mid', lo * .5), ('soft', lo)):
            j = i if d == 0 else near(d); row(sec, NAME[h], But('Real', clip(f'{h}:x:{j}', X[j], R[j])), But('BlastTracker', clip(f'{h}:y:{j}', play(p, [R[j]], [j])[0], R[j])), d < 0 and But('Recording, volume only', clip(f'{h}:v:{j}', X[i], R[j])))
        same = [i] + [int(j) for j in np.argsort(np.abs(R)) if j != i][:3]; G = play(p, [0.] * 4, range(40, 44))
        row('rep', NAME[h], But('Real, four hits', [clip(f'{h}:x:{j}:r', fade(X[j], .9), R[j]) for j in same], .32), But('BlastTracker, four hits', [clip(f'{h}:g:{k}', fade(g, .9), 0.) for k, g in enumerate(G)], .32), But('One recording four times', [clip(f'{h}:x:{i}:r', fade(X[i], .9), 0.)] * 4, .32)); print(h, 'hard to soft:', [round(float(R[near(d)])) for d in (0., lo * .5, lo)], flush=True)
    kick, sn = np.load(W.OUT + 'groove.npy'), np.load(W.OUT + 'snare.npy'); unit = lambda x: x[LEAD - 90:] / kweight(np.r_[x[LEAD - 90:], np.zeros(20000)]); LO = {}
    # (sixteenth, tom, dB): a bar of beat, then a fill from the high tom to the low one, every group soft to hard
    FILL = [(16, 0, 0.), (17, 0, -12.), (18, 0, -8.), (19, 0, -4.), (20, 1, 0.), (21, 1, -12.), (22, 1, -8.), (23, 1, -4.), (24, 2, 0.), (25, 2, -14.), (26, 2, -9.), (27, 2, -5.), (28, 0, 0.), (29, 1, 0.), (30, 2, 0.), (31, 2, -6.)]
    TRIBAL = [(0, 2, 0.), (2, 2, -10.), (3, 2, -6.), (4, 1, 0.), (6, 2, -8.), (7, 2, -4.), (8, 2, 0.), (10, 0, -3.), (11, 0, -12.), (12, 1, 0.), (13, 1, -10.), (14, 0, -5.), (15, 1, -7.)]; TRIBAL = TRIBAL + [(a + 16, t, d) for a, t, d in TRIBAL]
    for q, bpm, S, kit, drums in (('fill', 108, FILL, ('dp hi', 'dp med', 'dp lo'), True), ('tribal', 116, TRIBAL, ('rusty 14', 'rusty 15', 'rusty 18'), False)):
        st = 60 / bpm / 4; N = int(32 * st * SR); V = []; used = {}
        def pick(h, d):          # the real ones in turn, so the comparison isn't against one recording repeated
            X, R, i, *_ = Q[h]; c = [int(j) for j in np.argsort(np.abs(R - d))[:4]]; used[h, d] = used.get((h, d), -1) + 1; return X[c[used[h, d] % 4]]
        ds = [max(d, Q[kit[t]][5]) for _, t, d in S]; ours = [play(Q[kit[t]][3], [d], [70 + n])[0] for n, ((_, t, _), d) in enumerate(zip(S, ds))]; g = {h: 1 / kweight(np.r_[Q[h][0][Q[h][2]][LEAD - 90:], np.zeros(20000)]) for h in kit}
        for v in (ours, [pick(kit[t], d) for (_, t, _), d in zip(S, ds)], [Q[kit[t]][0][Q[kit[t]][2]] * 10 ** (d / 20) for (_, t, _), d in zip(S, ds)]):
            y = np.zeros(N); beat = [(a, 1.3 * w * unit(kick)) for a, w in ((0, 1), (6, .7), (10, .9), (16, 1), (24, .8))] + [(a, 1.2 * unit(sn)) for a in (4, 12)] if drums else [(a, 1.1 * unit(kick)) for a in range(0, 32, 4)]
            for a, w in beat + [(a, g[kit[t]] * fade(w, 1.6)[LEAD - 90:]) for (a, t, _), w in zip(S, v)]: k = int(a * st * SR); np.add.at(y, np.arange(k, k + len(w)) % N, w)
            V.append(y)
        m = max(np.abs(y).max() for y in V); LO[q] = [wav(y / m * .9) for y in V]
    save('Toms', f'''<h1>Toms</h1><p class="u">Played by the plugin's own engine. Use headphones or speakers with bass, and start quiet.</p>
<p>Each tom was made from <b>one</b> real hit, automatically. No recording plays under <b>BlastTracker</b>.</p>
<p><label><input type="radio" name="g" value="0" checked> Same loudness, to compare the sound</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. The hard hit</h2><p>It learned from this one.</p>{card('hard')}
<h2>2. Medium</h2><p>From here on, it has never heard the real ones.</p>{card('mid')}
<h2>3. Soft</h2>{card('soft')}
<h2>4. Four hits in a row</h2><p>Does it sound like a drummer or like a machine gun?</p>{card('rep')}
<h2>5. In a song</h2><div class="card"><div class="row"><b>Play</b><button data-l="fill">Beat with a fill, echo-free toms</button><button data-l="tribal">Tom groove, Big Rusty</button></div><div class="row"><b>Toms</b><button data-w="0" aria-pressed="true" class="pick">BlastTracker</button><button data-w="1" aria-pressed="false">Real</button><button data-w="2" aria-pressed="false">Recording, volume only</button><button id="halt">Stop</button></div><p class="u">Change it while it plays.</p></div>
''', LO)
