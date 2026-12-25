"""How closely can GuitarPIG's filterbank oscillators rebuild a sound?   python pig_page.py <in.wav, any rate> <start of the strike in s> "<title>" "<name of the sound>"      -> table and listening page
pig = PIG's own oscillators and nothing else (pigrun.py, Normal bands); low = the same, with everything below 60 Hz from a run at 4 x speed, where PIG's bands reach down to 11 Hz
plus = low + what an oscillator bank can't do: in 19 bands and with 3 ms steps it is turned down where it is louder than the sound (it starts early), and noise fills what is missing.   noise = the same bands, noise only.   In these two nothing sounds before the strike: a drum engine knows when it was hit"""
import os, io, re, sys, json, base64, numpy as np, soundfile as sf, core, pigrun
from scipy.signal import butter, sosfiltfilt, resample_poly
from scipy.ndimage import gaussian_filter1d
from concurrent.futures import ThreadPoolExecutor
from slap import kweight
HERE = os.path.dirname(os.path.abspath(__file__)); E = [20, 32, 45, 63, 90, 125, 180, 250, 355, 500, 710, 1000, 1400, 2000, 2800, 4000, 5600, 8000, 11000, 16000]
def side(q, f, k, sr): return sosfiltfilt(butter(4, f, k, fs=sr, output='sos'), q)
def split(q, sr):
    """Bands that add up to the sound again, by Hz (soft edges, a sixth of an octave)."""
    F = np.fft.rfftfreq(len(q), 1 / sr); Q = np.fft.rfft(q); up = lambda e: np.clip((np.log2(np.maximum(F, 1) / e) * 6 + 1) / 2, 0, 1); C = [np.ones(len(F))] + [np.sin(np.pi / 2 * up(e)) ** 2 for e in E[1:-1]] + [np.zeros(len(F))]; return np.array([np.fft.irfft(Q * (a - b), len(q)) for a, b in zip(C, C[1:])])
def power(q, sr): return np.array([np.maximum(gaussian_filter1d(b ** 2, max(.003, .6 / (hi - lo)) * sr), 1e-16) for b, lo, hi in zip(q, E, E[1:])])
def noise(n, sr, seed): B = split(np.random.default_rng(seed).standard_normal(n), sr); return B / np.sqrt((B ** 2).mean(1, keepdims=True))
def versions(x, sr, on, seed=1):
    with ThreadPoolExecutor(2) as e: a, l = e.map(lambda s: pigrun.run(x, sr, s, 'pitchpigres=0'), (1, 4))
    low = side(a, 60., 'high', sr) + side(l, 60., 'low', sr); B = split(low, sr); X, Y = power(split(x, sr), sr), power(B, sr); N = noise(len(x), sr, seed); g = np.minimum(1, np.sqrt(X / Y)); gate = np.clip((np.arange(len(x)) / sr - on + .006) / .006, 0, 1) ** 2; return dict(orig=x, pig=a, low=low, plus=(B * g + N * np.sqrt(np.maximum(X - g ** 2 * Y, 0))).sum(0) * gate, noise=(N * np.sqrt(X)).sum(0) * gate), (np.maximum(X - g ** 2 * Y, 0).sum(1) / X.sum(1))
