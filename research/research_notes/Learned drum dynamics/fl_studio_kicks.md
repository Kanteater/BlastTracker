# FL Studio's stock kicks (2026-12-23)

- Source: `/Applications/FL Studio 2026.app/Contents/Resources/FL/Data/Patches/Packs` (readable from the sandbox, not writable; originals untouched). About 5000 sounds.
- Format: many "wav" files are Ogg Vorbis inside a WAV wrapper (format tag 0x674F or 0x6750), so ordinary players refuse them. Others are WavPack, FLAC or plain WAV.
- `drumlab/flwav.py <folder> <out> [pattern]` converts all of them to 24 bit WAV. All 677 files with kick-like names are in `~/dev/FL Kicks` (outside the repo). Every Ogg file checked with a second decoder: same audio.
  The rest (snares!) converts the same way when needed.
- **Licence not checked.** Treat as private tests only: nothing of it goes into the repo or the plugin, and check the terms before anything learned from it ships.

## Kits with several velocities of one kick (page: `research/listen/FL Studio kicks with velocities.html`, `fl_page.py`)
"Lows gone" = time until 25-110 Hz has dropped 20 dB. Slap = 2-6 kHz in the first 11 ms against the lows.

| Kit | velocities | lows gone | slap, softest -> hardest | notes |
|---|---|---|---|---|
| Groove Bias | 12 | 50 ms | -48 -> -17 dB | every hit normalised |
| Rock (close mic) | 22 | 60 ms | -41 -> -24 | peaks -21 -> -2 dB, so loudness looks natural |
| Jayce Lewis direct 1 / 2 | 5 / 5 | 60 / 80 ms | -41 -> -14 | also overhead and room mics |
| HQ Rock | 8 | 70 ms | -46 -> -17 | room included; "kick 1" and "kick 2" are nearly the same recordings (85-100% alike) |
| HQ Metal | 8 | 100 ms | -21 -> -13 | already bright on soft hits, changes least |
| HQ Jazz | 8 | 130 ms | -45 -> -17 | |
| HQ Funk | 8 | 240 ms | -51 -> -33 | ringy |

The strength order comes from the file numbers and fits the rising slap. Not checked yet: whether a kit mixes takes or processing between layers (run `audit.py` / `stray.py` first).
Use: give each method ONE hit, untouched, and compare its guesses with the other real hits. None of these kicks was used for any setting so far.

## First test: HQ Rock from one hit, nothing adjusted
Page: `research/listen/HQ Rock kick from one hit.html` (`kit_guess_page.py`); numbers: `kit_check.py`. **User's verdict: pending.**
`OUT=placedhalf bash place.sh hqrock muffled 8:1:0 6:1:5.25 4:1:10.5` (set `hqrock24` in `kicks.py`), all defaults. No new rules were needed; 1-3% of the thump unexplained.

- "Kick 1" has the same thump as "kick 2" plus a rattling 2-5 kHz tail (up to 25 dB more, snare wires or room?). `stray.py` threw kick 1 out; only kick 2 was used, so there is ONE real take per velocity and no measure of how much real repeats differ.
- Hits 2-8 are levelled to nearly the same loudness, and FL's preset has no readable velocity ranges. Hits were ASSUMED evenly spread (12.5% steps).

Off from the real hits, dB, tone only (learned from hit 6, told 75%):

| hit | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | average of the others |
|---|---|---|---|---|---|---|---|---|---|
| guess, half setting (default) | 10.6 | 5.3 | 4.3 | 2.3 | 2.2 | 1.0 | 2.4 | 3.6 | 4.4 |
| guess, full setting | 7.9 | 4.7 | 3.9 | 3.0 | 2.7 | 1.0 | 3.1 | 4.9 | 4.3 |
| the hit itself, only turned | 13.7 | 7.4 | 6.0 | 3.1 | 2.4 | 0 | 2.3 | 4.7 | 5.6 |

Learned from hit 4 (50%): 4.4 on average (turned 5.5); from hit 8 (100%): 5.9 (turned 8.0).

What it says:
1. Half holds up on a third unseen drum: slap against the lows, hits 2-8, real -31 -28 -23 -19 -18 -19 -17, guess -26 -25 -23 -22 -20 -18 -15.
2. Right next to the learned hit there is nothing to gain over turning it up or down. The guess wins further away, in both directions.
3. The real drum isn't a straight line: hits 5-7 are nearly alike, and the softest is suddenly very dull (slap -46, guess -28).
4. Learning from a middle hit beats learning from the hardest.
5. Hard hits: the real 200-400 Hz knock grows more than guessed (7 dB short at hit 8, when learned from hit 6).
6. **Soft hits really do boom longer, the guesses don't.** Lows at 100-250 ms against the first 60 ms, hits 1-8: real -18 -27 -30 -30 -29 -33 -32 -34 dB, guess -38 -37 -37 -36 -35 -36 -36 -36. The matching only looks at the first 110 ms, so nothing corrects this. Seen in all five measured kicks too (the ring's share shrinks on hard hits). One kit so far: check it on the next ones before changing anything.

