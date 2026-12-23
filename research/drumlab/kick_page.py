"""Builds ../listen/Kick measurements.html: charts plus playable clips (one file, audio inside)."""
import sys, os, io, json, base64, pickle, warnings; import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); warnings.filterwarnings('ignore'); import core, kicks
from scipy.signal import resample_poly, lfilter
SR, LEN = 44100, .9
def kweight(x):
    """Loudness roughly as the ear hears it (ITU BS.1770 weighting at 48 kHz)."""
    y = resample_poly(x, 160, 147); y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y)
    y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y); return np.sqrt((y[:int(.4 * 48000)] ** 2).mean())
def clip(path):
    x, sr = core.load(f'{kicks.KITS}/{path}'); assert sr == SR; x, n = core.align(x, sr); x = x[n - 40:n - 40 + int(LEN * SR)]; x = np.pad(x, (0, int(LEN * SR) - len(x)))
    x[-4000:] *= np.linspace(1, 0, 4000); x[:30] *= np.linspace(0, 1, 30); return x
def sprite(P):
    X = [clip(p) for p in P]; k = np.array([kweight(x) for x in X]); pk = np.array([np.abs(x).max() for x in X]); g = 1 / k; g *= .85 / (g * pk).max()       # same loudness for all, no clipping
    nat = np.full(len(X), .85 / pk.max()); S = np.concatenate([x / p * .95 for x, p in zip(X, pk)]); b = io.BytesIO(); sf.write(b, S, SR, 'PCM_16', format='WAV')
    return dict(wav=base64.b64encode(b.getvalue()).decode(), same=list(map(float, g * pk / .95)), nat=list(map(float, nat * pk / .95)), n=len(X))
A = {}; NAMES = dict(anechoic=('Anechoic kick', 1, 'one mic, position not documented'), anechoic_damped=('Anechoic kick, dampened', 1, 'same drum and mic'),
    rusty24_open=('Big Rusty 24", undampened', 1, 'close kick mic'), rusty24=('Big Rusty 24", dampened', 1, 'same drum and mic'),
    unruly20=('Unruly 20", "in" mic', 1, 'probably on the beater side'), unruly20_out=('Unruly 20", "out" mic', 1, 'front head, away from the beater'),
    naked=('Naked Drums, inside mic', 0, 'levels changed by the makers'), naked_sub=('Naked Drums, sub mic', 0, 'levels changed by the makers'), sm=('SM Drums', 0, 'stereo file, mics not documented'))
for n, (t, nat, mic) in NAMES.items():
    H, _ = pickle.load(open(f'{kicks.OUT}/{n}.pkl', 'rb')); L = np.array(sorted({h['layer'] for h in H})); P = []
    for l in L[np.round(np.linspace(0, len(L) - 1, 5)).astype(int)]: hh = sorted([h for h in H if h['layer'] == l], key=lambda h: h['level']); P.append(hh[len(hh) // 2]['path'])
    A[n] = dict(title=t, mic=mic, natural=nat, **sprite(P))
H, _ = pickle.load(open(f'{kicks.OUT}/anechoic.pkl', 'rb')); hh = sorted([h for h in H if h['layer'] == 4], key=lambda h: h['rep'])[:6]; A['repeats'] = dict(title='', natural=1, **sprite([h['path'] for h in hh]))
c = pickle.load(open(f'{kicks.OUT}/compare.pkl', 'rb')); amt = {}
for k in ('click', 'thump', 'ring'):
    q = {d: np.nanmean([-c['C'][n][k][np.isfinite(c['C'][n][k])][0] for n in c['C'] if c['DRUM'][n] == d]) for d in c['drums']}
    amt[k] = [[d, round(float(100 * (2 ** v - 1) if k == 'thump' else -v if k == 'ring' else v), 1)] for d, v in q.items()]
f0, m, P = c['law']['anechoic']; bend = dict(f0=float(f0), m=[float(v) for v in m], p=[[int(a), int(b), round(float(f), 1), round(float(l), 1)] for a, b, f, l in P])
top = max(p[3] for p in bend['p'])
for p in bend['p']: p[3] = round(p[3] - top, 1)
bend['top'] = float(top); html = open(f'{HERE}/kick_page.html').read().replace('/*DATA*/', json.dumps(dict(audio=A, amt=amt, bend=bend)))
out = os.path.join(HERE, '..', 'listen', 'Kick measurements.html'); open(out, 'w').write(html); print(os.path.getsize(out) / 1e6, 'MB'); print(amt)
