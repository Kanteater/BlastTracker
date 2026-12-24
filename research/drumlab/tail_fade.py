"""Does the tail fade faster or slower when a real drum is hit softer?  python tail_fade.py <set in kicks.py>  or  sn:<path under DrumKits up to _vl>
fade = dB per 100 ms between 40-90 ms and 180-260 ms after the hit, per band; printed: fade of the hardest hit, change per 10 dB SOFTER, (scatter), hits used."""
import sys, os, re, glob, numpy as np, soundfile as sf
sys.path.insert(0, os.getcwd()); import kicks, core
K = kicks.KITS; name = sys.argv[1]
B = ((35, 120), (120, 400), (400, 2000), (2000, 8000))
if name.startswith('sn:'): files = [(p, 0, 0) for p in sorted(glob.glob(f'{K}/{name[3:]}*.flac') + glob.glob(f'{K}/{name[3:]}*.wav')) if '_vl' in p]
else: files = kicks.SETS[name]()
R = []
for p, *_ in files:
    x, sr = sf.read(p, always_2d=True, dtype='float64'); x = x.mean(1)
    if len(x) < .3 * sr: continue
    a = np.abs(x); i0 = int(np.argmax(a > .1 * a.max())); r = []
    if len(x) < i0 + .27 * sr: x = np.r_[x, np.zeros(int(i0 + .27 * sr) - len(x) + 1)]
    end = x[-int(.05 * sr):]
    for lo, hi in B:
        y = core.bp(x, sr, lo, hi, 3); L = lambda s, e: 10 * np.log10((y[i0 + int(s * sr):i0 + int(e * sr)] ** 2).mean() + 1e-16)
        fl = 10 * np.log10((y[-int(.04 * sr):] ** 2).mean() + 1e-16); l1, l2 = L(.04, .09), L(.18, .26)
        r.append((l1 - l2) / 1.55 if l2 > fl + 6 else np.nan)
    pk = 10 * np.log10((core.bp(x, sr, 35, 8000, 3)[i0:i0 + int(.04 * sr)] ** 2).mean() + 1e-16); R.append([pk] + r)
R = np.array(R); g = R[:, 0] - np.sort(R[:, 0])[-3:].mean(); out = []
for j in range(len(B)):
    f = R[:, 1 + j]; ok = np.isfinite(f)
    if ok.sum() < 8 or np.ptp(g[ok]) < 6: out.append('       -          '); continue
    s, c = np.polyfit(g[ok], f[ok], 1); res = np.std(f[ok] - (s * g[ok] + c)); out.append(f'{c:5.1f} {-10 * s:+5.1f} ({res:3.1f}) {ok.sum():3d}')
print(f'{name[-34:]:34s} range {np.ptp(g):4.1f} dB | ' + ' | '.join(out), flush=True)
