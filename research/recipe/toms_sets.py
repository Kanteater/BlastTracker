"""The toms and hi-hats we have, for the toms_*.py and hats_*.py scripts.   python toms_sets.py   (bp-venv)   -> levels by layer, and what is odd about each set
TOMS / HATS: name -> [(path, layer, take)], layer 1 = softest. NATURAL: kits whose levels rise by themselves. PRIVATE: SM Drums, private tests only, never part of a setting.
Numbers go to $TMPDIR/tomshats, not into the repo."""
import os; os.environ.update({k: '1' for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMBA_NUM_THREADS')})          # one core each, whatever the shell says; before numpy
import os, re, sys, glob, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bands import SR, LEAD, level
K = os.path.expanduser('~/dev/PluginMakin2/DrumKits'); TMP = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'tomshats'); os.makedirs(TMP, exist_ok=True)
def dp(g):
    o = []; c = {}
    for p in sorted(glob.glob(f'{K}/DynamicPercussion/DynamicPercussionDataset/{g}/*.wav')): l = dict(pp=1, p=2, mf=3, f=4, ff=5)[p[:-4].split('_')[-1]]; c[l] = c.get(l, 0) + 1; o.append((p, l, c[l]))
    return o
def vl(q): return [(p, *map(int, re.search(r'vl(\d+)_rr(\d+)', p).groups())) for p in sorted(glob.glob(f'{K}/{q}', recursive=True))]
def naked(code, n):
    """code = the file list that the kit's own mapping names; n = layers per take"""
    N = f'{K}/NakedDrums/Wilkinson Audio/Naked Drums'; o = []
    for i, c in re.findall(r'#define \$CODE_(\d+) (\w+)', open(f'{N}/Data/file/{code}.txt').read()): i = int(i) - 1; o += [(p, i % n + 1, i // n + 1) for p in glob.glob(f'{N}/Samples/*-{c}.flac')]
    return o
def sm(d): return [(p, int(os.path.basename(p)[:2]), int(re.search(r'RR(\d+)', p).group(1))) for p in sorted(glob.glob(f'{K}/SMDrums/Samples/{d}/RR*/*.wav'))]
SMH = 'SMD Cymbals Stereo (Samples)/Hi-Hat (Samples)/'
TOMS = {'dp hi': dp('TOM/TOM_HI'), 'dp med': dp('TOM/TOM_MED'), 'dp lo': dp('TOM/TOM_LO'),
        **{f'rusty {n}': vl(f'BigRustyDrums/Samples/tom_{n}/center/cl/*.flac') for n in (14, 15, 18, 22)},          # 22 = a bass drum played as a tom
        **{f'unruly {n}': vl(f'UnrulyDrums/Samples/s{n}/top/rr*/s{n}_tom_clean_vl*.flac') for n in (13, 14, 22)},          # snares with their wires off: tom-like, not toms (the 13-inch is a rebuilt tom)
        **{f'naked {i + 1}': naked(c, 3) for i, c in enumerate(('NU9V', 'NHRO', 'ZNU9', 'DJ8O', 'KH0Z'))}, **{f'sm {i}': sm(f'SMDrum Stereo (Samples)/Toms_Stereo/Tom{i}') for i in (1, 2, 3, 4)}}
HATS = {'dp closed': dp('HH/HH_CLOSED'), 'dp semi': dp('HH/HH_SEMI'), 'dp open': dp('HH/HH_OPEN'),
        **{f'rusty {n}': vl(f'BigRustyDrums/Samples/hihat_14/{d}/cl/*.flac') for n, d in dict(tight='tc', closed='cl', loose='lc', quarter='qo', half='ho', open='open', pedal='chik').items()},
        **{f'unruly {n}': vl(f'UnrulyDrums/Samples/h14/cl/rr*/hh_{d}_vl*.flac') for n, d in dict(tight='tight_tip', closed='closed_tip', loose='loose_tip', quarter='quarter_tip', half='half_tip', open='open_tip', pedal='footchik').items()},
        **{f'naked {n}': naked(c, m) for n, c, m in (('tight', '2LZ3', 3), ('closed', '7G28', 3), ('half', 'W526', 3), ('open', 'CP1T', 3), ('pedal', '3DLM', 1))},
        **{f'sm {n}': sm(SMH + d) for n, d in dict(tight='01 Hat Tight 1', loose='02 Hat, Loose', open='03 Hat, Open', pedal='05 Hat, Foot').items()}}
NATURAL = ('dp', 'rusty', 'unruly')
def cut(p, sec, share=.05):
    """like targets.cut (strike = first point over 5 % of the peak, half a millisecond early), for any sample rate. Also gives the noise floor before the strike and where the file ends"""
    x, sr = sf.read(p, always_2d=True); x = x.mean(1)
    if sr != SR:
        from scipy.signal import resample_poly; g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
    i = max(0, int(np.argmax(np.abs(x) > share * np.abs(x).max())) - 22); end = (len(x) - i) / SR; x = np.r_[np.zeros(LEAD), x][i:]; n = LEAD + int(sec * SR); x = np.r_[x, np.zeros(max(0, n - len(x)))]; x[:LEAD // 2] *= np.linspace(0, 1, LEAD // 2); return x[:n], end
if __name__ == '__main__':
    for S in (TOMS, HATS):
        for n, H in S.items():
            H = [h for h in H if not h[0].endswith('.reapeaks')]
            if not H: print(n, 'NOTHING'); continue
            o = []; full = 0
            for p, l, r in H: x, e = cut(p, .8); o.append((l, level(x), e, np.abs(x).max())); full += np.abs(x).max() > .985
            o = np.array(o); L = sorted(set(o[:, 0])); top = max(np.mean(o[o[:, 0] == l, 1]) for l in L); st = L[::max(1, len(L) // 9)]
            print(f'{n:14s} {len(H):3d} hits, {len(L):2d} layers | level by layer: ' + ' '.join(f'{np.mean(o[o[:, 0] == l, 1]) - top:.0f}' for l in st) + f' | spread in a layer {np.mean([o[o[:, 0] == l, 1].std() for l in L]):.1f} dB | loudest peak {20 * np.log10(o[:, 3].max()):.0f} dB, {full} at full scale | length {o[:, 2].min():.2f}-{o[:, 2].max():.2f} s', flush=True)
