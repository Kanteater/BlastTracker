"""Open hats made with the steadier noise (hats_open.around, 26 December 2026) next to the ones before and the real samples, all played by the plugin's own engine.
python open_hats_page.py make <folder>     makes them: the jmind one with a quick end and with a long one, and the three with a soft hit
python open_hats_page.py <folder>          the page, after Tests/build_drum_test.sh   -> ../listen/Open hats, steadier.html"""
import warnings; warnings.filterwarnings('ignore')
import sys, os, json; from hats_side_by_side import *; import hats_two, hats_make
M = '../out/recipe/made/'; D = os.path.expanduser('~/dev/BlastTracker Drums/Hats'); BEFORE = os.path.expanduser(os.environ.get('BEFORE', '../out/recipe/before-steadier-2026-12-26')); THREE = dict(rusty=('Big Rusty', 'Open_hat_Big_Rusty_1225_005430'), unruly=('Unruly', 'Open_hat_Unruly_1225_005430'), dp=('Dynamic Percussion', 'Open_hat_Dynamic_Percussion_1225_005430'))
if __name__ == '__main__' and sys.argv[1] == 'make':
    F = sys.argv[2]; from drop import cut as cut_
    x, fin, stops = cut_(J + ':4', most=4.); hats_make.write(learn(x, stops=True), 'Open hat, jmind.it', F, 80., fin); hats_make.write(learn(x), 'Open hat, jmind.it, long', F, 80., fin)
    for n, f in THREE.values(): b = json.load(open(f'{D}/Open hat, {n}.blastdrum')); hats_make.write(hats_two.two(np.load(M + f + '.npy'), np.load(M + f + '_soft.npy')), 'Open hat, ' + n, F, b['at'], {}, b['notes']['soft']['at'])
elif __name__ == '__main__':
    F = sys.argv[1]; s = 1.3; real = pad(tracker(4), s); V = (('Fixed', F + '/Open hat, jmind.it.blastdrum'), ('Fixed, longer tail', F + '/Open hat, jmind.it, long.blastdrum'), ('Before', BEFORE + '/Open hat, jmind.it.blastdrum')); k = lambda t: t.replace(' ', '')
    row('one', 'One hit', B('Real sample', clip('x', real)), *[B(t, clip(k(t), pad(play(p, [80], [3])[0], s))) for t, p in V])
    row('one', 'Four in a row', B('Real sample', ['x'] * 4, .7), *[B(t, [clip(f'{k(t)}{q}', pad(play(p, [80], [q])[0], s)) for q in range(10, 14)], .7) for t, p in V])
    row('one', 'Fixed, by strength', *[B(f'{v} %', clip(f's{v}', pad(play(V[0][1], [v], [20])[0], s), .21 * (v - 80))) for v in (100, 60, 30)])
    for h, (n, f) in THREE.items():
        x = np.load(M + f + '.npy'); y = np.load(M + f + '_soft.npy'); d = level(y) - level(x); T = {'dp': 'Echo-free room'}.get(h, n)
        for sec, z, e in (('hard', x, 0.), ('soft', y, d)): row(sec, T, B('Real hit', clip(f'{h}{sec}x', pad(z, 2.1), e)), *[B(t, clip(f'{h}{sec}{t}', pad(play(f'{g}/Open hat, {n}.blastdrum', [90 + e / .21], [5])[0], 2.1), e)) for t, g in (('Remade', F), ('In your folder', D))])
    save('Open hats, steadier', f'''<h1>Open hats, steadier</h1><p class="u">All played by the plugin's own engine. Clipping and Crunch are off. Start quiet.</p>
<p><label><input type="radio" name="g" value="0" checked> Same loudness, to compare the sound</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. jmind, open</h2><p>"Fixed" dies away soon after the point where the real sample stops. "Longer tail" keeps fading at the hat's own pace.</p>{card('one')}
<h2>2. The other open hats, hard hit</h2><p>The same fix on the other three. These are only on this page so far.</p>{card('hard')}
<h2>3. The other open hats, soft hit</h2>{card('soft')}
''', {})
