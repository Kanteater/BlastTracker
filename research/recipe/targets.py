"""Prepares the recordings for the fitter (run with bp-venv, which can read flac): python targets.py   -> ../out/recipe/<name>.npy, 44.1 kHz mono, strike at sample LEAD, largest point .5"""
import os, re, sys, glob, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../out/recipe/'; os.makedirs(OUT, exist_ok=True); LEAD = 441; SR = 44100
K = os.path.expanduser('~/dev/PluginMakin2/DrumKits'); SNARE = f'{K}/Frankensnare/Samples/14s_basic/top/'
def cut(p, sec, ms=None):
    """strike = the first point above 5 % of the peak (or ms), a short lead-in with whatever the file has before it"""
    x, sr = sf.read(p, always_2d=True); assert sr == SR; x = x.mean(1); i = int(np.argmax(np.abs(x) > .05 * np.abs(x).max())) if ms is None else int(ms * SR / 1e3); i = max(0, i - 22)          # half a millisecond early: the push starts softly
    x = np.r_[np.zeros(LEAD), x][i:]; n = LEAD + int(sec * SR); x = np.r_[x, np.zeros(max(0, n - len(x)))]; x[:LEAD // 2] *= np.linspace(0, 1, LEAD // 2); return x[:n]
ROCK = {int(os.path.basename(p)[5:7]): p for p in glob.glob(os.path.expanduser('~/dev/FL Kicks/Drums/Kits/Rock/kick [0-9]*.wav'))}
if __name__ == '__main__':
    lev = lambda x: 10 * np.log10((x[LEAD:LEAD + int(.08 * SR)] ** 2).mean())
    S = {(l, r): cut(f'{SNARE}sn_vl{l}_rr{r}.flac', .8) for l in range(1, 10) for r in range(1, 5) if os.path.exists(f'{SNARE}sn_vl{l}_rr{r}.flac')}; top = max(map(lev, S.values())); print('snare levels under the hardest, dB:', {l: [round(lev(S[l, r]) - top, 1) for r in range(1, 5) if (l, r) in S] for l in range(1, 10)})
    R = {k: cut(p, .8) for k, p in sorted(ROCK.items())}; top = max(map(lev, R.values())); print('rock levels:', {k: round(lev(x) - top, 1) for k, x in R.items()})
    G = {int(re.search(r' v(\d+) ', p).group(1)): cut(p, .8) for p in glob.glob(os.path.expanduser('~/dev/FL Kicks/Drums/Kits/Groove Bias/kick 1 v*.wav'))}          # every hit levelled to full scale
    M = {(int(os.path.basename(p)[:2]), int(re.search(r'RR(\d+)', p).group(1))): cut(p, .8) for p in glob.glob(f'{K}/SMDrums/Samples/SMDrum Stereo (Samples)/Kik_Stereo/RR[1-3]/*.wav')}; M = {k: x for k, x in M.items() if k[0] % 2}          # private tests only: every other layer, three takes
    top = max(map(lev, M.values())); print('SM levels:', {l: [round(float(lev(M[l, r]) - top), 1) for r in (1, 2, 3) if (l, r) in M] for l in sorted({k[0] for k in M})}); print('groove hits', sorted(G))
    X = dict(kick=R[19], snare=S[7, 1], groove=G[10], sm=M[27, 1], explosion=cut(HERE + '/../out/kicks/src/explosion.wav', 4.6, 138.))
    for k, x in X.items(): np.save(OUT + k + '.npy', x / np.abs(x).max() * .5); print(k, len(x) / SR, 's')
    np.savez(OUT + 'kick_all.npz', **{str(k): x for k, x in R.items()}); np.savez(OUT + 'snare_all.npz', **{f'{l}_{r}': x for (l, r), x in S.items()}); np.savez(OUT + 'groove_all.npz', **{str(k): x for k, x in G.items()}); np.savez(OUT + 'sm_all.npz', **{f'{l}_{r}': x for (l, r), x in M.items()})
