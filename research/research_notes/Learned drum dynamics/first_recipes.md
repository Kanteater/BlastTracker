# First recipes: sounds built from scratch, played like drums (24 December 2026)

Code: `research/recipe/`. Page: `research/listen/First recipes.html` (not in git). The user's first reaction: "wait, this is awesome". Everything below is measurement.

## What it is
- **Recipe** = up to ~50 tones (pitch, loudness curve, fade, share of the bend), 30 noise bands with loudness curves (new noise every hit), one strike. `engine.py` plays it; no recording is used.
- **Fitter** (`fit.py`): measure, add tones, nudge everything, drop tones that don't earn their place, repeat. Three different starts, best score wins. No rule in it names a drum.
- **Behaviour** (`measure.py`, `behave.py`): how much each pitch range changes with strength at each moment, measured on other real drums. Rock, SM Drums, Groove Bias and the test snare were kept out of that.
- **Handles**: tune, size, ring, bend, strike hardness, noise, square waves, several strikes, parts swapped between recipes.

## How close to the one hit it learned from (average miss, 13 bands x moments)
| Sound | Tones | Miss, dB | One fresh hit, dB |
|---|---|---|---|
| Groove Bias kick, hit 10 | 47 | 1.1 | 1.5 |
| SM Drums kick, layer 27 | 28 | 0.7 | 1.0 |
| Rock kick, hit 19 | 27 | 1.1 | 1.5 |
| Birch snare 14x8, layer 7 | 24 | 1.1 | 1.8 |
| Explosion | 12 | 2.3 | 2.4 |

## Does one hit predict the drum's other hits? (tone only, dB of miss, lower is better)
| | Recipe | Recording only turned up/down | Old kick engine | Overlay | Another real hit of that strength |
|---|---|---|---|---|---|
| SM Drums kick | **3.0** | 3.7 | - | 4.6 | 0.8 |
| Groove Bias kick | **3.6** | 4.1 | 3.9 | 6.5 | - |
| Rock kick | 2.9 | 3.0 | 3.7 | 4.6 | - |
| Snare | 2.5 | 2.5 | - | - | 1.3 |

- The gain is in the soft hits: SM Drums 20 dB down, about 4-5 dB of miss against 7-8.
- **Rock hardly changes its tone with velocity** (the user heard this first; measured: above 1 kHz a third to two thirds of what other muffled kicks do). A bad drum to judge behaviour by. SM Drums and Groove Bias are the better test.
- The snare does not change its tone with velocity either, so "only turned" is already right there.
- Still far from real hit against real hit.

