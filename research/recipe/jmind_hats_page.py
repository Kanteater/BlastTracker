"""The two jmind hats, learned from the smooth sample (itsample.smooth, 26 December 2026), next to the ones before and the real samples.
python jmind_hats_page.py <folder with the new ones> <open one before> <closed one before>   (bp-venv, after Tests/build_drum_test.sh)   -> ../listen/jmind hats.html"""
import warnings; warnings.filterwarnings('ignore')
import sys; A_ = sys.argv[1:]; sys.argv = sys.argv[:1]; from hats_side_by_side import *; import base64, zlib, struct
def picture(Y, sec):
    """spectrograms on top of each other, 0 to 18 kHz, each against its own loudest spot; a line at 8.5 kHz, where the sample ends"""
    o = []; N = 1024; top = int(18000 / SR * N); hop = max(1, int(sec * SR / 900))
    for y in Y:
        y = np.r_[y, np.zeros(N + int(sec * SR))]; S = 20 * np.log10(np.array([np.abs(np.fft.rfft(y[i:i + N] * np.hanning(N))) for i in range(LEAD - 200, LEAD - 200 + 900 * hop, hop)]).T[:top] + 1e-9); q = np.repeat(np.clip((S - np.percentile(S, 99.7) + 60) / 60, 0, 1), 1, 0)[::2][::-1]; im = np.stack([q ** .8, q ** 2, .4 * np.sin(np.pi * q) + q ** 4 * .6], -1); im[len(im) - int(8545 / SR * N / 2), ::8] = 1; o += [im, np.ones((3, im.shape[1], 3)) * .35]
    im = (np.clip(np.concatenate(o[:-1]), 0, 1) * 255).astype(np.uint8); h, w, _ = im.shape; c = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); return b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + c(b'IDAT', zlib.compress(b''.join(b'\0' + im[i].tobytes() for i in range(h)))) + c(b'IEND', b'')
G = ((500, 2000), (2000, 4000), (4000, 6000), (6000, 8500), (8500, 11000), (11000, 14000), (14000, 20000))
def spectrum(y, a, b): z = y[LEAD + int(a * SR):LEAD + int(b * SR)]; S = np.abs(np.fft.rfft(z * np.hanning(len(z)))) ** 2; f = np.fft.rfftfreq(len(z), 1 / SR); q = np.array([10 * np.log10(S[(f >= l) & (f < u)].sum() + 1e-12) for l, u in G]); return q - q[:4].max()
img = {}
for k, i, t, n, before, s in (('o', 4, 'Open', 'Open hat, jmind.it', A_[1], 1.), ('c', 5, 'Closed', 'Closed hat, jmind.it', A_[2], .5)):
    x = pad(tracker(i), s); V = (('New', f'{A_[0]}/{n}.blastdrum'), ('Before', before)); one = {v: pad(play(p, [80], [3])[0], s) for v, p in V}; g = .6 if k == 'o' else .28
    row(k, 'One hit', B('Real sample', clip(k + 'x', x)), *[B(v, clip(k + v, one[v])) for v, _ in V]); row(k, 'Four in a row', B('Real sample', [k + 'x'] * 4, g), *[B(v, [clip(f'{k}{v}{q}', pad(play(p, [80], [q])[0], s)) for q in range(10, 14)], g) for v, p in V]); row(k, 'New, by strength', *[B(f'{v} %', clip(f'{k}s{v}', pad(play(V[0][1], [v], [20])[0], s), .21 * (v - 80))) for v in (100, 60, 30)])
    p = picture([x, one['New'], one['Before']], .7 if k == 'o' else .16); open(f'../out/kicks/pics/jmind_{k}.png', 'wb').write(p); img[k] = f'<p class="u">From the top: real, new, before. Low notes are at the bottom of each. The dotted line is 8.5 kHz, where the sample itself ends.</p><img alt="Spectrograms: real, new, before" style="width:100%;border-radius:8px" src="data:image/png;base64,{base64.b64encode(p).decode()}">'
    w = (.0, .06) if k == 'c' else (.03, .48); print(t, 'dB against the real one', G); [print('  ', v, np.round(np.mean([spectrum(y, *w) for y in play(p, [80] * 6, range(6))], 0) - spectrum(x, *w), 1)) for v, p in V]
save('jmind hats', f'''<h1>jmind hats</h1><p class="u">Played by the plugin's own engine, Clipping and Crunch off. "Real sample" is how the plugin plays the sample. Start quiet.</p>
<p><label><input type="radio" name="g" value="0" checked> Same loudness, to compare the sound</label><label><input type="radio" name="g" value="1"> Natural loudness</label></p>
<h2>1. Open</h2>{card('o')}{img['o']}<h2>2. Closed</h2><p>"Before" is the one in your folder now.</p>{card('c')}{img['c']}''', {})
