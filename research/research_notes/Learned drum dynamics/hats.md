# Hi-hats: what the recordings show, and proposed settings (24 December 2026)

Measured only. Nothing in the engine was changed, and nobody has listened to any of this yet.

**In short:** hats hardly change their tone with strength; a softer hit is mostly just quieter, with a little less at the very top. What matters is how far open they are. A closed hat is close to hiss. An open one is hundreds of steady high notes that come back on every hit, which the engine's fresh noise can't make.

## What it rests on
| Kit | Openings | Strengths x takes | Range | Note |
|---|---|---|---|---|
| Dynamic Percussion | closed, semi, open | 3 x 10 closed, 3 x 5 the others | 25-29 dB | echo-free room, played by hand |
| Big Rusty (Sabian HHX Evolution) | tight to open, pedal | 4-8 x 4 | 12-17 dB | in a room; closed and loose are uneven between layers |
| Unruly Drums (another Sabian) | tight to open, pedal | 6-7 x 4 | 19-29 dB | in a room |
| Naked Drums | tight to open | 3 x 10 | 0-1 dB, so **levelled** | only for equal hits and hiss or notes |
| SM Drums (**private tests only**) | tight, loose, open, pedal | up to 49 x 6 | 19-24 dB | a cross-check, not in the settings |

Naked Drums' pedal files are silent on the direct mic. Frankensnare has no hats. The first three kits' levels rise with the strength and look natural, but the files can't prove it (their background is about the noise of 16-bit files).

## Soft to hard (`hats_measure.py`, `hats_summary.py`; extra dB beyond loudness, per 10 dB softer; echo-free / Rusty / Unruly)
| | 0-10 ms | 60-110 ms |
|---|---|---|
| Closed and tight, 0.7-8 kHz | -0.3 to +3.3 | -3.0 to +1.4 |
| Closed and tight, 8-16 kHz | -2.3 / -2.5, -4.2 / -1.6, -2.5 | -5.8 / -3.2, -3.2 / -2.1, -1.7 |
| Open, 0.7-4.5 kHz | +0.2 to +2.5 | -0.5 to +3.0 |
| Open, 8-16 kHz | -0.3 / -3.8 / -8.9 | -0.3 / -4.0 / -8.9 |

- Compare a tom's or snare's click: -5 dB and more. Only the top band (8-16 kHz) loses, about 2-4 dB on most hats, and on open hats the kits disagree completely.
- Under 700 Hz soft closed hits are relatively louder (+2 to +4). There is little sound there, and stand or room noise may play in.

## Attack and sustain
Time until the sound is 20 dB down, hard hits, ms:

| 4.5-8 kHz | Tight | Closed | Loose | Quarter | Half | Open |
|---|---|---|---|---|---|---|
| Rusty | 81 | 146 | 309 | 527 | 713 | 591 |
| Unruly | 141 | 286 | 1249 | 1342 | 876 | 665 |
| Echo-free | | 72 | | | 380 (semi) | 1388 |

- **Opening the hat makes it 4-9 times longer by "loose".** Past half, Rusty's and Unruly's highs get a little shorter again.
- **Every band fades in two or three stages.** Rusty open, 4.5-8 kHz: 75 dB/s in the first 60 ms, then 27, then 16. Rusty tight, 8-16 kHz: 268, 141, 99.
- On open hats the highs fade faster than the middle: 25-27 against 8-10 dB/s (Rusty and Unruly, 8-16 kHz against 0.7-4.5 kHz, after 300 ms). The echo-free one fades evenly, 13-14.
- **Strength changes the fade little, and not the same way everywhere.** 8-16 kHz, 60-300 ms, hard to soft: echo-free closed 210 to 165 dB/s, Rusty closed 135 to 112, tight 141 to 134, but Unruly closed 93 to 138. No rule proposed.

## Hiss or notes?
Steady lines in 1.2 s of ringing, counted only if an equally hard hit has them too (`hats_lines.py`), and their share of the energy:

| | 0.7-1.7 kHz | 1.7-4.5 | 4.5-8 | 8-16 | All bands from 200 Hz |
|---|---|---|---|---|---|
| Rusty open | 73, 95 % | 188, 99 % | 172, 97 % | 272, 97 % | 734 lines |
| Unruly open | 50, 86 % | 132, 81 % | 144, 86 % | 220, 81 % | 576 |
| Echo-free open | 36, 78 % | 100, 74 % | 132, 68 % | 160, 40 % | 436 |
| Naked open | 32, 59 % | 109, 67 % | 122, 61 % | 153, 43 % | 427 |
| Plain hiss, same color and fade | 0-2 | 0-2 | 0-1 | 0-2 | |

