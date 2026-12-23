# Second kick: a muffled one (Big Rusty dampened 24", close mic), 2026-12-23

Question: do the engine and the copying method from the first (anechoic, ringy) kick work on a dry rock-style kick? 14 strengths x 4 repeats, CC0.
Listening page: `research/listen/Kick copy test 4 (muffled).html` (not in git; rebuild with `kit_page.py rusty`). **Not judged by the user yet.**

## Two copies
- **Full copy**: sound and behaviour measured from all strengths. 15 thump tones, 131 ring tones, measured noise.
- **One-hit copy**: sound from ONE hit (strength 14, repeat 1). Contact time, band levels against force, and hit-to-hit variation all borrowed from the anechoic kick. 10 thump tones, 85 ring tones.

## How far off (dB rms by band and time, first 60 ms, loudness matched, strengths 2 / 5 / 8 / 11 / 14; `carry.py rusty`)
| | 25-120 Hz | 120 Hz-1 kHz | 1-16 kHz |
|---|---|---|---|
| Full copy | 0.6 0.4 0.2 0.5 0.5 | 1.5 1.4 2.3 2.8 3.6 | 1.9 1.1 1.7 1.6 1.6 |
| One-hit copy | 0.9 0.6 1.0 0.9 0.3 | 6.2 6.4 6.0 3.7 2.4 | 3.4 5.9 5.7 3.0 2.2 |
| Hard hit just turned down (a plain sampler) | 4.0 2.9 1.6 0.8 0 | 11.2 8.7 5.9 3.0 0 | 20.5 17.1 12.0 5.0 0 |
| Two real repeats | 0.2 0.3 0.5 0.4 0.3 | 0.7 0.8 0.9 1.4 0.7 | 1.0 0.6 1.0 3.7 0.8 |

- The full copy does not reach "as close as two real repeats" in the middle and top. This kit's repeats are nearly identical, though (1-6% different; first kick 26-57%).
- **Borrowed behaviour helps a lot in the lows and the top, less in the middle.** Around strength 8 the middle is no better than turning a hard hit down.
- Main borrowing error: this drum loses its top end more slowly than the first one. 8 dB less force: real -18 to -24 dB above 3 kHz, borrowed -24 to -35. So "how fast it gets dull" must be a control per drum.
- 120-500 Hz of the one-hit copy fades too fast on soft and medium hits (6-10 dB too low after 12-30 ms).
- Full copy, still off: 250-1000 Hz ring up to 5-6 dB too strong at 12-60 ms on the hardest hits; single hits vary more than the real ones (0.8-1.8 dB against 0.2-1 dB, 250 Hz up).

## What we learned
- **This kick does bend, briefly**: a pitch drop while the beater pushes, about 450 cents at 10 ms and gone by 30 ms at the hardest, about 130 cents at strength 2. Without bend 8-10% is left over at the hardest, with it 3-6%.
  An earlier "doesn't measurably bend" was wrong: the fine-tuning step silently did nothing (`max_nfev=1`).
- Contact time 11.3 ms soft to 8.4 ms hard (one-hit copy with borrowed rule: 12.3 to 8.5).
- The hiss formula from the first kick missed a double click of the beater, so the noise course is now **measured** per band at five forces and played back (`Course` in `anykick.py`). It is an energy curve, not a sample.
- Randomness must stay out of the first 5 ms, or it blurs the attack.
- One-hit ring variation: swapping a share of each tone for a random version (energy kept) works; adding random tones on top made the ring 10-20 dB too strong.

## Fine print
- The full copy's variation is this drum's own, not borrowed (the plan was to borrow it): it is the wobble of each strength around a smooth curve. It is a stand-in, since the makers picked near-identical repeats.
- The one-hit copy gets the same force values as the full copy. Which force belongs to which strength was learned from all hits.
- Full copy was fitted on the hits it is compared with; the one-hit copy never saw strengths 1-13.
- The first kick renders exactly as before after the changes to `kick2.py` and `noise.py` (checked against the last commit, difference 0).

## Order of scripts
`bash anykick.sh rusty` (thump both ways about 1 min, rest about 45 s), then `kit_page.py rusty`. Parts: `thump.py`, `ringany.py`, `anykick.py full|one`, `check.py`, `carry.py`.
