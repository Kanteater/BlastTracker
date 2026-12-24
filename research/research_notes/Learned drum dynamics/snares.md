# Snares: what the recordings show, and the plan (24 December 2026)

Nothing is built yet. The user's words: a snare "perceptibly varies probably more than any other drum" between hits of roughly the same velocity, "so a 'doesn't vary much' assumption would be badly missing the mark".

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

## Next
Snares for the test: birch, SM Drums 6.5, echo-free wires on (and its wires-off twin to see what the wires add), Naked Drums (`Data/region`/`Data/group/snare_top1.txt` say which files). Fit each from one hit with the engine as it is, compare with the real soft and hard hits, then build the wires. The birch recipe is from before the fitter's later fixes. The behaviour setting "snare" was learned from five Frankensnare drums, which may share the birch snare's flatness: learn it again with the echo-free snare or SM Drums in it, and keep the other one out for testing.
