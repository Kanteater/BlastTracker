# Snares: what the recordings show, and what was built (24 December 2026)

The user's words: a snare "perceptibly varies probably more than any other drum" between hits of roughly the same velocity, "so a 'doesn't vary much' assumption would be badly missing the mark".

**Correction:** `first_recipes.md` says the snare doesn't change its tone with velocity. That holds for the birch snare only, and for averages over the whole hit.

## Soft to hard (`recipe/spread.py`; dB beyond loudness, per 20 dB softer)
| | Crack, 1-3 kHz, first 10 ms | Wires, 3-8 kHz, 110-200 ms | Wires, 200-350 ms |
|---|---|---|---|
| Echo-free snare (Dynamic Percussion, wires on) | -8.8 | -13.8 | -24.7 |
| SM Drums 6.5 | -7.4 | -2.6 | -2.8 |
| Birch 14x8 (Frankensnare) | +1.4 | +0.4 | +0.9 |

So the wires ring much longer on hard hits, at least without a room around them. Why the birch snare doesn't is not known (mic, processing?).

## Hit to hit at equal strength (`recipe/overtones.py`)
- Main note (179-189 Hz): 0.0-0.3 dB of spread on all three.
- Single overtones, echo-free, 10 hard takes: 280 Hz spreads 4.0 dB (13 dB between the extremes), 525 and 814 Hz 2.9 dB (9-10). Birch (only 4 takes): 261 Hz 2.1 dB, 641 Hz 2.8 dB. SM Drums: 1 dB at most, its takes are very even.
- The overtones move independently (average likeness 0.08 echo-free).
- Highs in the first 10 ms: 1.5-2.5 dB of spread, where plain hiss alone gives 0.5-0.9.
- Probable cause: strike position. 280/179 = 1.56 is close to the first off-center mode of a drum head (1.59 in theory), which is silent for a hit dead center. Not proven, the recordings don't say where they were hit.

## Agreed with the user
1. First pass = a general centered hit. Rimshots, edge and cross-stick can't be learned from these samples as they are.
2. **The snare wires become their own part of the engine**, not just noise that fades: driven by the ringing drum, with their own handles (how loud, how tight).
3. Variation is a must, above all on snares. New for the engine: every overtone varies on its own while the main note stays steady. Today neighbors in a band move together.
4. Deterministic by default: the same performance on every play and render (details in `notes/FEATURES.md`).

## Built (24 December 2026), waiting for the user's ears
Pages: `listen/Snares from recipes.html`, `listen/Snare wires and knobs.html` (`recipe/snares.py` -> `fits.sh` -> `snare_render.py` -> `snare_page.py`).

**Four snares, each fitted from one hit, the fitter unchanged.** Average miss by band and moment: birch 1.1 dB, Naked Drums 1.2, SM Drums 1.4, echo-free 1.4.
- The picker first took a birch recipe whose main note was hiss (only 56 % of the wave below 300 Hz explained), so it wobbled from hit to hit. `best.py` now also counts how much of the lows is a real wave; it took the start with 100 %. Applies to any sound.

**What the wires do** (`rattle.py`; the echo-free drum with its wires on and off)
- They start 9-14 ms after the stick. Before that the highs are the stick's own crack, the same with the wires off.
- From then on nearly everything above 1.7 kHz is theirs (up to 50 dB), and about half of it around 1.2 kHz.
- With the wires off the main note rings much longer: 12 dB louder after 60-110 ms, 29 dB after 110-200 ms.
- On hard hits they pulse at half the drum's pitch (180 Hz -> 90 Hz), at the same moment in every take. Depth on the echo-free drum: 0.47 hardest, 0.32, 0.17, 0.10 (plain hiss reads 0.08). Naked Drums 0.25. Not certain on SM Drums and birch (4 takes each).
- Ruled out: wire loudness simply following how much the head moves at that moment. It foretells far too much hiss early on and too little later.

`wires.py` finds the start, the rattle's pitch, depth and moment in one recording, and splits the recipe's noise in two. Handles: loudness (or off), looseness, rattle. Off compared with the real drum, dB: 2.8-4.5 kHz -35 (real -31 to -42), main note after 110-200 ms +21 (real +29).

**Two kinds of snare behavior** (`measure.py`). 13 snares measured. Four lose their crack on soft hits (echo-free, 14x5 Ton, 13x9 birch, 16x7; about 5 dB per 10 dB softer): setting "snare". Nine mostly just get quieter: setting "even snare". SM Drums and the 14x8 birch were kept out for testing (Big Rusty's 14x8 is very likely the same birch drum).

**Foretelling a drum's soft hits from one hit** (`predict.py`, average miss, dB, more than 7 dB softer)
| | Volume only | Crack fades | Even |
|---|---|---|---|
| SM Drums | 2.4 | 2.5 | 2.6 |
| Birch | 2.9 | 2.8 | 2.5 |
| Echo-free (was learned from) | 4.7 | 4.7 | 4.0 |

So no setting foretells a given snare much better than volume alone: snares differ too much from each other. At its own strength a recipe also starts 1.2-2 dB off, the recording at 0. Whether it sounds like one drum played softer is for the ear.

**Hit to hit** (`vary_check.py`, spread between equal hits, dB: real / recipe). Main note 0.2-0.5 / 0.4-0.8. Single overtones 0.7-5.6 / 1.8-3.9. Wires 0.3-0.6 / 0.4-0.9. Their fade, dB/s: 6-16 / 5-18. Overtones close together move as one, others on their own.

## Next
1. The user's verdict: which behavior, how much variation, how much rattle.
2. FL Studio snares, a tracker snare, and the explosion told that it is a snare (the user's order).
