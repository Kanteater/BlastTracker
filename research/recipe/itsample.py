"""Pulls samples out of an Impulse Tracker file.   python itsample.py <file.it>                      lists them, and which notes play them
python itsample.py <file.it> <number> <out folder>   -> <nn>_<name>_raw_<rate>Hz.wav (as stored) and _C-5_no_interp.wav (44.1 kHz, every value held, as an old player does it)      (bp-venv; written from the public format description)"""
import sys, os, re, struct, collections, numpy as np, soundfile as sf
def unpack(d, p, n, wide, delta2):
    """IT's own compression: blocks of 32 KB, numbers of changing width"""
    out = []; top = 17 if wide else 9; block = 0x4000 if wide else 0x8000; mask = 0xffff if wide else 0xff; sg = lambda v: v - mask - 1 if v > mask // 2 else v
    while len(out) < n:
        size, = struct.unpack_from('<H', d, p); bits = int.from_bytes(d[p + 2:p + 2 + size], 'little'); p += 2 + size; pos = 0; w = top; a = b = 0; m = min(block, n - len(out)); k = 0
        while k < m:
            v = (bits >> pos) & ((1 << w) - 1); pos += w
            if pos > size * 8 + 32: raise ValueError('compressed data ran out')
            if w < 7:
                if v == 1 << (w - 1): q = 4 if wide else 3; v = ((bits >> pos) & ((1 << q) - 1)) + 1; pos += q; w = v if v < w else v + 1; continue
            elif w < top:
                h = (mask >> (top - w)) - (8 if wide else 4)
                if h < v <= h + (16 if wide else 8): v -= h; w = v if v < w else v + 1; continue
            elif v & (1 << (top - 1)): w = (v + 1) & 0xff; continue
            if w < top - 1 and v & (1 << (w - 1)): v -= 1 << w
            a = (a + v) & mask; b = (b + a) & mask; out.append(sg(b if delta2 else a)); k += 1
    return np.array(out, float) / (32768. if wide else 128.)
def read(path):
    d = open(path, 'rb').read(); assert d[:4] == b'IMPM', 'not an Impulse Tracker file'; no, ni, ns, np_ = struct.unpack_from('<4H', d, 0x20); flags, = struct.unpack_from('<H', d, 0x2c); o = 0xc0 + no; ins = struct.unpack_from(f'<{ni}I', d, o); smp = struct.unpack_from(f'<{ns}I', d, o + 4 * ni); pat = struct.unpack_from(f'<{np_}I', d, o + 4 * (ni + ns)); txt = lambda b: b.split(b'\0')[0].decode('cp437').strip(); S = {}
    for i, p in enumerate(smp, 1): gvl, fl, vol = d[p + 0x11], d[p + 0x12], d[p + 0x13]; n, l0, l1, c5, s0, s1, ptr = struct.unpack_from('<7I', d, p + 0x30); S[i] = dict(name=txt(d[p + 0x14:p + 0x2e]), file=txt(d[p + 4:p + 0x10]), n=n if fl & 1 else 0, wide=bool(fl & 2), stereo=bool(fl & 4), packed=bool(fl & 8), loop=(l0, l1) if fl & 16 else None, rate=c5, ptr=ptr, cvt=d[p + 0x2e], vol=vol, gvl=gvl)
    I = {i: dict(name=txt(d[p + 0x20:p + 0x3a]), keys=[(d[p + 0x40 + 2 * k], d[p + 0x41 + 2 * k]) for k in range(120)]) for i, p in enumerate(ins, 1)} if flags & 4 else {}; use = collections.defaultdict(collections.Counter)
    for p in pat:
        if not p: continue
        size, rows = struct.unpack_from('<2H', d, p); q = p + 8; last = {}; r = 0
        while r < rows:
            c = d[q]; q += 1
            if not c: r += 1; continue
            ch = (c - 1) & 63; m = last.setdefault(ch, [0, None, None, None])
            if c & 128: m[0] = d[q]; q += 1
            k = m[0]; note = inst = vol = None
            if k & 1: m[1] = d[q]; q += 1
            if k & 2: m[2] = d[q]; q += 1
            if k & 4: m[3] = d[q]; q += 1
            if k & 8: q += 2
            if k & 17: note = m[1]
            if k & 34: inst = m[2]
            if k & 68: vol = m[3]
            if note is not None and note < 120 and m[2]: use[m[2]][note, vol if vol is not None and vol <= 64 else None] += 1
    return d, S, I, use
