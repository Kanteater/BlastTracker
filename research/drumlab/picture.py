"""Pictures of sound: pitch (log, up) against time (right), brightness = level. Several clips side by side."""
import numpy as np
import zlib, struct
SR = 44100
def cq(x, f, cyc=7, hop=88, n=None):
    """Level (dB) at each pitch over time; the time window is a fixed number of cycles, so low tones are blurrier in time."""
    n = n or len(x); X = np.fft.fft(x, 2 * len(x)); w = np.fft.fftfreq(2 * len(x), 1 / SR); o = []
    for q in f: s = q / cyc; o.append(np.abs(np.fft.ifft(X * 2 * np.exp(-.5 * ((w - q) / s) ** 2) * (w > 0)))[:n:hop])
    return 20 * np.log10(np.array(o) + 1e-9)
def png(G, path):
    h, w = G.shape; c = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); raw = b''.join(b'\0' + G[i].tobytes() for i in range(h))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0)) + c(b'IDAT', zlib.compress(raw, 6)) + c(b'IEND', b''))
def sheet(clips, path, lo=30, hi=3000, ms=250, rng=50, cyc=7, lead=400, tilt=6., h=560, W=320, marks=(50, 100, 200, 400, 800, 1600)):
    """No text: clips left to right in the order given, white ticks on the left edge at `marks` Hz, dotted lines every 50 ms after contact."""
    f = np.geomspace(lo, hi, h // 2); n = lead + int(ms * SR / 1e3); P = []
    for x in clips:
        A = cq(x[:n + 20000], f, cyc, n=n) + tilt * np.log2(f / 100)[:, None]; A -= A.max(); G = np.clip(1 + A / rng, 0, 1)[::-1]; G = np.repeat(G, 2, 0)[:, np.linspace(0, G.shape[1] - 1, W).astype(int)]
        for q in marks: i = int(h * (1 - np.log(q / lo) / np.log(hi / lo))); G[i - 1:i + 1, :12] = 1
        for m in range(0, ms, 50): j = int(W * (lead + m * 44.1) / n); G[::6, j] = .8
        P += [G, np.ones((G.shape[0], 8))]
    png((np.concatenate(P, 1) * 255).astype(np.uint8), path)
