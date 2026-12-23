"""One sample out of an Impulse Tracker module, in the same format as the .modifier samples (GuitarPIG/renders/tracker/jmind).
python itkick.py <module.it> <sample number> <short name> [list|notes]      -> ../out/jmind/NN_name_raw_RATEHz.wav (own rate, 24 bit, value / 128) and NN_name_C-5_no_interp.wav (48 kHz, stepped)
Plain (not packed) samples only. Module layout from the public ITTECH description."""
import os, struct, sys, numpy as np, soundfile as sf
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'jmind')
def samples(d):
    o, i, n = struct.unpack_from('<3H', d, 0x20); R = {}
    for k, p in enumerate(struct.unpack_from(f'<{n}I', d, 0xC0 + o + 4 * i)): h = d[p:p + 80]; ln, lb, le, c5, _, _, ptr = struct.unpack_from('<7I', h, 48); R[k + 1] = dict(name=h[20:46].split(b'\0')[0].decode('latin1').strip(), len=ln, c5=c5, ptr=ptr, flags=h[18], signed=h[46] & 1, vol=h[19])
    return R
def data(d, s):
    assert not s['flags'] & 8, 'packed sample'; n, p = s['len'], s['ptr']
    return np.frombuffer(d[p:p + 2 * n], '<i2') / 32768 if s['flags'] & 2 else (np.frombuffer(d[p:p + n], np.int8) / 128 if s['signed'] else np.frombuffer(d[p:p + n], np.uint8) / 128 - 1.)
def step(x, c5, sr): return x[np.minimum((np.arange(int(len(x) * sr / c5)) * c5 / sr).astype(int), len(x) - 1)]          # no interpolation: hold each point
def notes(d, want):
    """Which notes and volumes the song plays a sample at (through its instruments' note tables)."""
    o, ni, ns, np_ = struct.unpack_from('<4H', d, 0x20); I = struct.unpack_from(f'<{ni}I', d, 0xC0 + o); P = struct.unpack_from(f'<{np_}I', d, 0xC0 + o + 4 * ni + 4 * ns); T = {k + 1: d[p + 0x40:p + 0x40 + 240] for k, p in enumerate(I)}; C = {}
    for p in P:
        if not p: continue
        ln, rows = struct.unpack_from('<2H', d, p); q = p + 8; end = q + ln; r = 0; mask = {}; last = {}
        while r < rows and q < end:
            c = d[q]; q += 1
            if c == 0: r += 1; continue
            ch = (c - 1) & 63; L = last.setdefault(ch, [None, None, None]); 
            if c & 128: mask[ch] = d[q]; q += 1
            m = mask[ch]; n = i = v = None
            if m & 1: n = L[0] = d[q]; q += 1
            if m & 2: i = L[1] = d[q]; q += 1
            if m & 4: v = L[2] = d[q]; q += 1
            if m & 8: q += 2
            if m & 16: n = L[0]
            if m & 32: i = L[1]
            if m & 64: v = L[2]
            if n is not None and n < 120 and L[1] in T:
                note, smp = T[L[1]][2 * n], T[L[1]][2 * n + 1]
                if smp == want: k = ('C-C#D-D#E-F-F#G-G#A-A#B-'[2 * (note % 12):][:2] + str(note // 12), v if v is not None and v <= 64 else 'full'); C[k] = C.get(k, 0) + 1
    return C
if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); assert d[:4] == b'IMPM'; k = int(sys.argv[2]); s = samples(d)[k]; x = data(d, s); os.makedirs(OUT, exist_ok=True); b = f'{OUT}/{k:02d}_{sys.argv[3]}'
    sf.write(f'{b}_raw_{s["c5"]}Hz.wav', x, s['c5'], 'PCM_24'); sf.write(f'{b}_C-5_no_interp.wav', step(x, s['c5'], 48000), 48000, 'PCM_24'); print(s['name'], '|', s['len'], 'points at', s['c5'], 'Hz =', round(s['len'] / s['c5'], 3), 's, peak', round(np.abs(x).max(), 3)); print('played in the song at (note, volume): count', sorted(notes(d, k).items(), key=lambda q: -q[1])[:12])