### User's verdict on HQ Rock (23 Dec 2026)
"overall, not bad for a plug-and-play", but the copy has "significant less low resonance, or rather it's resonance sounds like it's TOO low in terms of pitch, with less midbass ringing. that is very noticeable on the quiet hits when the real drum is much darker, but it's audible all the way up." Asked for 100% to 100%.

The measurements agree. Ring 110-350 ms after the hit, dB against the first 60 ms, copy at the velocity it learned from (`kit_check.py` only looks at the first 110 ms and misses all of this):

| | 60-90 Hz | 90-130 | 130-200 | centre of the ring |
|---|---|---|---|---|
| hit 6, real | -41 | -43 | -41 | 97 Hz |
| 8 ring tones, normal variation (what the user heard) | -43 | -45 | -49 | 87 |
| 24 ring tones, normal variation | -42 | -44 | -42 | 97 |
| 24 ring tones, no variation | -40 | -43 | -42 | 96 |
| hit 8, real | -43 | -41 | -39 | 121 Hz |
| 8 ring tones, normal variation | -44 | -45 | -43 | 140 |
| 24 ring tones, normal variation | -43 | -44 | -43 | 122 |
| 24 ring tones, no variation | -42 | -41 | -39 | 119 |

(With variation = the typical hit, median of 24.)

Three causes, none special to this kick:
1. **Too few tones for the low ring.** A single hit gets 8 (`ringany.py`, `BANDS`); 35-37% of the ring stays unexplained, with 24 tones 2-3%. The missing ones here were 137 and 110 Hz. `LOWTONES=24` in the environment tries more; the default is still 8.
2. **The variation makes most hits lose ring.** It moves the low ring up and down so that the AVERAGE power is right, but then the typical hit is 1-4 dB too quiet and a few ring loudly.
3. **Soft hits need a longer boom, which one hard hit can't show.** Hit 2, 70-160 ms, 25-60 Hz: the guess is 13-20 dB too quiet. Not fixed by 1 or 2; more tones even make the soft guesses slightly too high in pitch.

Page: `research/listen/HQ Rock kick, 100 to 100 percent.html`, with an extra copy (24 tones, no variation). User's verdict: pending. 24 tones leave the first 110 ms as good as before (3.6 / 0.7 dB at hit 8), but other kicks haven't been tried with it.

### The whoosh at 100% (23 Dec 2026)
**User on the 100% page:** "probably worse than the first attempt. the ringing now sounds almost too high? but kind of wooshy or noisy in a way the original drum's ring isn't". Later: "300-500 sounds plausible for where it's happening".

Found by splitting the copy into thump, ring and noise: from about 70 ms on, the NOISE layer at 320-450 Hz is 5-15 dB above the real drum. It is in all copies of this kick (8 or 24 ring tones, 75% or 100%). The thump and ring tones alone land within about 3 dB of the real drum there. Likely source (not proven): the lowest noise band is 200-400 Hz wide and gets whatever ring the tones didn't explain, spread evenly over the band.

With the noise only above 450 Hz: 220-450 Hz, 100-250 ms after the hit, goes from 64 to 84% the same wave as the real hit (hit 6: 45 to 73%).

**Other kicks.** The user doesn't remember hearing it there. 320-450 Hz against the rest of the ring, weighted like the ear, 70-250 ms, normal variation, dB:

| | real | copy | copy, noise only above 450 Hz |
|---|---|---|---|
| HQ Rock 100% | -15 | -8 | -14 |
| HQ Rock 75% | -17 | -9 | -17 |
| Unruly 100% | -13 | -7 | -10 |
| SM Drums 100% | -26 | -25 | -32 |
| JMIND 80% | -16 | -6 | -14 |
| DEMON 80% | -11 | -10 | -12 |

So: SM Drums and DEMON have no audible excess (agrees with the user), and taking the noise out would hurt SM Drums. JMIND and Unruly do have it on paper, but the user didn't notice it. The cut at 450 Hz is therefore a TEST for finding the sound, not a fix to switch on everywhere. A real fix should land at the real drum's level, and be checked by ear on JMIND and Unruly.

Page: `research/listen/HQ Rock kick, find the whoosh.html` (whoosh removed, whoosh alone). **User's verdict:** the noise alone is the sound they meant. '"guess, woosh removed" is the closet match. ring fix overcorrects the ringing too much'. So the 24 ring tones are OUT: the ring keeps its 8 tones and the normal variation (`LOWTONES` stays only as an experiment).

