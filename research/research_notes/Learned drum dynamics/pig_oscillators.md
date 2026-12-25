# GuitarPIG's filterbank oscillators on non-guitar sounds (23 Dec 2026)

**The user's idea:** "i really want a more robust engine that can handle different sounds, something closer to pig's filterbank-driven oscilators combined with the drum-specific stuff to creating tansients, etc." Proof of concept: the explosion through PIG. Page: `research/listen/Explosion through PIG.html`. **User's verdict: pending.**

## How
`pigrun.py` calls GuitarPIG's existing offline renderer (`notes/pitchlab/bin/plugrender`) with the settings of its own resynthesis test (`pigan_fullrender.sh`): one sine oscillator per tracked partial, no dry signal, no splicers, no attack helper, no shift, look-ahead on. Nothing in GuitarPIG was changed. 15% of one core.

- PIG's bands span 45 Hz - 16 kHz. Presenting the file at 4 x speed and slowing the result down moves them to 11 Hz - 4 kHz: that supplies what is below 60 Hz.
- Normal band width is better here than Fine (10 ms levels 5.8 against 6.8 dB off). The other switches make no difference.

## Results (level per band against the original; 19 bands, 20 Hz - 16 kHz)
| version | 10 ms steps, dB off | 100 ms steps | first 30 ms of the strike |
|---|---|---|---|
| kick engine | failed (99% unexplained) | | |
| PIG as it is | 6.1 | 3.6 | 6.7 |
| PIG + deep lows | 5.1 | 2.8 | 6.1 |
| PIG + noise + sharp strike | 4.1 | 1.2 | 4.8 |
| shaped noise only | 4.9 | 1.7 | 4.7 |

- Two different noises with identical curves are themselves about 4.5-5 dB apart at 10 ms, so that column cannot go much lower for a sound like this; the 100 ms column says more.
- From 45 Hz up PIG is only 2-6 dB too quiet in every band.
- Weak: the crack starts about 10 ms early and is smeared (look-ahead bands), and above 5.6 kHz single tones stick out (15 dB over the band's mean, original 10.6).
- In the combined version about half of the energy is noise fill (35-60% up to 4 kHz, 60-80% above).

## What this does and doesn't prove
- Proves: PIG's bank + oscillators can follow a sound with no pitch at all, and oscillators + noise + a known strike time beat either alone on the slower measure.
- Doesn't prove: that it works as an INSTRUMENT. PIG was following the recording live. A drum engine needs its oscillators' curves (pitch and level over time) and the noise curves stored once as a recipe, then played back changed: velocity, pitch, bend, length, variation. That is the next proof.
- For an explosion, noise alone measures nearly as well: this is the easiest case for noise and the hardest for oscillators. A sound with pitch (tom, bell, 808, metal hit) should show the oscillators' worth.
- Known approach in open literature (sines + noise + transients).

## PIG's method stays out of BlastTracker (user's decision, 23 Dec 2026)
The user wants the robust engine "without using the actual pig system", because of an active patent. Not legal advice; claims of the Eventide patent have NOT been read by us.

- **Eventide US 12,689,866** (filed Dec 2023, granted July 2026, notes in `GuitarPIG/notes/PolyPitch_Filterbank_Brief.md`): its published summary describes narrow bands -> each band's momentary level and frequency -> a bank of sine oscillators. `pigrun.py` / `pig_page.py` are a one-off experiment, never part of the engine.
- **Free by age:** a bank of oscillators (additive synthesis); filter bank -> level and phase per band (phase vocoder, Flanagan and Golden 1966); sines plus filtered noise (Stanford US 5,029,509, filed 1989, expired by date).
- **The live one to steer around for drums is Roland US 11,127,387** (`products_and_patents.md`): sine envelopes AND a stored leftover, for TWO OR MORE strike conditions, picked by the hit. So: one recipe per sound, no tables per velocity, noise made from curves (never a stored leftover), velocity handled by computed rules.
- We don't need what PIG solves (following a live signal with low delay): a drum sound is analysed once, in advance, by FFT peaks or our own damped-tone fitting.
- A patent attorney before any sale.
