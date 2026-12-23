# One sample in, a playable kick out (23 Dec 2026)

First test on a sound that isn't one of the measured drums: **"BassDrum 6", sample 1 of JMIND.IT**.
Page: `research/listen/JMIND kick, two kick settings.html` (not in git). **User's verdict on the first copy:** the muffled setting is the better fit, but in the mids the sample dips and then rises ("darker then brighter") while the copy only falls, which makes the copy sound more like a real kick than the sample. Second copy: see "Second try" below, not yet heard by the user.

## The sample
- 8-bit mono, 4076 points at 13150 Hz = 0.31 s, no loop. The song always plays it at C-5, full volume, 270 times.
- Exported like the .modifier samples (`itkick.py`): `out/jmind/01_bassdrum_6_raw_13150Hz.wav` (own rate, 24 bit, value / 128) and `..._C-5_no_interp.wav` (48 kHz, no interpolation). Same recipe on samples 8 and 34 gave files identical to the ones GuitarPIG already had.
- The copy is learned from the no-interpolation file, so its 8-bit crunch is included.
- Recorded far too hot: flat tops from about 24 to 77 ms. Pitch falls from about 122 Hz (10 ms) to 58 Hz (40 ms on). A tiny tick sits 4-5 ms before the strike; the copy leaves it out.

## Kick settings (the user's idea)
"This is a muffled kick" -> the sound comes from the sample, the behaviour from the setting. `anykick.borrow(kind)`, saved as `out/kicks/behaviour_<kind>.pkl`:
- **open** = first kick (anechoic). **muffled** = Big Rusty, dampened.
- Holds: contact time rule, level change per band and moment against force, how the bend shrinks with force (0.74 open, 0.40 muffled), hit-to-hit variation.
- Variation is the first kick's in BOTH: Big Rusty's takes were picked to be nearly alike.
- Biggest differences, softer hits: open loses its top faster (13 dB softer: about -45 dB against -34 around 6-8 kHz in the burst), muffled keeps more of the low-mid fade (110-200 Hz tail -6 against -17).
- Each setting rests on ONE drum, quirks included. More kicks per type would make them fairer.

## What had to be added to the engine
1. **A bend with its own fall time** (`fall` in `engine.body`). On real drums the pitch follows how loud the head rings. Here the bend fades about three times faster than the tone does. Without this, the fit faked the drop with many fading tones: a near-perfect hard hit, but soft hits kept the whole drop and the bend control did nothing.
2. **A clipper** (`overdrive.py`): a clean bending thump pushed into a hard limit. Fading tones can't make a wave that stays flat and then drops. Two to six tones explain it (58 Hz and about 195 Hz), and nine starting points agreed. Softer hits then clip less by themselves: only about the top 3 dB clips.
- One hit can't show how the bend shrinks with force (0.74, 0.40 and free all fitted equally well), so the setting supplies it (`swap_curve`, the hard hit stays the same).

## Results
- Hard hit against the sample: about 1 dB off on average in every band (worst single moments 2-3 dB). Waves 95-98% alike below 200 Hz, 79-88% at 200-400 Hz, about 40% at 400-900 Hz.
- Soft hits do what the setting asks within about 1-2 dB, except the very top of the softest hits (3-11 dB too loud, but 40 dB or more under the rest) and 200-400 Hz in the burst of soft "muffled" hits (6-12 dB too loud).
- There are no real soft hits of this drum to compare with. Whether they are believable is for the ear only.
- Rusty and first-kick copies render exactly as before (difference 0).

## Scripts
`bash anysound.sh <wav> <name> <start ms> <clip|clean> "<page title>"`: about a minute, everything including the page. Checked from scratch: same quality, though the fit isn't identical every time.
Parts: `itkick.py`, `onesample.py`, `thump.py ... fall=68 start=73 upto=900`, `overdrive.py`, `ringany.py`, `anykick.py one <name> <open|muffled> <out>`, `cmpone.py`, `setting_check.py`, `one_page.py`.

## Second try: the lo-fi chain (`hot.py`)
Page: `research/listen/JMIND kick 2, dip and rise.html` (sample, new copy, earlier copy; also mids only, and the decimator at four settings).

**Why the sample dips and rises.** It was recorded so hot that the thump pins the wave at the limit until about 77 ms. While it is pinned, no hiss gets through. When it lets go, the hiss is suddenly there: brighter. The first copy added clean hiss after the clipper, so nothing choked it. It also had 5-10 dB too much at 240-700 Hz around 80-150 ms, mostly from its broad hiss layer, which covered the rise.

**What changed.** Thump, ring and hiss are summed, then clipped, then decimated together (`anykick.lofi`, on when a patch has `lofi = (rate, bits)`). Learned again through that chain:
1. `lift`: the flat tops hide the real wave, so the model fills them in; the ring is fitted on that.
2. `polish`: all tone sizes at once, equal to the sample where the wave is free, at least up to the limit where it is pinned.
3. `learn`: the hiss is adjusted until the OUTPUT of the chain matches. No hiss below 700 Hz until 45 ms after the last flat top. The bands above half the sample rate are off: the decimator makes them.
4. `set`: open or muffled behaviour as before, but the hard hit is left exactly as learned. Each setting learns the hard hit itself, because their bend rules differ.

**Hard hit against the sample** (muffled setting):

| | earlier | new |
|---|---|---|
| tone of the mids over time, 20-200 ms, off by | 0.53 octaves | 0.21 (open setting 0.16) |
| tone of the mids at 28 / 76 / 92 ms (sample 410 / 1928 / 1859 Hz) | 451 / 1322 / 1216 | 485 / 1935 / 1556 |
| gaps in the hiss while pinned (sample 34 dB) | 8 dB | 35 dB |
| level in fine steps, 200 Hz-12 kHz, off by | 4.6 dB | 3.9 dB (chance alone gives about 2.9) |
| waves alike, 200-400 / 400-900 Hz | 79 / 41% | 90 / 64% |

**The decimator (the user's idea).** It does not make the swoop: 0.21 without it, 0.20 with it. It makes the grit: everything above 6.6 kHz in this sample is mirror images from the low sample rate, and with it the top matches within 1-2 dB. Bits hardly matter here: 8 and 16 measure the same.

**Still off:** too dark at 12 ms (1144 against 1602 Hz). 300-450 Hz is 6 dB too loud in the first 10 ms. 200-300 Hz is 5-8 dB too quiet after 100 ms and at 40-60 ms.

**Soft hits** (the user: match the hard hit, see what happens): nothing clips below about -3 dB, so the choking and the rise shrink as hits get softer. The mids end up darker for longer, and the late hiss stays.

**The fit varies from run to run.** The copy on the page is the best of about a dozen variants. The script from scratch gave 0.33 (muffled) and 0.30 (open) with the right start, and in that run the earlier recipe gave 0.31 on this measure, so "0.53 to 0.21" flatters the change. The hiss gaps are the steadier proof: 8-9 dB with the old recipe every time, 26-36 dB with the new one. To do if this chain is kept: fit several times and keep the best.

One command: `LOFI="13150 8" bash anysound.sh <wav> <name> 4.29 clip "<page title>"` (about 70 s). The start matters: with 0 the tick is included and the result is worse. Checks: `mids.py <name> <copy> ...`.

## Next, once the user has listened
- Fair test: a real kick neither setting has seen (Unruly 20"), one hard hit in, compared with its real soft hits.
- Knobs on top of the setting: how fast soft hits get dull, how much fade they keep, open to muffled blend, variation.
