# Second kick: a muffled one (Big Rusty dampened 24", close mic), 2026-12-23

**User's verdict on "side by side 2": the full copy is "very very close", the one-hit copy "not quite so much so", but "actually a pretty believable sound". Led to the kick settings, see `one_sample_kicks.md`.**

## Third version: noisy takes left out (newest)
**User's test of the second try** (`Kick copy test 5 (muffled).html`): **4 of 12 found.** Full copy 0 of 6 (taken for the real drum every time), one-hit copy 4 of 6 (missed at strengths 9 and 11).
What misled them: a "glitchy kind of fluttering" in the fade of many REAL hits, worst in pairs 5 and 3. Told apart side by side, they find the full copy better than the real drum at strength 9 and lower. "We're very close already."

**Cause, very likely: extra knocks in the recordings.** 12 of 56 takes have one or more moments in the fade, mostly 220-320 ms after the hit, 250-500 Hz, that their sister takes don't have (up to +26 dB). Pairs 5 and 3 are both among them.
Probably the beater bouncing back, or a rattle; one mic can't settle it. All are at strength 11 or below, none at 12-14. `stray.py` finds them; the scripts now skip them. The user does NOT want this modelled.
(Take numbers from 1, strength/take: 1/3, 2/1, 2/3, 4/2, 4/4, 5/3, 7/2, 7/3, 8/2, 10/1, 10/2, 11/1.)

Separate and milder: the low ring (110-170 Hz) swells back at 80 and 150-210 ms in clean takes too, because of close tones (111, 122, 146-151, 166 Hz). The copies have a weaker version. Left alone.

**It had leaked into the full copy**: too much 250-500 Hz at 240-340 ms, then an abrupt cut at 350 ms where the measured noise ended. Relearned from the 44 clean takes, and the noise now runs to 450 ms with a soft close.
At 320 ms, 250-500 Hz against the hit: clean takes -46 dB, before -32, now -39. Hit-to-hit spread above 200 Hz is down too (0.6-1.4 to 0.4-1.0 dB).
The thump was NOT refitted (it only answers below 300 Hz), and the one-hit copy's source hit (strength 14, take 1) is clean.
Labelled page: `research/listen/Kick side by side 2 (muffled).html` (`side_page.py rusty`): clean real takes, this copy, the earlier copy. **This version is not judged by the user yet.**

For every new drum: run `stray.py` first, next to `audit.py`. The first kick has 3 of 49 (strengths 1 and 2), not removed there. Earlier tables below compare against all takes.

## Second try, after the user's blind test
Listening page: `research/listen/Kick copy test 5 (muffled).html`, with before/after rows.

**User's test of the first try: 6 of 12, but not guessing.** 6 of 6 against the one-hit copy, 0 of 6 against the full copy: they heard an odd high-mid ringing, took it for a flaw in the recording, and called the copy real.
They can tell them apart now that they know. On the one-hit copy they heard a downward swoop, lower than the ringing and more like noise than a tone. One of the two "sounds like a basketball bouncing".

**Ringing (full copy): found.** A few ring tones (1.6, 1.7, 2.95, 3.07 kHz) took over 2 seconds to fade: fitted to hiss inside a 70-90 ms stretch, then ringing on.
Strongest late tone above its surroundings (100-180 ms): real 9-11 dB, first try 16-17, now 11-12.
Fix: no tone may ring much longer than the stretch it was measured on (`slow` in `ringany.py`); the measured noise fills the rest.

**Swoop (one-hit copy): three measured faults, all fixed. Which one the user heard is not proven** (the page has a "before, no bend" button for that).
1. Bend too slow (60 ms; the real drum's is over in 20) and half the ring tones slid with it. One hit can't show how the bend fades or which tones follow. Now the bend's curve is borrowed from the first kick (it even fits the hit better: 1.7% left over against 2.0%) and ring tones don't bend.
2. Everything in a pitch range got softer together. On both real kicks, softer hits lose the burst (3-11 ms) faster than the first click, and in the low mids faster than the tail. `Eq` in `anykick.py` now works per band AND moment; both copies are matched that way.
3. The first kick's own bumps were borrowed along with its behaviour: a burst about 14 dB too strong near 530 Hz and a hole of about 12 dB near 280 Hz at medium strength. Now only the smooth trend over pitch is borrowed (`trend`), except in the two lowest bands.

| dB rms off, strengths 2 / 5 / 8 / 11 / 14 | 25-120 Hz | 120 Hz-1 kHz | 1-16 kHz |
|---|---|---|---|
| Full copy, now | 0.6 0.4 0.3 0.4 0.5 | 1.7 1.8 1.8 1.5 2.0 | 1.7 1.2 1.3 1.3 1.3 |
| One-hit copy, now | 1.1 0.9 1.4 1.0 0.3 | 7.5 6.5 5.0 1.6 1.0 | 5.3 3.3 3.7 2.7 1.8 |

(First try is in the table below.) Better from medium to hard. **Soft one-hit hits are not better in the mids** (strength 2: 7.5 against 6.2 before) and worse in the highs at strengths 1-2: their mid tail still dies 7-10 dB too fast.
This drum's tail holds up better on soft hits than the first kick's, so "how much tail soft hits keep" is another per-drum difference, like "how fast it gets dull".

Fair warning: faults 2 and 3 were found by looking at this drum's soft hits, so the one-hit result is no longer a blind prediction. A third kick would be the clean test.

# First try

Question: do the engine and the copying method from the first (anechoic, ringy) kick work on a dry rock-style kick? 14 strengths x 4 repeats, CC0.
Listening page: `research/listen/Kick copy test 4 (muffled).html` (not in git). Judged by the user: see above.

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
