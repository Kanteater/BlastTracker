# Kick copying test (step 2, first drum), 2026-12-22

Question: can a small synth engine, with one patch, copy the anechoic kick from softest to hardest? Listening page: `research/listen/Kick copy test.html`
(not in git; rebuild with `copy_page.py`). **The user's blind test is still to come. The numbers below don't replace it.**

## The engine (`engine.py`, `noise.py`, `render.py`)
One number, the force of the hit, drives everything:
1. **Beater push**: a smooth bump. Contact time = 7.4 ms + a bit that shrinks with force (about 13 ms softest, 7.7 ms hardest). Its exact shape made no difference (5 tried).
2. **Tones**: 22 ringing tones driven by the push (many are short ones that shape the thump). Levels change in a straight line with force.
3. **Bend**: pitch follows how hard the lowest tone is ringing right now, (f/f0)^2 = 1 + B * power^0.74. B is one number per drum, 0 = no bend.
4. **Direct push**: the push itself, below 1.3 kHz.
5. **Noise**: 10 bands from 200 Hz to 16 kHz, fed by the push, each fading at two speeds, plus a half-millisecond tick at first contact. Straight-line levels.
   Up to 1.2 kHz a good part (35-65%) is the same in every hit, so the engine mixes a fixed texture with fresh noise.
6. **Variation**: force +-1 dB, plus five linked patterns learned from how real repeats depart from the patch (they hold 90% of it).

## Findings
- **All tones bend together.** Left unexplained at strengths 2-5 on unseen hits: no bend 59-74%, only the lowest tone bends 43-59%, all bend 24-34%.
  (Tones were found with the bend on, which favours it somewhat.) Giving each tone its own bend amount hardly helped.
- **Low end passes the yardstick** (25-1000 Hz waveform, % left over, strengths 1 to 5): copy 58/24/19/22/26, two real repeats 54/42/26/57/40.
- **Strengths left out** (tones, fades, slopes all from 1, 3, 5): strength 2 45% (repeats 42%), strength 4 27% (repeats 57%).
- **Overall character**, copy minus real, strengths 2-5: loudness -0.8 to +0.3 dB, thump speed -5 to +1%, brightness -8 to 0%, knock -2.5 to +0.9 dB,
  click -0.9 to +0.2 dB, top (6-14 kHz) -0.2 to +4.3 dB, ring -0.6 to -0.2 dB.
- **Does NOT pass yet:** the band-by-time map. Real repeats differ by 1.3-1.6 dB, copies by 3.3-4.2 dB.
- **Weakest at strength 1**: thump 9% too slow, knock and click about 3.5 dB too strong. 25-45% of that signal is background noise.
- Natural variation is about right for most measures, too large at strength 2 (thump speed +-10% against +-4%).

## Fine print
- Copies in the tests get each hit's own force and start time. Tones were fitted on even repeats only; noise levels and variation used all repeats.
- The bend before 50 ms (about 500 cents at 20 ms on the hardest hits) comes from the waveform fit, not a direct pitch reading.
- One drum only. Not done: dampened set by changing only fades and a few levels, a processed kick, an 808, a strange sound.

## Codex's critique (2026-12-22, `~/dev/Codex-Review/kick-engine-review-20261222-223411.md`)
Used: energy-based bend from the lowest tone, unit-area push, shared fit across strengths, separate noise attack, linked variation, leaving strengths out of everything,
checking spread as well as average. Not used: fixed upper tones (the measurements say they bend along).
Suggested controls: tune, damping, attack level, strength-to-attack, bend amount.

## Order of scripts
`copy_tones.py`, `patch.py all`, `refine.py 5 r5`, `shape.py 1.5`, `onepatch.py line 12345 line`, `noise.py line 12345 line`, `judge.py line`, `copy_page.py`.
Left-out test: `copy_tones.py 135`, `onepatch.py line 135 lo`, `noise.py lo 135 lo`, `judge.py lo 24`.
