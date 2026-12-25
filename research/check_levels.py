"""Do the recordings keep their natural loud/soft levels? Hit counts, format, peak level per strength, clipping, noise.
Usage: ~/dev/bp-venv/bin/python -I research/check_levels.py <DrumKits folder>"""
import sys, os, re, glob, collections
import numpy as np, soundfile as sf
root = sys.argv[1]
def meas(p):
    x, sr = sf.read(p, always_2d=True); m = np.abs(x).max(1); pk = m.max(); on = int(np.argmax(m > 0.1 * pk))
    e = np.sqrt((x[on:on + int(.3 * sr)] ** 2).mean()); tail = np.sqrt((x[-int(.05 * sr):] ** 2).mean()); pre = np.sqrt((x[:max(on - int(.002 * sr), 1)] ** 2).mean())
    db = lambda v: 20 * np.log10(v + 1e-9)
    return db(pk), db(e), int((np.abs(x) >= 0.999).sum()), db(tail), len(x) / sr, on / sr * 1000, sf.info(p).subtype, sr, x.shape[1], db(pre)
def table(title, groups):
    print('\n##', title)
    for k, ps in groups:
        r = [meas(p) for p in ps]; a = np.array([q[:6] for q in r])
        print(f'  {k:16s} n={len(ps):3d} peak {a[:,0].mean():6.1f} (±{a[:,0].std():.1f}, {a[:,0].min():.1f}..{a[:,0].max():.1f}) rms {a[:,1].mean():6.1f} clipped files {int((a[:,2]>2).sum())} tail {a[:,3].mean():6.1f} len {a[:,4].mean():.2f}s onset {a[:,5].mean():.0f}ms {r[0][6]} {r[0][7]} ch{r[0][8]}')
D = collections.defaultdict(lambda: collections.defaultdict(list))
for p in glob.glob(root + '/DynamicPercussion/**/*.wav', recursive=True):
    s = os.path.basename(p)[:-4].split('_')
    if s[1] in ('BD', 'SN', 'TOM'): D['_'.join(s[1:-1])][s[-1]].append(p)
O = ['pp', 'p', 'mp', 'mf', 'f', 'ff']
for g in sorted(D): table('Dynamic Percussion ' + g, [(d, D[g][d]) for d in sorted(D[g], key=lambda d: O.index(d) if d in O else 9)])
def kit(title, folder):
    G = collections.defaultdict(list)
    for p in glob.glob(os.path.join(root, folder, '*.flac')):
        m = re.search(r'vl(\d+)', p); G[int(m.group(1)) if m else -1].append(p)
    if G: table(title, [(f'layer {k}', G[k]) for k in sorted(G)])
    else: print('\n##', title, 'no flac here')
for t, f in [a.split('=') for a in sys.argv[2:]]: kit(t, f)
