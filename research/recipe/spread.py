"""How drums change from soft to hard, and how much equal hits differ, by band and moment.   python spread.py "SM snare,birch snare"   (bp-venv)"""
import sys, os, re, glob, numpy as np, warnings; warnings.filterwarnings('ignore')
from targets import cut, K, OUT; from bands import *; import measure
sm = sorted(p for p in glob.glob(K + '/SMDrums/Samples/SMDrum Stereo (Samples)/Snare65_Reg_Stereo/RR[1-8]/*.wav') if int(os.path.basename(p)[:2]) % 2 == 0)
SETS = {'SM snare': sm, 'echo-free snare': [p for p in sorted(glob.glob(K + '/DynamicPercussion/DynamicPercussionDataset/SN/SN_ON_REG/*.wav')) if not re.search(r'_pp\.wav$', p)], 'birch snare': sorted(glob.glob(K + '/Frankensnare/Samples/14s_basic/top/sn_vl*.flac')), 'KICK Big Rusty': measure.SETS['muffled kick']['rusty'], 'KICK SM': sorted(p for p in glob.glob(K + '/SMDrums/Samples/SMDrum Stereo (Samples)/Kik_Stereo/RR[1-8]/*.wav') if int(os.path.basename(p)[:2]) % 2 == 0)}
GROUP = (('body, under 300', 0, 300), ('overtones 300-1k', 300, 1000), ('1-3k', 1000, 3000), ('wires 3-8k', 3000, 8000), ('air 8-16k', 8000, 17000)); print('moments, ms:', (MT * 1e3).round())
tb = np.diff(MT)[None] * np.diff(EB)[:, None]; own = np.sqrt(18.9 / np.maximum(tb, 1.5))
for n in sys.argv[1].split(','):
    S, E, R, g = measure.drum(SETS[n]); r = np.sqrt(np.nanmean(R ** 2, 0)); print(f'\n{n}: {len(g)} hits over {np.ptp(g):.0f} dB | tone change per 20 dB softer, after loudness is taken out, by moment || spread between equal hits, dB (what plain hiss would do by itself)')
    for t, lo, hi in GROUP:
        k = (FM >= lo) & (FM < hi); f = lambda A, d=0: ' '.join('    .' if np.isnan(v) else f'{v:5.{1}f}' for v in np.nanmean(A[k], 0)); print(f'  {t:18s} {f(-20 * S)} || ' + ' '.join('         .' if np.isnan(a) else f'{a:4.1f} ({b:3.1f})' for a, b in zip(np.nanmean(r[k], 0), np.nanmean(own[k], 0))))
