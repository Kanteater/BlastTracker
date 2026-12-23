"""Measure how a drum's tone changes with velocity layer, with loudness removed.

Usage: ~/dev/bp-venv/bin/python -I research/measure_layers.py <folder with RR1..RRn> [out.csv]

Each sample is trimmed to its onset and normalised to its own peak, so only
timbre is compared. For every layer it prints the mean across round robins
and the spread (std) across round robins = natural hit-to-hit variation.
"""
import sys, glob, os, re, csv
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

BANDS = [(20, 100), (100, 300), (300, 1000), (1000, 4000), (4000, 12000)]

def env_db(x, sr, ms=2.0):
    n = max(1, int(sr * ms / 1000))
    e = np.sqrt(np.convolve(x * x, np.ones(n) / n, mode="same"))
    return 20 * np.log10(e + 1e-9)

def decay_time(x, sr, drop=30.0):
    e = env_db(x, sr, 5.0)
    p = int(np.argmax(e))
    below = np.nonzero(e[p:] < e[p] - drop)[0]
    return (below[0] if len(below) else len(e) - p) / sr * 1000

def features(path):
    x, sr = sf.read(path, always_2d=True)
    x = x.mean(axis=1)
    x = x / (np.abs(x).max() + 1e-12)
    on = int(np.argmax(np.abs(x) > 0.02))
    x = x[max(0, on - int(0.001 * sr)):]
    f = {}
    # attack: 10%->90% of the 1 ms envelope's peak
    e = np.sqrt(np.convolve(x * x, np.ones(int(sr * .001)) / int(sr * .001), mode="same"))
    p = int(np.argmax(e[: int(0.05 * sr)]))
    a10 = np.argmax(e[: p + 1] >= 0.1 * e[p]); a90 = np.argmax(e[: p + 1] >= 0.9 * e[p])
    f["attack_ms"] = (a90 - a10) / sr * 1000
    # spectral centroid, early (0-30 ms) and body (30-200 ms)
    def centroid(seg):
        seg = seg * np.hanning(len(seg)); S = np.abs(np.fft.rfft(seg, 1 << 15))
        fr = np.fft.rfftfreq(1 << 15, 1 / sr); return float((S * fr).sum() / (S.sum() + 1e-12)), S, fr
    f["centroid_early"], S, fr = centroid(x[: int(0.03 * sr)])
    f["centroid_body"], _, _ = centroid(x[int(0.03 * sr): int(0.2 * sr)])
    # band balance over first 100 ms (dB relative to total)
    seg = x[: int(0.1 * sr)]; P = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 15)) ** 2
    fr = np.fft.rfftfreq(1 << 15, 1 / sr); tot = P.sum() + 1e-12
    for lo, hi in BANDS:
        f[f"band_{lo}_{hi}"] = 10 * np.log10(P[(fr >= lo) & (fr < hi)].sum() / tot + 1e-12)
    # low peak frequency (kick/snare shell pitch), early vs late
    def lowpeak(seg, lo=30, hi=300):
        P = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 16)); fr = np.fft.rfftfreq(1 << 16, 1 / sr)
        m = (fr >= lo) & (fr < hi); return float(fr[m][np.argmax(P[m])])
    f["pitch_early"] = lowpeak(x[: int(0.025 * sr)])
    f["pitch_late"] = lowpeak(x[int(0.06 * sr): int(0.2 * sr)])
    # decay to -30 dB, full band and high band (snare wires / beater noise)
    f["decay_ms"] = decay_time(x, sr)
    hp = sosfilt(butter(4, 4000, "hp", fs=sr, output="sos"), x)
    f["hi_decay_ms"] = decay_time(hp, sr)
    # noisiness: high-band energy share in first 50 ms
    f["hi_share_db"] = 10 * np.log10((hp[: int(.05 * sr)] ** 2).sum() / ((x[: int(.05 * sr)] ** 2).sum() + 1e-12) + 1e-12)
    return f

def main():
    root = sys.argv[1]
    rows = []
    for rr in sorted(glob.glob(os.path.join(root, "RR*"))):
        for path in sorted(glob.glob(os.path.join(rr, "*.wav"))):
            layer = int(re.match(r"(\d+)", os.path.basename(path)).group(1))
            rows.append(dict(layer=layer, rr=os.path.basename(rr), **features(path)))
    keys = [k for k in rows[0] if k not in ("layer", "rr")]
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["layer", "rr"] + keys); w.writeheader(); w.writerows(rows)
    layers = sorted({r["layer"] for r in rows})
    print(f"{os.path.basename(root)}: {len(layers)} layers, {len(rows)} files.  mean (±RR std)")
    short = {"attack_ms": "atk ms", "centroid_early": "cent0", "centroid_body": "centB", "pitch_early": "f0 early",
             "pitch_late": "f0 late", "decay_ms": "dec ms", "hi_decay_ms": "hiDec", "hi_share_db": "hi dB",
             "band_20_100": "<100", "band_100_300": "1-3h", "band_300_1000": ".3-1k", "band_1000_4000": "1-4k", "band_4000_12000": "4-12k"}
    print("layer " + "".join(f"{short[k]:>15}" for k in keys))
    for L in layers[:: max(1, len(layers) // 8)] + ([layers[-1]] if (len(layers) - 1) % max(1, len(layers) // 8) else []):
        sub = [r for r in rows if r["layer"] == L]
        print(f"{L:5d} " + "".join(f"{np.mean([r[k] for r in sub]):8.1f}±{np.std([r[k] for r in sub]):<6.1f}" for k in keys))

main()
