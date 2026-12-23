# Re-check of our own kick pitch measurement (2026-12-21)

Script: `research/kick_pitch_track.py`. Data: SM Drums kick, 32 layers x 8 repeats, mono sum, one processed kit.

**Earlier claim (withdrawn):** "the kick's pitch rises from 56 to 75 Hz, about 5 semitones, because the head stretches".
It came from the strongest frequency in the first 25 ms (`measure_layers.py`). That window is too short for a tone this
low and includes the beater contact.

**What the time-resolved measurement shows** (energy-weighted instantaneous frequency, 130 Hz low-pass):

| Time after strike | Soft (layer 5) | Middle (layer 17) | Hard (layer 29) |
|---|---|---|---|
| 5-15 ms | 63.9 Hz, -1 dB | 73.4 Hz, -1 dB | 76.0 Hz, -1 dB |
| 25-40 ms | 34.9 Hz, -8 dB | 43.4 Hz, -12 dB | 48.7 Hz, -15 dB |
| 60-90 ms | 35.3 Hz, -11 dB | 39.1 Hz, -20 dB | 48.5 Hz, -22 dB |
| 130-200 ms | 33.4 Hz, -16 dB | 33.8 Hz, -28 dB | 36.7 Hz, -32 dB |

(Levels are relative to that hit's own low-frequency peak.)

- The loud part is a single short thump, about one cycle long. Its first half-cycle gets shorter with harder hits
  (about 72 Hz equivalent at layer 5, 88 Hz at layer 32). That is a shorter PULSE, not evidence of a tone gliding.
- The ring afterwards settles near 33-35 Hz for most layers, whatever the strength.
- Soft hits ring relatively MORE: the 60-90 ms part is about 11 dB below the thump at layer 5, 20-24 dB below it for
  medium and hard hits. This could be the drum or the makers' processing; one kit can't tell.
- Some real glide after the strike may exist on hard hits (frequencies between 40 and 50 Hz at 40-90 ms), but it is 15-25 dB
  down, and depends on the filter used (130 vs 200 Hz low-pass), so it can't be sized from this. Layer 32 is erratic.

**For the engine:** the strike pulse (its length and shape) carries most of this kick. Fit it as its own part, and
do not build in a large velocity-driven pitch glide on this evidence. Check Naked Drums and other kicks the same way.