if __name__ == '__main__':
    x, sr = sf.read(sys.argv[1], always_2d=True); x = x.mean(1); on, title, name = float(sys.argv[2]), sys.argv[3], sys.argv[4]; V, fill = versions(x, sr, on); NAME = dict(orig='Original', pig='PIG as it is', low='PIG + deep lows', plus='PIG + noise + sharp strike', noise='Noise only'); LV = lambda q: np.array([core.db(np.add.reduceat(b ** 2, np.arange(0, len(x), sr // 100)) / (sr // 100) + 1e-13) for b in split(q, sr)]); R = LV(x); ok = R > R.max() - 60; sm = lambda M: core.db(gaussian_filter1d(10 ** (M / 10), 5, axis=1))
    for k, q in V.items(): D = LV(q); d = np.where(ok, D - R, np.nan); print(f'{NAME[k]:28s} 10 ms levels off {np.sqrt(np.nanmean(d ** 2)):4.1f} dB, 100 ms {np.sqrt(np.mean((sm(D) - sm(R))[ok] ** 2)):4.1f} dB, first 30 ms of the strike {np.sqrt(np.nanmean(d[:, int(on * 100):int(on * 100) + 3] ** 2)):4.1f} dB, 30 ms before it {20 * np.log10(np.sqrt((q[int((on - .035) * sr):int((on - .005) * sr)] ** 2).mean()) / np.abs(x).max()):.0f} dB')
    print('share of noise in the filled version, % by band from ' + ' '.join(str(e) for e in E[:-1]) + ': ' + ' '.join(f'{100 * q:.0f}' for q in fill))
    a = max(0, int((on - .03) * sr)); cut = lambda q, n=None: q[a:a + n if n else None]; w = int(.4 * sr); loud = lambda q: np.sqrt(np.mean([kweight(resample_poly(q[i:i + w], 147, 160) if sr == 48000 else q[i:i + w]) ** 2 for i in range(0, min(len(q), int(1.6 * sr)) - w + 1, w)])); K = {k: loud(cut(q)) for k, q in V.items()}
    def b64(y): b = io.BytesIO(); sf.write(b, y, sr, 'PCM_16', format='WAV'); return base64.b64encode(b.getvalue()).decode()
    ROW = [('Whole sound', 'w', lambda q: cut(q)), ('Just the start (0.4 s)', 's', lambda q: cut(q, int(.4 * sr)) * np.r_[np.ones(int(.4 * sr) - 2000), np.linspace(1, 0, 2000)][:len(cut(q, int(.4 * sr)))]), ('Only below 150 Hz', 'l', lambda q: cut(side(q, 150., 'low', sr), 3 * sr)), ('Only above 1 kHz', 'h', lambda q: cut(side(q, 1000., 'high', sr), 3 * sr))]; A = {}
    for _, r, fn in ROW:
        Y = {k: fn(q) / K[k] for k, q in V.items()}; top = max(np.abs(y).max() for y in Y.values())
        for k, y in Y.items(): p = np.abs(y).max(); A[r + k] = dict(wav=b64(y / p * .95), same=[round(float(p / top), 5)])          # as loud against each other as the whole sounds are
    m = min(int(3.2 * sr), len(cut(x))); f = np.ones(m); f[-int(.4 * sr):] = np.linspace(1, 0, int(.4 * sr)); Y = [cut(q, m) / K[k] * f for k, q in V.items()]; top = max(np.abs(y).max() for y in Y); B = dict(all=[b64(y / top * .9) for y in Y])
    page = open(HERE + '/kit_page.html').read(); head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page[:page.index('<main')]); main = re.search(r'<main[^>]*>', page).group(0); js = page[page.index('/*DATA*/') + len('/*DATA*/'):page.index('let flip,picks;')]; assert 'LEN=.6' in js; L = len(cut(x)) / sr; js = js.replace('LEN=.6', f'LEN={L:.3f}')
    body = f'''<h1>{title}</h1><p class="u">BlastTracker. Use headphones, and start quiet.</p>
<p>{name} rebuilt by GuitarPIG's filterbank oscillators. The rebuilt versions contain none of the original audio. All are equally loud.</p>
<h2>1. One at a time</h2><p>A new click stops the last one.</p><div class="card" id="by"></div>
<h2>2. Switch while it plays</h2>
<div class="card"><div class="row"><b>Loop</b><button data-l="all">Play</button><button id="halt">Stop</button></div><div class="row" id="which" role="group" aria-label="Which version you hear"><b>You hear</b>{"".join(f'<button data-w="{i}" aria-pressed="{str(i == 0).lower()}"{" class=pick" if i == 0 else ""}>{NAME[k]}</button>' for i, k in enumerate(V))}</div></div>
'''
    src = open(HERE + '/velocity_page.py').read(); live = src[src.index('let hear=0'):src.index("'''\nhtml = head")]; tail = 'const V=' + json.dumps([[k, NAME[k]] for k in V]) + ',S=' + json.dumps([[a, b] for a, b, _ in ROW]) + f";\nS.forEach(([t,r])=>row('by',t,V.map(([k,n])=>[n,r+k,[0],{L:.2f},'same'])));\n" + live
    html = head + main + body + '</main><script>\nconst D=' + json.dumps(dict(audio=A, loops=B)) + js + tail + '</script></body></html>'; f = HERE + '/../listen/' + title + '.html'; open(f, 'w').write(html); print(f, round(len(html) / 1e6, 1), 'MB')
