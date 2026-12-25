"""Prepares the real snares (run with bp-venv): python snares.py   -> ../out/recipe/<name>.npy (the hit to learn from) and <name>_all.npz (all its hits, <layer>_<take>, layer 1 = softest)
snare = Frankensnare 14x8 birch (targets.py). snsm = SM Drums 6.5 (stereo, taken to mono). dry = Dynamic Percussion, no echo at all, wires on. dryoff = the same drum with the wires off. naked = Naked Drums snare 1, first top mic. unruly = Unruly Drums 14-inch, rusty = Big Rusty Drums 14-inch, both the top mic, hit in the middle.
python snares.py unruly rusty: only these"""
from targets import *
def naked():
    D = f'{K}/NakedDrums/Wilkinson Audio/Naked Drums/'; d = dict(re.findall(r'#define \$(\S+) (\S+)', open(D + 'Data/file/NDOX.txt').read())); o = {}; t = 0
    for m in re.finditer(r'#define \$RR (\S+)|\$VEL(\d)_\$RR-\$CODE_(\d+)', open(D + 'Data/region/v5.txt').read()):
        if m.group(1): rr = m.group(1); t += 1
        else: o[f'{m.group(2)}_{t}'] = D + f'Samples/{d["MIC"]}_{d["ART"]}_{d["VEL" + m.group(2)]}_{rr}-{d["CODE_" + m.group(3)]}.flac'
    return o
def dry(kind):
    o = {}; c = {}
    for p in sorted(glob.glob(f'{K}/DynamicPercussion/DynamicPercussionDataset/SN/{kind}/*.wav')): l = dict(pp=1, p=2, mf=3, f=4, ff=5)[p[:-4].split('_')[-1]]; c[l] = c.get(l, 0) + 1; o[f'{l}_{c[l]}'] = p
    return o
def layers(q): return {'_'.join(re.search(r'vl(\d+)_rr(\d+)', p).groups()): p for p in sorted(glob.glob(q))}
FILES = dict(snsm={f'{int(os.path.basename(p)[:2])}_{re.search(r"RR(.)", os.path.basename(p)).group(1)}': p for p in glob.glob(f'{K}/SMDrums/Samples/SMDrum Stereo (Samples)/Snare65_Reg_Stereo/RR[1-4]/*.wav') if int(os.path.basename(p)[:2]) % 2 == 0}, dry=dry('SN_ON_REG'), dryoff=dry('SN_OFF_REG'), naked=naked(), unruly=layers(f'{K}/UnrulyDrums/Samples/s14/top/rr*/s14_center_*.flac'), rusty=layers(f'{K}/BigRustyDrums/Samples/snare_14/center/top/sn_center_*.flac'))
OWN = dict(snsm='28_1', dry='4_1', dryoff='4_1', naked='4_1')
if __name__ == '__main__':
    lev = lambda x: 10 * np.log10((x[LEAD:LEAD + int(.08 * SR)] ** 2).mean())
    import sys
    for n, F in FILES.items():
        if sys.argv[1:] and n not in sys.argv[1:]: continue
        X = {k: cut(p, .8) for k, p in F.items()}; top = max(map(lev, X.values())); L = {k: lev(x) - top for k, x in X.items()}; own = OWN.get(n) or min(L, key=lambda k: abs(L[k] + 4.2)); x = X[own]; np.save(OUT + n + '.npy', x / np.abs(x).max() * .5); np.savez(OUT + n + '_all.npz', **X); lay = sorted({int(k.split('_')[0]) for k in X})
        print(n, len(X), 'hits; dB under the hardest by layer:', ' '.join(f'{l}:{np.mean([v for k, v in L.items() if int(k.split("_")[0]) == l]):.0f}' for l in lay), '| learns from', own, f'at {L[own]:.1f} dB = {100 * (1 + L[own] / 21):.0f}%')