SM's open hat (private) agrees: 640 lines, 84-91 %. The counts are a lower limit, since neighbours closer than about 2 Hz count as one.

- **Snare wires are the opposite:** above 1.7 kHz plain hiss, new on every hit (alike by 0.00-0.02). Fine lines of equal open hits are alike by 0.5-0.8 on Rusty and Unruly, 0.3-0.5 on the echo-free kit.
- **Closed and tight hats lie close to hiss** above 700 Hz (0-1.5 dB from it on most, up to 2.9 on Unruly closed), alike by 0.03-0.45. They are over too soon for lines to stand out.
- Wires also come in 9-14 ms late (see `snares.md`); a hat starts at once.

## Equal hits (dB of spread, the trend with strength taken out)
- Closed and tight: 0.4-1.8 in the first 110 ms, up to 3.3 after 200 ms. Half open and open mostly 0.6-2.8. Unruly open 2.3-4.8 above 4.5 kHz.
- Bands are mostly independent (neighbours alike by -0.11 to 0.44, mostly about 0.1), as on snares and toms. The fade varies by 2-19 % closed, mostly 10-70 % from loose to open. The foot probably moved a little too; that can't be told apart.
- Snare wires vary less while they sound: 0.3-0.6.

## Does a present behaviour fit?
Average miss in dB, soft hits foretold from a hard one, more than 6 dB softer, first three kits, all openings and pedal:

| Volume only | Muffled kick | Open kick | Snare | Even snare |
|---|---|---|---|---|
| 3.7 | 8.6 | 11.7 | 4.4 | **3.6** |

New settings, the kit being foretold left out: closed 3.2 (volume only 4.2 on the same hats), half open 2.6 (3.0), open 3.6 (3.5, so **no gain**). Never use a kick behaviour for a hat.

## Proposed settings
Extra dB per 10 dB softer, straight. `measure.py` stores dB per dB with the sign turned: divide by -10. Under 200 Hz: 0.

**closed hat**
| Hz | 0-10 ms | 10-30 | 30-60 | 60-110 | 110-200 | 200-350 |
|---|---|---|---|---|---|---|
| 200-300 | 3.0 | 3.5 | 4.5 | 3.0 | 3.8 | 4.8 |
| 300-450 | 1.1 | 3.0 | 4.0 | 2.6 | 1.9 | 2.2 |
| 450-700 | 1.8 | 2.5 | 2.8 | 2.6 | 2.0 | 3.4 |
| 700-1100 | 1.8 | 2.0 | 1.5 | 0.5 | 1.3 | 2.4 |
| 1100-1700 | 1.6 | 1.5 | 0.9 | 0.5 | 2.3 | 3.6 |
| 1700-2800 | 1.1 | 0 | -0.1 | 0 | 1.1 | 2.5 |
| 2800-4500 | 1.7 | 0.1 | 0 | -0.2 | 0.7 | 1.9 |
| 4500-8000 | 0.6 | 0 | -0.2 | 0 | 0.7 | 1.5 |
| 8000-16000 | -2.5 | -2.0 | -2.8 | -3.3 | -1.6 | 0 |

**half open hat**
| Hz | 0-10 ms | 10-30 | 30-60 | 60-110 | 110-200 | 200-350 |
|---|---|---|---|---|---|---|
| 200-300 | 0 | 0.3 | 0 | 2.0 | 2.3 | 1.3 |
| 300-450 | 0.1 | 0 | 0 | 1.6 | 1.5 | 0.3 |
| 450-700 | 1.9 | 2.2 | 1.9 | 2.4 | 1.8 | 1.4 |
| 700-1100 | 2.2 | 1.3 | 0.6 | 1.4 | 1.4 | 0.5 |
| 1100-1700 | 1.8 | 1.5 | 1.3 | 1.6 | 1.7 | 0.8 |
| 1700-2800 | 1.2 | 1.0 | 1.4 | 1.6 | 1.2 | 0.3 |
| 2800-4500 | 1.9 | 0.5 | 0.2 | 0.4 | 0.5 | 0 |
| 4500-8000 | 0.3 | 0 | -0.1 | 0 | 0 | -0.1 |
| 8000-16000 | -2.5 | -2.3 | -2.0 | -1.6 | -1.2 | -0.9 |

