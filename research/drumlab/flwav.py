"""FL Studio's stock sounds -> plain WAV files (24 bit, own sample rate), folders kept. They are Ogg Vorbis inside a .wav wrapper, WavPack or FLAC; plain ones are just copied over in the same format.
python flwav.py <folder> <out folder> [only names matching this pattern]          Never changes the originals. Needs ffmpeg. For private use: the sounds belong to Image-Line and its partners, don't pass them on."""
import os, re, struct, subprocess, sys, numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
FF = '/opt/homebrew/bin/ffmpeg'
def chunks(b):
    i = 12
    while i + 8 <= len(b): n = struct.unpack('<I', b[i + 4:i + 8])[0]; yield b[i:i + 4], b[i + 8:i + 8 + n]; i += 8 + n + (n & 1)
def read(path):
    """-> samples (n, channels), rate, what it was, number of samples the wrapper promises (or None)"""
    b = open(path, 'rb').read(); want = None; kind = os.path.splitext(path)[1][1:].lower(); src = b
    if b[:4] == b'RIFF':
        c = dict(chunks(b)); tag = struct.unpack('<H', c[b'fmt '][:2])[0]
        if tag in (1, 3, 0xFFFE): x, sr = sf.read(path, always_2d=True); return x, sr, 'plain', None
        src = c[b'data']; assert src[:4] == b'OggS', f'unknown format 0x{tag:04X}';          # some files carry a copy of the Ogg header in 'fmt ' as well: skip that one
        kind = 'ogg'; want = struct.unpack('<I', c[b'fact'][:4])[0] if len(c.get(b'fact', b'')) >= 4 else None
    r = subprocess.run([FF, '-v', 'error', '-i', 'pipe:0', '-f', 'wav', '-c:a', 'pcm_f32le', 'pipe:1'], input=src, capture_output=True); assert r.stdout, r.stderr.decode()[:200]
    c = {}
    for k, v in chunks(r.stdout[:200]): c[k] = v
    ch, sr = struct.unpack('<HI', c[b'fmt '][2:8]); j = r.stdout.index(b'data') + 8; d = np.frombuffer(r.stdout[j:len(r.stdout) - (len(r.stdout) - j) % (4 * ch)], '<f4').reshape(-1, ch); return d, sr, kind, want
def one(a):
    p, q = a
    try:
        x, sr, kind, want = read(p); pk = float(np.abs(x).max()) if len(x) else 0.; os.makedirs(os.path.dirname(q), exist_ok=True); sf.write(q, x / max(pk, 1.), sr, 'PCM_24'); return kind, pk, len(x), sr, want, p
    except Exception as e: return 'FAILED', 0, 0, 0, repr(e)[:160], p
if __name__ == '__main__':
    root, out = sys.argv[1:3]; pat = re.compile(sys.argv[3], re.I) if len(sys.argv) > 3 else None; J = []
    for d, _, F in os.walk(root):
        for f in sorted(F):
            if f.lower().endswith(('.wav', '.wv', '.flac')) and (not pat or pat.search(f)): J.append((os.path.join(d, f), os.path.join(out, os.path.relpath(d, root), os.path.splitext(f)[0] + '.wav')))
    twice = len(J) - len({q for _, q in J}); R = list(ThreadPoolExecutor(6).map(one, J)); ok = [r for r in R if r[0] != 'FAILED']
    print(len(R), 'files:', {k: sum(r[0] == k for r in R) for k in sorted({r[0] for r in R})}, '| same name twice:', twice, '| louder than full scale, turned down to fit:', sum(r[1] > 1 for r in ok), '| length differs from what the file promises:', sum(r[4] is not None and abs(r[2] - r[4]) > 0 for r in ok), '| rates', sorted({r[3] for r in ok}))
    for r in R:
        if r[0] == 'FAILED': print('  failed', os.path.relpath(r[5], root), r[4])
