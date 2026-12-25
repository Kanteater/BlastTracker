"""How much every single overtone of a snare differs between takes of the same strength.   python overtones.py   (bp-venv)"""
import sys, os, re, glob, numpy as np, warnings; warnings.filterwarnings('ignore')
from targets import cut, K, OUT; from bands import *
D = K + '/DynamicPercussion/DynamicPercussionDataset/SN/'; M = K + '/SMDrums/Samples/SMDrum Stereo (Samples)/Snare65_Reg_Stereo/'
SETS = {'echo-free, hard (ff)': glob.glob(D + 'SN_ON_REG/*_ff.wav'), 'echo-free, medium (mf)': glob.glob(D + 'SN_ON_REG/*_mf.wav'), 'echo-free, wires off, hard': glob.glob(D + 'SN_OFF_REG/*_f.wav'), 'SM, layer 30': glob.glob(M + 'RR*/30_*.wav'), 'SM, layer 12': glob.glob(M + 'RR*/12_*.wav'), 'birch, layer 8': glob.glob(K + '/Frankensnare/Samples/14s_basic/top/sn_vl8*.flac')}
N = 1 << 17; F = np.arange(N // 2 + 1) * SR / N; w = np.hanning(int(.24 * SR) * 2)[int(.24 * SR):]
for n, P in SETS.items():
    X = np.array([np.abs(np.fft.rfft((lambda x: x[LEAD + 441:LEAD + 441 + len(w)] / np.sqrt((x[LEAD:LEAD + 3528] ** 2).mean()) * w)(cut(p, .8)), N)) for p in sorted(P)]); A = 10 * np.log10((X ** 2).mean(0)); k = [i for i in range(int(120 / F[1]), int(1600 / F[1])) if A[i] == A[i - 60:i + 61].max()]; sm = np.array([np.median(A[max(0, i - 500):i + 500]) for i in k]); k = [i for i, m in zip(k, sm) if A[i] > m + 6][:9]
    o = []
    for i in k: j = i - 40 + X[:, i - 40:i + 41].argmax(1); L = 20 * np.log10(X[np.arange(len(X)), j]); o.append((F[i], L.std(), np.ptp(L), 1200 * np.log2(F[j] / F[i]).std(), A[i]))
    print(f'{n} ({len(P)} takes): ' + '  '.join(f'{f:.0f} Hz ({a - max(q[4] for q in o):.0f} dB): spread {s:.1f}, widest {p:.0f} dB' for f, s, p, c, a in o)); W = X.shape[0]; C = np.array([[20 * np.log10(X[q, i - 40:i + 41].max()) for i in k] for q in range(W)]); C -= C.mean(0); c = np.corrcoef(C.T); print('     do the overtones move together? average likeness', round(float(c[np.triu_indices(len(k), 1)].mean()), 2))