**open hat:** volume only (or "even snare"). If the top should soften, -3 in 8-16 kHz at all moments is the average of three kits that say 0, -4 and -9.

Equal hits, all hats: bands independent, about 1 dB, the fade 5-10 %.

**Pedal:** no setting. Two kits disagree in the first 10 ms (0.7-1.1 kHz: -9 against +4). Both say that the ring after the chick is relatively louder on soft ones (mostly +3 to +9 per 10 dB from 60 ms on).

## What the engine would need
1. **For open and half open hats: hundreds of steady high partials, the same on every hit.** About 430-730 lines, where a snare recipe has 50-115 tones and the fitter turns crowded high tones into hiss on purpose. Two ways:
   - Keep the recording and lay the dynamics over it (`overlay_any_sound.md`). As the tone hardly changes with strength, this looks like the cheapest good answer. It would have to run with far less new noise per hit than its present 40 %.
   - Or a dense bank of partials, taken from the recording. More work in the fitter and in playing; the cost was not measured.
2. **Closed hats can probably be made today**: noise bands with free volume curves, plus the setting above. Untested.
3. **More than one fade per band is already there**: the noise bands have free curves with 25 points up to 6.2 s. Learning stops at 5 s; Rusty's open hat (8 dB/s) needs about 7 s to fall 60 dB.
4. **The table of moments ends at 350 ms.** Fine for closed hats. For open ones it hardly matters while the setting is volume only.
5. **An opening control** would matter more than any strength setting: the length (4.5-8 kHz) grows 5-7 times from tight to open on Rusty and Unruly, and 19 times from closed to open on the echo-free hat. A pedal or closed hit cutting off an open one belongs to it. Not measured here.

## Uncertain
- Three different hats on three kits, one mic position each. The echo-free open and semi hats have only 15 hits each.
- The openings are names in the files, not measured gaps; "half" on one kit isn't "half" on another.
- Rusty and Unruly include room sound, so their long fades may be partly the room.
- Not answered: why the top band of open hats differs so much between kits, and whether a closed hat made from fresh noise sounds right. That needs listening.

## First hats from scratch (24 December 2026, evening)
The user's verdict: "amazingly close matches", but the noise of a couple of open hats overdone and trailing out too long, mainly on dry. Fixed the same evening, see the end.
Page: `research/listen/First hats.html`. Scripts: `hats_prep.py`, `bank.py` (finds the notes), `hats_open.py` (plays them), `hats_closed.py`, `hats_page.py`.
- **An open hat is a fixed set of notes.** About 540 notes taken from one Rusty hit, sizes and phases measured again, explain 83-96 % of *another* hit at 150-400 ms, and 50-87 % at 0.4-1.2 s. Hiss with the same colour and fade: about 0. Unruly 61-85 % at 150-400 ms above 700 Hz. The echo-free one much less (21-46 %): its pedal was held by a foot, so every hit is a slightly different hat. The echo-free "semi" and all closed hats act like hiss.
- **How:** strips 120 Hz wide, subspace method (ESPRIT) for pitch and fade, least squares for size and phase. 6 s per hat on one core. At most 12 notes a strip gives 830-920.
- **From hit to hit** each note's level changes by several dB by itself. Phases must stay nearly in step (0.25 of a half turn): shuffled ones put new hits 2.5 dB off instead of 1.8. Real phases differ mostly because the strike lands a moment earlier or later.
- Off by band and moment over 700 Hz, new equal hits against the average real one: 1.8 / 1.7 / 2.0 dB (Rusty / Unruly / echo-free); a real hit 1.2 / 1.8 / 2.9. Soft hits 1.7 / 3.2 / 3.2, the recording turned down 1.7 / 3.4 / 2.6, a real one 1.1 / 3.1 / 2.0. Those numbers come from tuning two settings on these same hats, so they flatter.
- **Closed hats** need nothing new: `fit.py` as it is, 62-92 tones, 1.0-1.4 dB off. The behaviour is the average of the same three kits, so that isn't a blind test either.
- Not done: playing 900 notes in the plugin (cost not measured), an opening control, closing an open hat, cymbals.

