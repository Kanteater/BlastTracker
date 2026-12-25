# Codex on the new engine, and a first check of its main idea (23 Dec 2026)
Request and full reply: `~/dev/Codex-Review/to-codex-20261223-223012-one-hit-instrument.md`, `one-hit-instrument-review-20261223-223012.md`. Asked for its own approach first, our body/strike plan last. **User's decision (23 Dec 2026): SYNTHESIZE, for every sound, drums above all.** "what codex is describing sounds more like sampler manipulation ... my idea here to to construct sounds from recipes that can be manipulated in subtle and not so subtle ways." So no recording inside the instrument. The recording is what the fitter aims at; the overlay stays only as the opponent in listening tests. Kept from Codex: one-hit test first, score past 110 ms, change little where the evidence is thin, source and behaviour saved apart from the recipe.

## What it says
1. Keep the RECORDING as the instrument; the preset says how far and in which directions it may move. First new control: how fast the tail fades with velocity, plus small linked changes per hit.
2. Learn changes within each drum, with an amount per drum pulled towards a careful default. Where the one hit gives no evidence, change little.
3. Try replacing only ONE clear low ring by an oscillator (bend, decay). Odd idea: a small "which hit was harder?" judge that picks the edits.
4. Blind listening before any engine rewrite. Our score stops at 110 ms, so it can't see the soft-tail error. Do the one-hit test first, with a non-drum in it.
5. Biggest corner: making the fitted body the saved format. Save source + place in the velocity range + behaviour separately.

## Checked: does the tail's fade change with strength? (`drumlab/tail_fade.py`)
Fade of the hardest hit in dB per 100 ms, and the change per 10 dB softer (negative = soft hits fade slower), scatter in brackets.

| drum | 35-120 Hz | 120-400 | 400-2000 | 2-8 kHz |
|---|---|---|---|---|
| kick, anechoic / dampened | 6.0 -1.4 (0.8) / 8.3 -1.2 (1.3) | -2.2 / -1.7 | -2.0 / -4.2 | -6.5 / -8.6 |
| kick, SM Drums | 14.6 -2.9 (1.0) | -1.6 | -3.8 | -9.2 |
| kick, Unruly in / out | 14.3 -2.1 (1.7) / 13.6 -3.7 (1.1) | -0.5 / +0.4 | -0.4 / +0.4 | -3.0 / -1.6 |
| kick, Rock | 22.0 -2.4 (4.6) | +0.8 | -2.1 | -2.6 |
| kick, Big Rusty dampened / open | 14.2 +2.0 (1.9) / 7.0 0.0 (1.6) | +2.4 / -1.6 | -1.5 / -1.4 | -4.6 / -4.2 |
| 7 snares, top mic | -3.4 to +0.1 | -2.1 to +1.4 | -1.2 to +0.2 | -0.7 to +0.4 |

- Kicks: soft hits' lows fade slower on 3 of 5 drums, probably on Rock (big scatter), not on Big Rusty. Our kick engine does the opposite (soft lows die too fast), so the idea aims at a real fault.
- Snares: the hiss of the wires fades at practically the same speed at any strength. So this belongs in the preset, not in the engine.
- Kick 2-8 kHz: treat with care. That band is nearly gone after 180 ms, and room and hiss can pose as a slower fade.

## Claude's view
- Right: the score's blind spot; saving source and behaviour apart; a free strike per hit hides what the product must predict (fault in our step 1); one-hit test and a non-drum first.
- Not taken over whole: a reshaped recording can't bend pitch or grow a ring by itself, so oscillators stay on the list, added where they win a listening test.
- **Patent flag:** "one ring as an oscillator plus the rest of the recording" is sines plus a stored leftover, one half of Roland US 11,127,387 (the other half is doing so for two or more strike conditions). One recording only, never several; ask the attorney about exactly this.
- Proposed first test: Rock kick, one snare, the explosion; only turned / overlay as it is / overlay + tail fade + linked variation / (Rock) kick engine, against real hits, blind. Score out to 350 ms.