### The fix: narrower slices for the low noise (23 Dec 2026)
**Cause, now measured:** the lowest noise band is one even block from 200 to 400 Hz. What the ring tones leave over sits almost all at its bottom edge (from 70 ms on, 320-400 Hz is 15-25 dB below the band's total, HQ Rock hit 8), partly even below 200 Hz and leaking in through the soft band edges. The copy spread it evenly, and the matching can't see that because the band's total is right.

**Fix (`anykick.py`, `SLICES`, `slice_shares`):** the two lowest noise bands (200-400, 400-700 Hz) are split into three slices each. Their shares over time are read from the sample's own leftover, never more than the sample has there. No rule per kick. **Standard for every new copy since 23 Dec 2026** (the user: "Yes, make it standard"). `SLICED=0` in front of `anykick.py` builds the old way (difference 0.0). Copies made before are not rebuilt.

320-450 Hz, copy minus real, dB, normal variation (0-40, 40-110, 110-220, 220-350 ms):

| | before | fixed |
|---|---|---|
| HQ Rock 100% | 1 5 6 15 | 0 0 2 5 |
| HQ Rock 75% | 1 4 6 10 | 1 1 1 2 |
| Unruly | -1 3 4 7 | -1 3 1 1 |
| SM Drums | 2 -9 0 11 | 1 -11 0 1 |
| JMIND | 4 2 8 2 | 1 0 3 1 |
| DEMON | 2 4 4 6 | 2 2 1 -1 |

The first 110 ms and the guesses for other velocities are as good as before (within 0.1 dB). 220-320 Hz is not better (HQ Rock 100%: 6 -> 8 dB too loud at 220-350 ms).

Pages: `HQ Rock kick, whoosh fixed.html`, `JMIND kick, whoosh fixed.html`, `Unruly kick, whoosh fixed.html`. User's verdict: make it standard.

## Second test: Groove Bias from one hit, nothing adjusted (23 Dec 2026)
Page: `research/listen/Groove Bias kick from one hit.html`. **User's verdict:** "overall the best plug and play fit yet". The lowest velocities of the recording have "a low ringing that doesn't actually sound like the drum but rather something resonating": treat them as defective, compare hits 6-12 only. Biggest weakness: "it's missing a bit of low end thump that the original samples have, even at 100% velocity. the fit sounds a bit high-passed".
12 velocities, one take each, every hit levelled to full scale; set `groove24`. Learned from hit 9, told 75% (the same place as HQ Rock), `OUT=placedhalf bash place.sh groove muffled 9:0:5.25`. Standard engine: whoosh fix on, tom fix off. No trouble, 2.2% of the thump unexplained. Even velocity steps are an assumption again.

Off from the real hits, dB, tone only:

| hit | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | average of the others |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| guess (half, standard) | 10.9 | 10.5 | 9.9 | 7.4 | 7.4 | 7.7 | 6.2 | 5.1 | 1.2 | 2.1 | 7.2 | 4.5 | 7.2 |
| guess, full change of tone | 8.4 | 7.7 | 7.3 | 5.9 | 6.2 | 6.6 | 5.4 | 4.6 | 1.2 | 2.3 | 6.2 | 4.4 | 5.9 |
| the hit itself, only turned | 13.1 | 12.5 | 12.0 | 9.3 | 9.0 | 8.9 | 6.9 | 5.3 | 0 | 2.1 | 8.3 | 5.4 | 8.4 |

- **The real drum changes far more from soft to hard than the guess.** Slap against the lows, hit 1 to 9: real -49 to -16 (33 dB), guess -25 to -15 (10), full setting -34 to -15 (19). The real hits 1-6 look most like the guess at 5%, the softest one tried.
- HQ Rock is the same story: the softest hit suddenly very dull, and the user heard "little variation" from soft to loud. Unruly and SM Drums were best at half. Difference between the two groups: the FL kits are levelled, so nobody knows how soft their soft hits were. Either these drums change more, or their range of force is wider than the 21 dB the percent scale stands for.
- The tom fix changes nothing here (7.2 -> 7.1), so it is not on the page.
- The softest hit's lows ring longer than guessed (100-250 ms: real -20, guess -31 dB); from hit 4 on they agree. So "soft hits boom longer" holds for the softest hits only.
- Hit 11 is another round robin (64-92% alike with its neighbours) and stands out: 7.2.

All pages are dark since today (`kit_page.html`, `fl_page.py`), at the user's request.

### The missing thump (23 Dec 2026)
Measured at the same loudness, hits 6-12 only. The deep lows (40-65 Hz) are right; the first 30 ms is right too. What is missing is the BODY after the punch, 65-105 Hz from 30 to 150 ms. Guess minus real, dB, at 30-60 / 60-100 / 100-150 ms:

| real hit | guess from 8 | from 9 (the one heard) | from 10 | from 12 |
|---|---|---|---|---|
| 8 | 0 -1 0 | -5 -10 -7 | 0 -4 1 | 8 9 7 |
| 10 | 3 2 -1 | -2 -5 -9 | 3 0 1 | 11 11 6 |
| 11 | -5 -10 -8 | -12 -18 -15 | -5 -12 -6 | 2 0 -1 |
| 12 | -7 -11 -9 | -12 -19 -14 | -7 -11 -7 | 1 -1 -1 |
| average, others | -1 -2 -3 | -6 -12 -9 | -2 -5 -1 | 8 9 6 |

- **Two causes.** (1) Hit 9 happens to be the thinnest of the real hits there: 60-100 ms against its punch -32 dB, its neighbours -22 to -26. A copy can only pass on what its one hit has. (2) On this drum the two hardest hits keep far more body (-14 dB) than all the others (-22 to -32), and the muffled setting doesn't have that.
- (2) is not made into a rule: HQ Rock goes the other way (its guess for 100% had 7 dB too MUCH there), and it would be a rule from one drum.
- Learning from hit 10 (told 83%) halves the gap, tone in the first 110 ms as good as from hit 9 (hits 6-12: 5.5 and 5.5 dB; from 12: 6.3). From hit 12 the hard hits are right and everything below has too much.
- The full setting makes the lows slightly worse at 100% (all below 100 Hz -2.4 instead of -1.2 dB).
- Page: `research/listen/Groove Bias kick, which hit to learn from.html` (from 9, 10, 12; `groove@10` in `kit_guess_page.py`, `ONLY=` picks the hits). Engine unchanged. **User's verdict:** asked which guess has the right amount of thump: "From hit 10" (told 83%). So for Groove Bias the copy to go on with is `any_groove_L10_one_placedhalf.pkl`; still 11-12 dB short of body on the two hardest hits (60-100 ms), which a body knob could cover later.

## Third test: Rock (close mic) from one hit, nothing adjusted (23 Dec 2026)
Page: `research/listen/Rock kick from one hit.html`. **User's verdict:** "hit 19 sounds the closest to the original, and it's a pretty close match" (the standard engine, told 80%, nothing adjusted; preferred over hit 21 with and without the tom fix).
22 hits with their natural loudness, 20.6 dB from softest to hardest, so every hit is placed by how loud it really is (percent = 100 * (1 - dB below the hardest / 21)); no more assumed even steps. Set `rock24`, `stray.py` left nothing out. Learned from hit 19, told 80% (4.1 dB below the hardest): `OUT=placedhalf bash place.sh rock muffled 19:0:4.1`. Standard engine (whoosh fix on, tom fix off).

| copy | average miss over the other hits, dB |
|---|---|
| hit 19, standard | 4.0 |
| hit 19, only turned | 3.8 |
| hit 19, full change of tone | 5.9 |
| hit 19, tom fix | 4.2 |
| hit 21, standard | 5.1 |
| hit 21, only turned | 4.5 |
| hit 21, tom fix | 4.6 |

- **The half setting is right when the loudness is known.** Slap against the lows, hits 3 / 6 / 13 / 19 / 27: real -44 -40 -30 -25 -25, guess from hit 19 -44 -37 -30 -26 -21, full setting -55 -52 -34 -26 -18. So HQ Rock and Groove Bias, which seemed to need more, were most likely placed wrong: their soft hits were played softer than even steps say. Their numbers at low velocity should not be used to tune the setting.
- **But over the whole tone the guess is no better than the turned hit** (4.0 / 3.8). The guess takes too much out of the middle on soft hits: 400-2000 Hz is 5-12 dB too low on hits 3-12 (400-700 Hz: -11 to -1).
- **Soft hits: the lows die too fast.** 100-250 ms against the first 60: real -29 to -31 dB, guess -39 to -47. Same as heard on HQ Rock.
- **Hard hits: the ring is too low.** Strongest tone 30-120 ms on hits 21-27: real 97-116 Hz, guess 79-81, because hit 19 itself rings at 79 while its harder neighbours don't.
- **Body after the punch (65-105 Hz), hit 27: guess 9-15 dB too MUCH.** The opposite of Groove Bias, so a rule "harder = more body" would have been wrong. Between the real hits the body jumps by 10 dB and more without any order: it is hit-to-hit variation more than velocity.
- **From hit 21 the tom ring is back** (strongest tone 188 Hz below 60%, real 98-120). `STEADY=1` puts it at 96-100 Hz at every velocity, 5.1 -> 4.6 dB. So far the tom fix: clearly better on Unruly and Rock from 21, nothing on Groove Bias and Rock from 19 (4.0 -> 4.2), worse on HQ Rock by ear.
