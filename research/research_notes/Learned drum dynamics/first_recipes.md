# First recipes: sounds built from scratch, played like drums (24 December 2026)

Code: `research/recipe/`. Page: `research/listen/First recipes.html` (not in git). Nobody has listened yet; everything below is measurement.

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
