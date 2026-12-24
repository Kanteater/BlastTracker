"""A sound through PIG's filterbank oscillators (GuitarPIG's own offline renderer, nothing in GuitarPIG is changed): the filterbank finds partials, one sine oscillator per partial plays them. No dry signal, no splicers, no attack helper, no shift, look-ahead on.
python pigrun.py <in.wav> <out.wav> [speed 1/2/4] [extra settings, e.g. pitchpigres=1]
speed: the file is presented as if played that much faster and the result slowed down again. PIG's bands then reach that much lower (45 Hz -> 22 / 11) and stop that much lower too (16 kHz -> 8 / 4)."""
import os, sys, subprocess, tempfile, numpy as np, soundfile as sf
BIN = os.path.expanduser('~/dev/PluginMakin2/GuitarPIG/notes/pitchlab/bin/plugrender')
SINE = 'pitchon=1,pitchpig2=1,pig2mode=0,pig2sub2=0,pig2sub=0,pig2uni=100,pig2up=0,pig2up2=0,pig2unisine=1,pig2unisaw=0,pig2unitri=0,pig2unisquare=0,pig2dry=0,pitchpigxover=0,pitchpigattack=0,pitchshift=0,pig2synthshift0=0,pitchpiglookahead=1'
def run(x, sr, speed=1, extra=''):
    """x mono -> what PIG's oscillators make of it, same length, latency removed."""
    fs = int(sr * speed); lead = fs; d = tempfile.mkdtemp(dir=os.environ.get('TMPDIR')); a, b = d + '/a.wav', d + '/b.wav'; z = np.r_[np.zeros(lead), x, np.zeros(fs // 2)].astype(np.float32); sf.write(a, z, fs, subtype='FLOAT')
    r = subprocess.run([BIN, a, b, str(len(z) / fs), '1'], env=dict(os.environ, SETP=SINE + (',' + extra if extra else ''), COMPLAT='1', FLOAT='1'), capture_output=True, text=True); assert r.returncode == 0, r.stderr[-500:]
    y, f2 = sf.read(b, always_2d=True); assert f2 == fs; os.remove(a); os.remove(b); os.rmdir(d); y = y.mean(1)[lead:]; return np.r_[y, np.zeros(len(x))][:len(x)]
if __name__ == '__main__':
    x, sr = sf.read(sys.argv[1], always_2d=True); y = run(x.mean(1), sr, float(sys.argv[3]) if len(sys.argv) > 3 else 1, sys.argv[4] if len(sys.argv) > 4 else ''); sf.write(sys.argv[2], y, sr, subtype='FLOAT')
