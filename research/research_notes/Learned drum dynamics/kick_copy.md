# Kick copying test (step 2, first drum), 2026-12-22

## Third try: the slap on hard hits (2026-12-23, newest)
**User's clue after the second blind test:** on some of the harder hits the slap/hiss in the transient was "just a bit much", which gave the copy away. Confirmed (`slap.py`):
one strength-4 copy in that test was 6 dB too strong above 2 kHz and 10 dB above 4.2 kHz. Causes:
- **Same force spread at every strength (1 dB).** Real hard hits are steadier: 1.9 / 0.75 / 0.8 / 0.5 dB at strengths 2-5. Treble grows 2.5-4 dB per dB of force, so
  hard copies jumped around: scatter above 700 Hz at strength 5 was 1.8 dB, real 0.4. Now 0.8. (`Var.jitter`)
- **Treble-against-force curve fitted to five averages.** Now fitted to every real hit, with three gentle bends, then the finished copies are corrected in a loop (`kick2.match`).
  Treble follows force from hit to hit very closely (link 0.8-1.0 in most bands), so one force number per hit is enough.
- The ring's random part was 3-12 dB too big between 180 and 800 Hz on soft hits. Now sized per strength. Small loudness misses (up to 0.8 dB) are made up.

| First 30 ms, loudness matched, copy minus real | Second try, s4 / s5 | Third try, s4 / s5 |
|---|---|---|
| Above 4.2 kHz, average | +3.0 / +0.6 dB | +1.4 / +0.6 |
| Loudest copy's slap peak over the loudest real one | +2.1 / +1.6 | +1.4 / +0.2 |
| Scatter above 700 Hz (real 1.0 / 0.4) | 1.7 / 1.8 | 0.7 / 0.8 |
- With every hit lined up on its own start, the average is within about 1 dB in all bands above 1.2 kHz at strengths 3-5. `slap.py` lines up less exactly, so it reads a bit high at strength 4.
- Still off: 200-400 Hz about 4 dB too strong in the first 30 ms at strengths 2-3; strength 5 thump speed 6% low; strength 1 weak.
- Tried and dropped: letting the noise build up more slowly (no gain).
- New page `research/listen/Kick copy test 3.html`: 10 pairs, 8 of them hard, real hits not used in the last test, plus a slap amount comparison. **User's verdict (2026-12-23): slap "way closer", 6 of 10 found, 8 of the 10 pairs being hard hits.** They paused here to talk about what to do with the engine.
- Order: `ring.py 0..5`, `ring_shared.py 0..5`, `kick2.py fit`, `kick2.py match`, `slap.py 45`, `judge.py kick2`, `judge2.py`, `copy_page.py` (needs page 2's file for the old clips).

## Second try, after the user's first blind test (it corrects the first try below)
**User's result on the first copy: 8 of 8 real hits found, "very easy".** Clues: a downward swoop after the attack, there even with bend at zero, and a
different ring: the real drum has more tones, often out of tune with each other. Measuring confirmed both:
- 150-300 Hz ring 8-24 dB too quiet after 80 ms, 300-500 Hz hiss 5-15 dB too loud late on: energy slid from high to low, which fits the swoop.
- Hiss stood in for real tones and got darker as it faded. It also stopped dead at 210 ms (bug, fixed).
- **WRONG in the first try: "all tones bend together".** That test was ruled by the first moments of the lowest tones. Found one by one, most tones above 160 Hz
  stay at a fixed pitch (85 of 109); under 160 Hz most bend (11 of 15). Codex had suggested fixed upper tones and was right.

What changed (`ring.py`, `ring_shared.py`, `kick2.py`): 124 ringing tones (105-2000 Hz), each bending or not, one shared ring for all hits plus small departures that
fade in after 8 ms (real repeats start almost alike, then drift apart); noise only fills the energy the tones don't cover, with a gentle curve against force.

| Copy against real | First try | Second try | Two real repeats |
|---|---|---|---|
| Band-by-time map, strengths 3 / 4 / 5 | 3.9 / 3.9 / 3.3 dB | 2.7 / 2.8 / 2.4 | 1.3 / 1.6 / 1.6 |
- Strengths 3-5 now: thump speed -6 to +1%, knock -2.7 to -0.8 dB, click -1.7 to +0.1, top +0.5 to +4.1 (still a bit bright at 3 and 4), ring -0.7 to 0.
- Still weak: strength 1 (thump 11% slow, knock +3, click -4 dB) and strength 2 (9% dull, thump speed varies twice as much as it should).
- The ring was learned from ALL repeats, so there is no unseen-hit claim for it. The left-out-strengths test was not repeated.
- Lesson: sizing many close tones separately per hit is shaky and looks like random variation. Solve the shared ring first, departures second.
- **User's blind test of the second copy (2026-12-23): 5 of 8, "basically guessing", "a win".** They expect to do better after hearing the real drum first.
  By strength: hard hits (4 and 5) 5 of 5 found, softer hits (2 and 3) 0 of 3 found. Few pairs, and the split was noticed afterwards, but hard hits are where to polish.
- **Goal set by the user: "plausibly realistic", not "sounds exactly like the real drum".** So a test should not play the real drum first.
- Page: `research/listen/Kick copy test 2.html`. Checks: `judge2.py` (ring by pitch and time, slide path), `picture.py` (pictures of sound).
- Order: the first-try scripts below, then `ring.py 0..5`, `ring_shared.py 0..5`, `kick2.py fit`, `judge.py kick2`, `judge2.py`, `copy_page.py`.

---
# First try (kept for the record)

Question: can a small synth engine, with one patch, copy the anechoic kick from softest to hardest? Listening page: `research/listen/Kick copy test.html`
(not in git; rebuild with `copy_page.py`). The user found every real hit in the blind test.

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
- ~~All tones bend together.~~ Wrong, see above. Left unexplained at strengths 2-5 on unseen hits: no bend 59-74%, only the lowest tone bends 43-59%, all bend 24-34%.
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
checking spread as well as average. Not used at first: fixed upper tones. That was a mistake, see above.
Suggested controls: tune, damping, attack level, strength-to-attack, bend amount.

## Order of scripts
`copy_tones.py`, `patch.py all`, `refine.py 5 r5`, `shape.py 1.5`, `onepatch.py line 12345 line`, `noise.py line 12345 line`, `judge.py line`, `copy_page.py`.
Left-out test: `copy_tones.py 135`, `onepatch.py line 135 lo`, `noise.py lo 135 lo`, `judge.py lo 24`.
