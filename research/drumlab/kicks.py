"""Measure every kick recording.  python kicks.py            -> all, one process each, results in ../out/kicks/*.pkl
                                  python kicks.py <name>     -> one"""
import sys, os, re, glob, pickle, subprocess, warnings; import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); warnings.filterwarnings('ignore'); import core
KITS = os.path.expanduser('~/dev/PluginMakin2/DrumKits'); OUT = os.path.join(HERE, '..', 'out', 'kicks')
def anech(g):
    O = ['pp', 'p', 'mf', 'f', 'ff']
    return [(p, O.index(os.path.basename(p)[:-4].split('_')[-1]) + 1, i) for i, p in enumerate(sorted(glob.glob(f'{KITS}/DynamicPercussion/DynamicPercussionDataset/BD/{g}/**/*.wav', recursive=True)))]
def vlrr(pat): return [(p, *map(int, re.search(r'vl(\d+)_rr(\d+)', p).groups())) for p in sorted(glob.glob(f'{KITS}/{pat}', recursive=True))]
def naked(code):
    N = f'{KITS}/NakedDrums/Wilkinson Audio/Naked Drums'; T = open(f'{N}/Data/file/{code}.txt').read(); o = []
    for i, c in re.findall(r'#define \$CODE_(\d+) (\w+)', T):
        i = int(i) - 1; o += [(p, i % 5 + 1, i // 5 + 1) for p in glob.glob(f'{N}/Samples/*-{c}.flac')]
    return o
def sm(): return [(p, int(os.path.basename(p)[:2]), int(re.search(r'RR(\d+)', p).group(1))) for p in glob.glob(f'{KITS}/SMDrums/Samples/SMDrum Stereo (Samples)/Kik_Stereo/RR*/*.wav')]
class Sets(dict):
    def __missing__(s, name):
        if '+' in name: return s[name.split('+')[0] + '24']          # hqrock+x24 = the recordings of hqrock24 under another name, for experiments that must not overwrite the first copy
        return lambda: [(os.path.join(HERE, '..', 'out', 'one', name[:-2] + '.wav'), 1, 0)]          # a single sound prepared by onesample.py: one strength, one take
SETS = Sets(anechoic=lambda: anech('BD_REG'), anechoic_damped=lambda: anech('BD_DAMP'), rusty24=lambda: vlrr('BigRustyDrums/Samples/kick_24/kick/kick/k_vl*.flac'),
            rusty24_open=lambda: vlrr('BigRustyDrums/Samples/kick_24_nodamp/kick/kick/*vl*.flac'),     # rusty24 is the DAMPENED drum, this is the same drum undampened
            unruly20=lambda: vlrr('UnrulyDrums/Samples/k20/in/**/kick_clean_vl*.flac'), unruly20_out=lambda: vlrr('UnrulyDrums/Samples/k20/out/**/kick_clean_vl*.flac'),
            naked=lambda: naked('TEQT'), naked_sub=lambda: naked('FHW3'), sm=sm)
def flhq(k): return [(p, int(re.search(r'#(\d+)', p).group(1)), int(re.search(r'Kick (\d)', p).group(1)) - 1) for p in sorted(glob.glob(os.path.expanduser(f'~/dev/FL Kicks/Drums/Kits/HQ {k} Kit/Kick * HQ {k} #*.wav')))]          # FL Studio's stock kits, converted by flwav.py: "kick 1" and "kick 2" = two takes
SETS.update(hqrock24=lambda: flhq('Rock'))
SETS.update(groove24=lambda: [(p, int(re.search(r' v(\d+) ', p).group(1)), 0) for p in sorted(glob.glob(os.path.expanduser('~/dev/FL Kicks/Drums/Kits/Groove Bias/kick 1 v*.wav')))])          # one take per velocity, every hit levelled to full scale
SETS.update(rock24=lambda: [(p, int(re.search(r'(\d+)\.wav', p).group(1)), 0) for p in sorted(glob.glob(os.path.expanduser('~/dev/FL Kicks/Drums/Kits/Rock/kick [0-9]*.wav')))])          # close mic, 22 hits with their natural loudness (21 dB from softest to hardest)
SETS.update(unruly24=SETS['unruly20'], sm24=sm)          # the scripts for copying want names that end in 24
def measure(name):
    H = []
    for p, layer, rep in SETS[name]():
        r = core.basics(p); o = core.features(r); o.update(layer=layer, rep=rep, path=os.path.relpath(p, KITS), slow=r['slow'], noise_rms=r['noise_rms'], M=r['M'], N=r['N'], sr=r['sr']); H.append(o)
    H = [h for h in H if h['clip'] <= 2]; top = max(h['level'] for h in H); L = max(h['layer'] for h in H)
    for h in H: h['down'] = h['level'] - top; h['s'] = (h['layer'] - 1) / (L - 1)
    # pitches: all hits together, but skip the hardest third, where the pitch may still be bending
    T = core.shared_tones([h['slow'] for h in H if h['s'] <= .67 and len(h['slow']) >= 450]); return H, T
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1:
        n = sys.argv[1]; H, T = measure(n); pickle.dump((H, T), open(f'{OUT}/{n}.pkl', 'wb')); sr = {h['sr'] for h in H}
        print(f'\n== {n}: {len(H)} hits, {len({h["layer"] for h in H})} strengths, {sr}')
        for K in range(2, 7): print(f'   K={K}: ' + ' '.join(f'{f:.1f}Hz/{d:.0f}' for f, d in T[K]))
        k = ['level', 'thump_ms', 'rise_ms', 'click', 'sizzle', 'mid_hit', 'ring', 'bright_hit', 'bright_ring']; LL = sorted({h['layer'] for h in H}); LL = LL[::max(1, len(LL) // 8)] + ([LL[-1]] if len(LL) > 8 else [])
        print('   layer  ' + ''.join(f'{q:>14s}' for q in k))
        for l in LL:
            hh = [h for h in H if h['layer'] == l]; print(f'   {l:3d} x{len(hh):<3d}' + ''.join((lambda v: f'{np.nanmean(v):9.1f}±{np.nanstd(v):<4.1f}' if np.isfinite(v).sum() > len(v) / 2 else f'{"?":>14s}')(np.array([h[q] for h in hh])) for q in k))
    else:
        for p in [subprocess.Popen([sys.executable, __file__, n], stdout=subprocess.PIPE, text=True) for n in SETS]: print(p.communicate()[0], end='')