### The noise that trailed on (same evening)
Measured: the dry hat ended 4.5 dB too loud at 2-2.6 s, and noise was 29 / 50 / 58 % of its energy at .1-.5 / .5-1.2 / 1.2-2.5 s. Three causes, all fixed by general rules in `hats_open.py`:
- The noise curve ended at its last knot (2.2 s) and stayed at that level. Now it fades on as fast as the hat does, and the hat is learned from 4 s instead of 3 (`onward`).
- What the notes got wrong was counted as noise, also where they rang too long. Now the noise only fills up what the notes leave open; notes may be turned down, or up by 1.5 dB at most. With 3 dB the dry hat sounded too much like notes (its spectrum was more peaky than the real one's).
- The dry hat fades faster and faster (its foot-held pedal), which steady notes can't. One number per hat, `droop`, dB per s^2: dry -1.8 (other hits -1.9 to -4.3), Rusty and Unruly 0.
Also 20 notes a strip instead of 12 (1390-1540 notes). Now the dry hat is within 2 dB of the real one all the way to 3.4 s, and noise is 10 / 26 / 34 % of its energy. New equal hits against real ones: 2.8 / 2.6 / 2.4 dB (dry / Rusty / Unruly; a real one 3.0 / 1.8 / 2.8). Soft hits of the dry one are still its weak spot (5.6, the recording turned down 4.7). For the plugin: 12 a strip is nearly as good if 1500 notes cost too much.

### In the plugin (25 December 2026)
- **How many notes?** Only the most audible ones kept, the noise filling up the rest: Rusty and Unruly are as close with 500 as with 1500 (even 350); the dry one gets noisier (noise at .1-.5 s: 12 % with 1510, 14 with 1000, 22 with 500, 34 with 250). So 1000 at most.
- Crash (two), ride: 2.1-2.9 dB off by band and moment, same method, nothing changed. jmind's O-Hihat 3.3, a closed hat 1.7.
- The first 5 ms under 200 Hz are 5-15 dB too quiet (the stick's thump, 15-25 dB under the hat): the notes start at 180 Hz and the noise bands down there can't start that fast. Left alone.

### Cymbals (25 December 2026, `cymbals.py`, page "First cymbals")
Eight, each from one real hit, played by the plugin's engine. Average difference by band and moment, same hit / 40 % / 15 % (in brackets: the recording only turned down):
crash 1.7 / 3.5 (2.7) / 4.1 (4.0); sizzle 2.2 / 4.6 (3.1) / 4.4 (3.5); crash 2 2.7 / 5.3 (4.9) / 5.3 (5.2); china 1.9 / 3.9 (2.9) / 4.3 (2.8); china 2 4.4 / 8.0 (5.4) / 7.8 (5.4); splash 4.1 / 5.9 (3.5) / 9.9 (8.6); ride 2.2 / 3.5 (2.5) / 4.7 (3.6); bell 1.5 / 2.2 (1.7) / 5.1 (4.0).
- Soft hits are never closer than the recording turned down: the shared "soft = a little duller" rule doesn't predict a cymbal. At 15 % the first .1 s over 8 kHz moves -12 (ride) to +5 dB (crash 2) in real ones, -1 to -3 in ours.
- China 2 and the splash are off on the hard hit already; not looked into.

### Why soft cymbals are wrong, and what would fix it (25 December 2026)
The user heard it: on soft hits the hiss of many notes dies down and a bell-like ringing is left. Measured on 8 cymbals and 3 open hats (sixth-octave bands, four moments up to 2 s, loudness evened out):
- Share of the energy in the 12 strongest notes (.03-.53 s), hard -> softest hit: splash 21 -> 95 %, crash 35 -> 74, china 2 16 -> 47, second crash 36 -> 61, sizzle 25 -> 55; the ride hardly (42 -> 48, it loses its top instead). Ours stays where it was (splash 27).
- A hard hit's tail goes the same way (splash 21 -> 83 % after 2 s) but doesn't predict the soft hit well enough: starting later in the fade helps china 2 at -18 dB (6.7 -> 3.9 dB), not the crash, sizzle, china or bell.
- **The recipe can hold a soft cymbal:** learned from the softest hit itself it is 0.8-2.2 dB off, with the right share of ringing (splash 94 of 95 %). Two real hits of that strength differ by 1.0-3.4.
- **It can't be guessed from the hard hit:** 48 combinations of rules (short notes lose more, weak notes lose more, noise loses more, duller), none better on average than today's (4.9 dB; the recording turned down 4.6). The average change of the other cymbals doesn't help either (4.5).
- **A soft hit as well as a hard one does:** the change of the cymbal itself, straight in dB: 2.1 dB. Hard + softest blended for the hits between: 2.9 (recording turned down 4.3), measured on recordings, not on recipes yet.

### Two hits, a hard and a soft one (`cymbals_two.py`, page "Soft cymbals", 25 December 2026)
Each note gets two levels and two fades (about 500-720 of 1000 notes are found in both hits; one that only one hit has is 20 dB down in the other), the noise two sets of curves; between them straight in dB. At most 1000 notes, as before. Real hits between, which it never saw (one hit = plugin now / recording turned down / two hits):
splash 6.6 / 5.6 / 4.8; ride 3.5 / 2.9 / 2.7; crash 3.6 / 2.9 / 3.2; bell 5.6 / 4.8 / 3.4; china 3.4 / 2.7 / 2.5; crash 2 7.2 / 6.5 / 4.8; sizzle 3.3 / 2.6 / 3.3; rusty open 3.2 / 2.9 / 2.7; unruly open 4.1 / 4.3 / 3.6. **Not better: dp open 4.4 / 4.3 / 7.4, china 2 6.6 / 6.7 / 7.1** (softest hits 31-32 dB down; not looked into).
- Any recipe is 1-3 dB off even on the hit it learned from, so 2.5-3 is about as good as this measure gets.
- Ringing follows: splash at -16 dB 86-92 % (real 94), softest 96 (95); crash softest 68 (74), one hit 41.
- Holding every band at the halfway loudness in the middle: no closer, taken out. A note gone by 10, 20 or 40 dB: 10 and 20 alike, 40 worse.

### Two hits in the plugin (25 December 2026, `hats_two.py`)
- **Why dp open and china 2 were worse:** the soft hit was 31-32 dB down, further than the plugin plays (0-100 % = 21 dB), and the tone had changed almost fully by -16 dB. Now the softest hit within 21 dB. Then the notes: only 1000 of both hits' notes are kept, and what was dropped left holes; the noise and the bands' curves are now worked out again for the notes that are kept.
- Hits between, down to -21 dB (one hit / recording turned down / two hits): splash 6.6 / 5.6 / 4.5; bell 5.6 / 4.9 / 3.5; dp open 4.0 / 3.8 / 3.6; ride 3.5 / 2.9 / 2.9; china 3.7 / 3.0 / 2.1; crash 2 7.0 / 6.0 / 5.0; crash 3.9 / 3.2 / 2.8; china 2 6.9 / 6.9 / 5.5; sizzle 3.6 / 3.0 / 3.0; rusty open 3.1 / 2.7 / 2.8; unruly open 3.8 / 3.9 / 4.1.
- The plugin's engine against the lab: the notes the same wave (-31 to -58 dB), whole hits 0.5-1.5 dB off, a little quiet (-0.1 to -1.1). Starting a hit 54-72 us, .9-1.5 % of a core.
- The user's three hats, old -> new against real hits of the same strength: Rusty 3.1 -> 2.8 (softest 2.9 -> 1.8), dp 3.6 -> 3.3 (4.4 -> 2.7), Unruly 3.7 -> 3.6 (softest 6.7 -> 3.0, but 9-12 dB down 3.8 -> 4.6: this hat changes late, a straight line is too early). The one-hit versions are in `out/recipe/hats/one-hit/`.

### Closed hats in the plugin (25 December 2026, `closed_two_ways.py`, `closed_fit.py`, `closed_page.py`, page "Closed hats")
Three ways, learned from one real hit, against real hits they never heard (dB off by band and moment; echo-free / Rusty / Unruly closed):
| | the hit rebuilt | new equal hits | softer hits |
|---|---|---|---|
| Fitter (`fit.py`) with the averaged setting, own kit left out | 1.2 / 1.1 / 1.3 | 1.7 / 2.1 / 2.0 | 3.0 / 3.2 / 4.7 |
| Open hat's way, 1000 notes | 3.5 / 1.6 / 1.3 | 3.6 / 2.4 / 1.9 | 5.0 / 3.7 / 3.1 |
| The same from two hits | 3.6 / 1.6 / 1.3 | 3.3 / 2.4 / 2.3 | 3.0 / 3.7 / 2.9 |
| Recording turned down | | | 3.2 / 3.3 / 3.0 |

- **The fitter it is.** The open hat's way is quicker (1 s) but makes equal hits alike by 0.6-0.86 above 1.7 kHz; real ones 0.02-0.47, the fitter 0-0.25.
- **The averaged closed hat setting proposed above is not used.** With the fitter, softer hits: volume only 3.6 / 3.5 / 3.1, half the setting 3.1 / 3.3 / 3.7, all of it 2.9 / 3.2 / 4.5, the open hats' rule (2 dB more per 10 dB over 8 kHz) 3.2 / 3.2 / 3.3. The rule is best on average (3.2) and never far off. Three hats are few.
- Equal hits: every band by itself, 1 dB; the plugin has room for eight patterns, so 200-450 Hz share one.
- Not tried: a soft hit as well for closed hats. From the numbers above it would gain little.
- **As the plugin plays them** (made by `make.py`, "struck at" 80 %, rule and variation as shipped), new equal hits / softer hits / the recording turned down: echo-free 1.5 / 3.0 / 3.2, Rusty closed 2.0 / 3.0 / 3.3, Unruly closed 2.3 / 3.4 / 3.0, Rusty tight 1.6 / 3.1 / 3.1, Unruly tight 1.8 / 2.6 / 2.1, SM tight (private test, played no part in the rule) 1.8 / 3.4 / 3.6. So on soft hits it is as close as the recording turned down, not closer; real equal hits are 1.0-1.4 apart.
- Took 5 to 7 minutes each for .5-.8 s of sound with two being made at once and tests running; the song's .08 s hat (jmind.it, C-Hihat) 74 s, 0.9-1.6 dB from its sample.

### The whoosh in the tail (26 December 2026)
- **Heard by the user** on jmind's O-Hihat: "almost like phased or flanged swooshing sound", tail perhaps too long. The noise switched off in some bands and swelled up again in others between 250 and 500 ms.
- **Why:** the loudness of a band at a moment was read over 33 samples in the high bands, which is mostly chance, and the noise filled every gap that reading left between notes and recording exactly.
- **Now** (`hats_open.steady`, `around`): every reading looks as long as the knots are apart; the noise's *share* of the sound is evened out over time and neighbouring bands (in dB); notes may come up by 3 dB. A sample cut off while it still sounds: 36 dB down one knot past its end, 90 dB two knots past it (one-hit drums only).
- Average course off, before / now: jmind 1.8 / .8 dB, dp open 1.5 / 1.1, Rusty .9 / .8, Unruly .9 / .8. Noise after 100 ms: jmind 26 / 17 %, dp 10 / 6 %. Two hits, softer real ones: splash 4.5 / 4.0, ride 2.9 / 2.6, crash 2.8 / 2.7, dp open 3.6 / 2.9.
- **Tried and no good:** leaving out notes that fade much faster than the hat itself. The ringing lines then last less well than in the real one.
- Page: `Open hats, steadier` (`open_hats_page.py`). `HatTest` needs a pair whose hiss really dies down when hit softly (splash: 3.5 to -11.3 dB; dp open doesn't: 4.1 to 2.5).

### Tracker samples are learned smooth (27 December 2026)
- **Heard by the user** on jmind's O-Hihat after the whoosh was gone: too much static noise throughout, much more above 6 kHz than the real one, which sounds "closed in".
- **Why:** `drop.cut` gave the fitter the sample with every value held, as an old player does. That mirrors the sound above half its rate (8.5 kHz here). The plugin's own sample player draws straight lines between the values, and that is what the user compares with.
- **Now** `itsample.smooth` does the same as the plugin. The held sound is what the Crunch knob adds, at 50 %.
- Short samples (under 1 s): up to 48 notes per strip instead of 20, so less is left for the noise: 9 % after 100 ms (17 before).
- Against the real one, by band from 500 Hz to 20 kHz: open within .7 dB (was up to 13 too loud above 14 kHz), closed within 1.2 dB up to 14 kHz (was 5 too loud at 11-14).
- The two Znares, the jmind and demon kicks were still learned from the held version.
- Page: `jmind hats` (`jmind_hats_page.py`), with spectrograms.