def audio(d, s): assert not s['stereo'], 'stereo sample'; x = unpack(d, s['ptr'], s['n'], s['wide'], s['cvt'] & 4) if s['packed'] else np.frombuffer(d, '<i2' if s['wide'] else 'i1', s['n'], s['ptr']).astype(float) / (32768. if s['wide'] else 128.); return x if s['cvt'] & 1 or s['packed'] else x - np.sign(x) * 1.
def as_heard(path, i, name=None):
    """sample i at a note (C-5 = its own pitch), or the way the song plays it most: the values, how many of them a second, the note"""
    d, S, I, use = read(path); c = collections.Counter()
    for q, u in use.items():
        for (n, v), m in u.items():
            t, k = I[q]['keys'][n] if q in I else (n, q)
            if k == i: c[t] += m
    n = [NOTE(k) for k in range(120)].index(name.upper()) if name else c.most_common(1)[0][0] if c else 60; return audio(d, S[i]), S[i]['rate'] * 2 ** ((n - 60) / 12), n
def held(x, rate): return x[np.minimum((np.arange(int(len(x) * 44100 / rate)) * rate / 44100).astype(int), len(x) - 1)]
def smooth(x, rate): t = np.arange(int((len(x) - 1) * 44100 / rate)) * rate / 44100; return np.interp(t, np.arange(len(x)), x)          # straight lines between the values, as the plugin plays a sample. Holding them adds a mirrored copy of the sound above half the rate: hiss that isn't in the sample. That is what the Crunch knob is for
NOTE = lambda n: ('C-', 'C#', 'D-', 'D#', 'E-', 'F-', 'F#', 'G-', 'G#', 'A-', 'A#', 'B-')[n % 12] + str(n // 12)
if __name__ == '__main__':
    d, S, I, use = read(sys.argv[1])
    if len(sys.argv) < 3:
        for i, s in S.items(): print(f'{i:3d} {s["name"][:26]:26s} {s["n"]:7d} at {s["rate"]} Hz, {16 if s["wide"] else 8} bit{", packed" if s["packed"] else ""}{", loop" if s["loop"] else ""}, volume {s["vol"]}/{s["gvl"]}')
        for i, u in sorted(use.items()): k = I[i]['keys'] if i in I else [(n, i) for n in range(120)]; print(f'instrument {i} {I[i]["name"] if i in I else ""}: ' + ', '.join(f'{c}x {NOTE(n)}{"" if v is None else f" vol {v}"} (sample {k[n][1]} as {NOTE(k[n][0])})' for (n, v), c in u.most_common(6)))
        sys.exit()
    i = int(sys.argv[2]); s = S[i]; x = audio(d, s); os.makedirs(sys.argv[3], exist_ok=True); f = f'{sys.argv[3]}/{i:02d}_{re.sub(r"[^a-z0-9]+", "_", s["name"].lower()).strip("_") or "sample"}'; sf.write(f'{f}_raw_{s["rate"]}Hz.wav', x, s['rate'], 'PCM_16' if s['wide'] else 'PCM_U8'); y = x[np.minimum((np.arange(int(len(x) * 44100 / s['rate'])) * s['rate'] / 44100).astype(int), len(x) - 1)]; sf.write(f'{f}_C-5_no_interp.wav', y, 44100, 'PCM_16'); print(f, len(x), 'values,', round(len(x) / s['rate'], 3), 's, peak', np.abs(x).max())
