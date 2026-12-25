# One sample in, a playable kick out (23 Dec 2026)

First test on a sound that isn't one of the measured drums: **"BassDrum 6", sample 1 of JMIND.IT**.
Page: `research/listen/JMIND kick, two kick settings.html` (not in git). **User's verdict on the first copy:** the muffled setting is the better fit, but in the mids the sample dips and then rises ("darker then brighter") while the copy only falls, which makes the copy sound more like a real kick than the sample. Second copy: see the second and third try below.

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

## Second try, dropped: learning the drum again through the clipper
Commit `0982e0e` (`hot.py`) has it. Thump, ring and hiss were relearned so that the clipped, decimated result matched the sample. The hard hit came very close (mids off by 0.21 octaves instead of 0.53).
**User's verdict: "very weird and warbly" on everything but the hardest hits.** Most likely cause: a patch of 200-450 Hz hiss, added to fill the hard hit's tail, which the kick setting then turned up on soft hits. At 120-150 ms, against the hit's peak:

| | old muffled copy | relearned |
|---|---|---|
| hardest | -45 dB | -45 dB |
| 6 dB softer | -52 | -40 |
| 12 dB softer | -56 | -39 |
| 19 dB softer | -53 | -34 |

**Lesson:** whatever only exists because of the clipping must not be put into the drum. Always listen to and measure the soft hits, not just the hit that was matched.

## Third try, the user's idea: old copy, clipping and decimation as an effect at the end
`anykick.crush` (on when a patch has `crush = (ceiling, rate, bits)`), set by `crush_fit.py`. Page: `research/listen/JMIND kick, old copy plus clip and decimate.html`. **User's verdict:** "the mid decay is definitely still not the same. the copy clearly falls where the sample rises. but let's leave it for now."
- The drum itself is the first copy, untouched. Rate and bits are the sample's own (13150 Hz, 8 bits). The one thing chosen is the ceiling: 0.92 of the thump's flat top, where the hiss is choked as deeply as in the sample.
- **Why the sample dips and rises:** it was recorded so hot that the thump pins the wave until about 77 ms and no hiss gets through. When it lets go, the hiss is suddenly there.

| hard hit | sample | old, muffled | with effect, muffled | with effect, open |
|---|---|---|---|---|
| gaps in the hiss while pinned | 34 dB | 8 | 34 | 34 |
| centre of the mids at 68 ms | 986 Hz | 1276 | 575 | 668 |
| at 76 ms | 1928 Hz | 1322 | 1204 | 1262 |
| at 84 ms | 1728 Hz | 1149 | 1046 | 1473 |
| mids off, 20-200 ms | | 0.54 octaves | 0.61 | 0.61 |

- So the effect makes the dip and the jump back up, but the dip is too deep and the rise stops short. The average error gets slightly worse, not better. After about 80 ms nothing clips, so what you hear there is the old drum, which has more low mids in its fade than the sample. No clipping or decimation can change that.
- Also too dark at 12 ms (634 against 1602 Hz).
- **Soft hits are the old drum.** At 3 dB below the hardest, 3% of the first 80 ms is clipped; from 6 dB down, none. Lows and mids change by 0.5 dB at most. The decimator dulls 2-6 kHz by about 1 dB and adds its own grit above 6.6 kHz.
- From scratch: same choking, same pattern (mids 0.49 -> 0.58 muffled, 0.36 -> 0.53 open).

One command: `CRUSH="13150 8" bash anysound.sh <wav> <name> 4.29 clip "<page title>"`. The start matters: with 0 the tick is included and the result is worse. Checks: `mids.py <name> <copy> ...`.

## Next, once the user has listened
- Fair test: a real kick neither setting has seen (Unruly 20"), one hard hit in, compared with its real soft hits.
- Knobs on top of the setting: how fast soft hits get dull, how much fade they keep, open to muffled blend, variation.
