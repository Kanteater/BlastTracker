"""Closed hats the plugin made from one sample, against real hits it never heard, played by the plugin's own engine.   (bp-venv, after Tests/build_drum_test.sh)
python closed_page.py check <folder with the drums>   -> dB off by band and moment      python closed_page.py page <folder>   -> ../listen/Closed hats.html"""
import sys; from closed_two_ways import *; import hats_check as C; C.SEC = .9
D = {'dp closed': 'Closed hat, Dynamic Percussion', 'rusty closed': 'Closed hat, Big Rusty', 'unruly closed': 'Closed hat, Unruly', 'rusty tight': 'Tight hat, Big Rusty', 'unruly tight': 'Tight hat, Unruly', 'sm tight': 'private SM tight'}
def play(p, d, seeds):
    """hits d[i] dB under the one it learned from (80 %)"""
    return C.live(p, [(float(np.clip(80 + v / .21, 0, 100)), 0, int(s), 15, {}) for v, s in zip(d, seeds)])[0]
if __name__ == '__main__' and sys.argv[1] == 'check':
    for h, n in D.items():
        p = f'{sys.argv[2]}/{n}.blastdrum'
        if not os.path.exists(p): continue
        X, L, o, i = real(h); tab, R, ok, near, soft, M, dist = marks(h, X, L, o, i); soft = soft[::max(1, len(soft) // 20)]; a = np.mean([dist(R[j], M([k for k in near + [i] if k != j])) for j in near]); eq = play(p, [0.] * 6, range(6)); Y = play(p, L[soft] - L[i], range(20, 20 + len(soft)))
        cutto = lambda y: y[:LEAD + int(.8 * SR)]; e = [dist(tab(cutto(y)), R[j]) for y, j in zip(Y, soft)]; v = [dist(R[i], R[j]) for j in soft]; al = lambda Q: ' '.join(f'{q[1]:.2f}' for q in tonal(Q, .02, .12)[2:])
        print(f'{h:14s} equal hits {np.mean([dist(tab(cutto(y)), M(near)) for y in eq]):.1f} (a real one {a:.1f}) | {len(soft)} softer, down to {min(L[soft] - L[i]):.0f} dB: {np.mean(e):.1f} (recording turned down {np.mean(v):.1f}) | equal hits alike: ours {al([cutto(y) for y in eq])}, real {al([X[j] for j in near[:6]])}', flush=True)
if __name__ == '__main__' and sys.argv[1] == 'page':
    import shell as W; from shell import clip, row, B, card, save, wav; from slap import kweight
    NAME = {'dp closed': 'Echo-free room', 'rusty closed': 'Big Rusty, closed', 'rusty tight': 'Big Rusty, tight', 'unruly closed': 'Unruly, closed', 'unruly tight': 'Unruly, tight'}; Q = {}
    fade = lambda y: np.r_[y[:LEAD + int(.75 * SR)][:-2000], y[LEAD + int(.75 * SR) - 2000:LEAD + int(.75 * SR)] * np.linspace(1, 0, 2000)]
    for h in NAME:
        X, L, o, i = real(h); p = f'{sys.argv[2]}/{D[h]}.blastdrum'; R = L - L[i]; near = lambda d, R=R: int(np.argmin(np.abs(R - d))); lo = max(R.min(), -16.); Q[h] = (X, R, i, p, near, lo)
        one = lambda sec, d: row(sec, NAME[h], B('Real', clip(f'{h}:x:{near(d)}', X[near(d)], R[near(d)])), B('BlastTracker', clip(f'{h}:y:{near(d)}', play(p, [R[near(d)]], [near(d)])[0], R[near(d)])), d < 0 and B('Recording, volume only', clip(f'{h}:v:{near(d)}', X[i], R[near(d)])))
        one('hard', 0.); one('mid', lo * .55); one('soft', lo)
        same = [i] + [int(j) for j in np.argsort(np.abs(R)) if j != i][:5]; G = play(p, [0.] * 6, range(40, 46))
        row('rep', NAME[h], B('Real, six hits', [clip(f'{h}:x:{j}:r', fade(X[j]), R[j]) for j in same], .22), B('BlastTracker, six hits', [clip(f'{h}:g:{k}', fade(g), 0.) for k, g in enumerate(G)], .22), B('One recording six times', [clip(f'{h}:x:{i}:r', fade(X[i]), 0.)] * 6, .22))
        print(h, 'hard to soft:', [round(float(R[near(d)])) for d in (0., lo * .55, lo)], flush=True)
    kick, sn = np.load(W.OUT + 'groove.npy'), np.load(W.OUT + 'snare.npy'); unit = lambda x: x[LEAD - 90:] / kweight(np.r_[x[LEAD - 90:], np.zeros(20000)]); LO = {}
    for q, bpm, S, back in (('sixteenths', 96, [(k, {0: 0., 2: -4.}.get(k % 4, -11.)) for k in range(32)], 1.), ('eighths', 118, [(k, 0. if k % 4 == 0 else -6.) for k in range(0, 32, 2)] + [(15, -11.), (31, -11.)], 1.)):
        st = 60 / bpm / 4; N = int(32 * st * SR); S = sorted(S); h = dict(sixteenths='rusty tight', eighths='unruly closed')[q]; X, R, i, p, near, lo = Q[h]; ds = [max(d, lo) for _, d in S]; ours = play(p, ds, range(60, 60 + len(S))); V = []
        used = {}
        def pick(d):          # the real ones in turn, so the comparison isn't against one recording repeated
            c = [int(j) for j in np.argsort(np.abs(R - d))[:4]]; used[d] = used.get(d, -1) + 1; return c[used[d] % 4]
        for v in (ours, [X[pick(d)] for d in ds], [X[i] * 10 ** (d / 20) for d in ds]):
            y = np.zeros(N); g = 1 / kweight(np.r_[v[0][LEAD - 90:], np.zeros(20000)])
            for a, w in [(a, 1.6 * w * unit(kick)) for a, w in ((0, 1), (6, .7), (10, .9), (16, 1), (22, .7), (26, .9))] + [(a, 1.35 * unit(sn)) for a in (4, 12, 20, 28)]: k = int(a * st * SR); np.add.at(y, np.arange(k, k + len(w)) % N, w)
            for (a, _), w in zip(S, v): k = int(a * st * SR); w = .75 * g * w[LEAD - 90:]; w = w[:int(.75 * SR)]; np.add.at(y, np.arange(k, k + len(w)) % N, w)
            V.append(y)
        m = max(np.abs(y).max() for y in V); LO[q] = [wav(y / m * .9) for y in V]
    save('Closed hats', f'''<h1>Closed hats</h1><p class="u">Played by the plugin's own engine. Use headphones, and start quiet.</p>
<p>Each hat was made from <b>one</b> real hit, automatically. No recording plays under <b>BlastTracker</b>.</p>
<p><label><input type="radio" name="g" value="0" checked> Same loudness, to compare the sound</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. The hard hit</h2><p>It learned from this one.</p>{card('hard')}
<h2>2. Medium</h2><p>From here on, it has never heard the real ones.</p>{card('mid')}
<h2>3. Soft</h2>{card('soft')}
<h2>4. Six hits in a row</h2><p>Does it sound like a drummer or like a machine gun?</p>{card('rep')}
<h2>5. In a beat</h2><div class="card"><div class="row"><b>Play</b><button data-l="sixteenths">Sixteenths, tight hat</button><button data-l="eighths">Eighths, closed hat</button></div><div class="row"><b>Hat</b><button data-w="0" aria-pressed="true" class="pick">BlastTracker</button><button data-w="1" aria-pressed="false">Real</button><button data-w="2" aria-pressed="false">Recording, volume only</button><button id="halt">Stop</button></div><p class="u">Change it while it plays.</p></div>
''', LO)