## Added on the way
- **Stress test in the fitter**: from the third round on it also plays the recipe softer and harder, and anything that jumps out which wasn't in the recording costs points. Without it, tones hid behind each other: Rock scored 3.6 before and 2.9 after, snare 2.9 and 2.6, for almost the same closeness.
- **Every noise band builds up at its natural speed** (deep bands can't start at once).
- **A longer strike keeps the same blow**, spread over more time. Before, the snare with a soft beater became a 14 Hz rumble.
- **A soft beater swallows more the higher it gets.** Before, it only made the snare quieter.

## Known weak spots
- Explosion, first 20 ms: 5-15 dB too loud from 60 to 700 Hz.
- Groove Bias, softer hits: 8-12 dB too loud at 200-450 Hz in the first 60 ms.
- SM Drums, softer hits: 7-8 dB too quiet at 130-200 Hz in the first 30 ms.
- The explosion has no real soft or hard hits, so only ears can judge its behaviour.

## Speed
Short sounds on the processor, three starts side by side: 1.5 to 2.5 minutes. Explosion on the GPU: 45-80 s per start, one after another. **Never several GPU fits at once** (27 s alone, 87-99 s each with three).

## Run it
`targets.py` (bp-venv) → `measure.py` (bp-venv) → `fits.sh 5 50 <names>` → `all.sh <names>` (guesses and checks) → `render.py` (modifier-venv) → `page.py` (bp-venv).

# The JMIND kick (24 December 2026)
Page: `research/listen/JMIND kick from a recipe.html`. **User's verdict:** "this is working remarkably well for kicks, including the single-sample jmind". Same fitter, no clipper, no decimator, nothing set for this sample except its start (4.29 ms, to skip the tick) and "muffled kick at 80%".

- 17 tones, about 15 s of fitting on the processor. One fresh hit is 1.6 dB off the recording.
- **The mids go darker, then brighter, as in the sample** (centre at 25 / 55 / 76 ms: sample 460 / 723 / 2021 Hz, three fresh hits 511-1184 / 1330-1883 / 1381-1868). The old engine never managed the rise. The dip is still a bit shallow: hiss 4-6 dB too loud from 20 to 35 ms.
- 100% comes out much spikier than the sample (peak 12 dB over the level, the sample 5). There is no finish stage (clipping) yet to hold it.

Three general things came out of it. The five sounds above were fitted before them:
1. **Cut-off samples** (`single.py`): a sample still sounding when its file ends is fitted only up to there, and the recipe rings out by itself. Before, the fitter built the sudden stop and put a 9 dB bump in front of it.
2. **Rumble under 20 Hz is removed first.** It was two thirds of this sample's tail. Without it the start with a real pitch bend (about 130 to 57 Hz) got the best score, not one that fakes the drop with separate tones.
3. **The stress test also punishes what drops out**, not only what jumps out. Before, this kick lost about 12 dB of its first 20 ms at 8 dB softer, because its tones only added up at the recorded strength. Now it stays within 2 dB of the sample. SM Drums and Groove Bias never had the problem.

Any other single sound: `single.py <wav> <name> [start ms]` -> `fits.sh 5 50 <name>` -> `solo.py <name> "<behaviour>" <percent>` -> `solo_page.py <name> "<title>"`. About a minute.

# The DEMON kick (24 December 2026)
Page: `research/listen/DEMON kick from a recipe.html`. The user hasn't listened yet. A synth kick, nearly a square wave, sliding from about 320 to 33 Hz. The user: if it holds up here, snares are next.

- **As the fitter was:** one fresh hit 1.5 dB off, but the slide was faked by 20 tones handing over to each other, so a pitch-drop handle did next to nothing.
- **Now:** 17 tones, one hit 1.4 dB off, 98% of the wave under 300 Hz, one real slide (315 to 32 Hz). Without the drop it stands still at 28-32 Hz.

What was wrong, none of it special to this kick:
1. The pitch drop could only be a drum's (exponential). Now there is a **freely drawn curve** on top (`b` in the recipe). Old recipes play exactly as before (difference 0.0).
2. The measuring step stopped listening partway through sounds with a big slide, and ignored anything resting under 30 Hz. The tone picker had the same fault and listened for a sliding tone only around its resting pitch. Both now follow the tone down.
3. The stress test's noise estimate was zero just before the strike, and it punished honest slides. Fixed.

**Did the real drums get worse? No** (one hit predicts the others, dB of miss): SM Drums 3.0 -> 2.6, Groove Bias 3.6 -> 3.5. SM Drums is a little less close to its own hit (one fresh hit 1.0 -> 1.3). Rock, the snare and the explosion are not refitted yet; the recipes the first page was made from are in `out/recipe/v1/`.

**Open question for the user:** should the pitch drop shrink on softer hits, as on a real drum (at 20% this kick then starts near 145 Hz instead of 315), or stay the same, as on a drum machine (`follow=0`)? The page has both.

## Clipping and crunch, and the pitch drop switch (2026-12-24)

The user on the demon kick: "mainly missing the clipping and crunch". And: likes soft hits both with and without the shrinking pitch drop, so it becomes a **switch** (`hit(follow=1 or 0)`).

**The finish comes after the fit and is never part of it** (the user's suggestion, confirmed by measuring). `engine.finish`: old-sampler steps, hard ceiling, rounding. `single.py` reads ceiling, rate and bits from the file into `<name>_fin.npz`; `behave.dress(r, name, drive=, crunch=)` puts them on. Handles: `drive` (dB into the ceiling), `crunch` (times coarser), `clean`.

Tried first: letting the fitter work through a fixed finish, so that it finds the sound before the clipper.

| demon, one hit | off the sample | three fits disagree about the clean sound |
|---|---|---|
| fitted clean, no finish | 1.4 dB | 1.2 dB |
| fitted clean, finish afterwards, drive 2 dB | 2.0 dB | (the same clean sound) |
| fitted through the finish | 2.1 dB | 3.4 dB, one with a swell the sample doesn't have |

jmind: 1.3 clean, 1.6 with the finish afterwards at 1 dB, 2.6 fitted through it (far too much over 3 kHz). The wave matched better at 200-2000 Hz when fitted through the finish (demon 60-85 % against 26-69 %), so it is not hopeless, but clipping hides what was under it 63 % of the time. The experiment is kept in `out/recipe/fit_through_finish.patch` (not in git), its recipes in `out/recipe/through/`.

Best drive is 1-2 dB for both kicks; there the wave touches the ceiling as often as in the samples (demon 34-39 % against 34 %, jmind 9 % against 7 %). The page uses 1.5.

**Known limit:** the clean recipe of a clipped sample is not really clean. The buzz of the clipping is in its tones and noise, and stays when the finish is off. Taking it out (fewer tones over about 300 Hz, or a "declip" handle) is open.

jmind was refitted with the current fitter: 17 -> 25 tones, 1.6 -> 1.3 dB, soft hits within 1.6 dB of the earlier ones in every band (`jmind_before.npz` = the version on the JMIND page). The old recipes play exactly as before. Page: `finish.py <name> <behaviour> <percent>`, then `finish_page.py`.

**The fizz rang on (same day, heard by the user on jmind).** Rounding to 8 bits leaves a hiss and buzz at one fixed level. The samples stop before it is ever alone, but a recipe rings out, and the fizz stayed: 400-500 ms after the strike the highs (2.5-11 kHz) were 8 dB too loud on jmind, 11 on demon, 16-17 on soft hits, 40 on a clean real kick. Now the rounding step follows the level of the sound, so the fizz stays the same distance under it at every moment, as it already did for soft hits. The tail is within about 1 dB of the clean recipe's on both tracker kicks, and the closeness to the samples is unchanged (demon 2.0, jmind 1.7 dB). An old sampler's gritty 8-bit tail is gone with it; if somebody wants it, it could be a switch.
