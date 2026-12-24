"""Level of a sound by band and moment (numpy only, so both Pythons can use it)."""
import numpy as np
SR = 44100; LEAD = 441; EB = np.array([30, 60, 90, 130, 200, 300, 450, 700, 1100, 1700, 2800, 4500, 8000, 16000.]); FM = np.sqrt(EB[1:] * EB[:-1])
ET = np.array([0, 5, 10, 20, 35, 60, 110, 200, 350, 600, 1000, 1700, 2800, 4400]) / 1e3          # for looking at one sound
MT = np.array([0, 10, 30, 60, 110, 200, 350]) / 1e3; MM = np.array([5, 18, 43, 82, 150, 265]) / 1e3          # for behaviour: moments and their middles
def table(x, et=ET, floor=1e-13):
    """power by band and moment, dB. Every band is cut out softly; nothing before the strike counts"""
    n = len(x); F = np.fft.rfftfreq(n, 1 / SR); X = np.fft.rfft(x); L = np.log2(np.maximum(F, 1)); et = et[et <= (n - LEAD) / SR + 1e-6]; o = []
    for a, b in zip(EB[:-1], EB[1:]): y = np.fft.irfft(X * np.clip((L - np.log2(a)) / .15 + .5, 0, 1) * np.clip((np.log2(b) - L) / .15 + .5, 0, 1), n) ** 2; o.append([y[LEAD + int(s * SR):LEAD + int(e * SR)].mean() for s, e in zip(et[:-1], et[1:])])
    return 10 * np.log10(np.array(o) + floor)
def level(x): return 10 * np.log10((x[LEAD:LEAD + int(.08 * SR)] ** 2).mean() + 1e-14)          # loudness of a hit: its first 80 ms
