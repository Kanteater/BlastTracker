# Telling the system where in the velocity range a sample sits (23 Dec 2026)

The user's idea: a sample need not be the hardest hit. Say "muffled kick, about 80%" and work up as well as down from there.
Page: `research/listen/Kick, guessing the harder hits.html`. **User's verdict:** half sounds more natural on both kicks. Calling a kick 75-80% gets "a little more high end dynamics from it without compromising plausibility much"; below that it "starts to fall apart", "but that's really all i was hoping for anyway".

## How it works
- The kick settings were measured from soft up to a real drum's hardest hit. A sample at 80% therefore has the last 20% covered by measurement; only beyond 100% is a guess with nothing behind it.
- `anykick.one(..., up=, much=)`: `up` = dB of force below the hardest (the range is about 21 dB, so 90% = 2, 80% = 4, 65% = 7, 45% = 11.5). `much` = share of the setting's change of tone.
- At `up=0, much=1` everything is exactly as before (difference 0.0).
- Percent here means an even spread over that 21 dB range, not a MIDI velocity: Unruly's velocities 96-127 cover only about 1 dB.

## Test
Two real kicks the settings never met, both muffled (`ringy.py`: the lows drop 20 dB in 58 and 57 ms on the hardest hit; Big Rusty dampened 37, the open kick 399): **Unruly 20"** and **SM Drums** (private test only).
One hit from about 100, 90, 80, 65 and 45% each -> the muffled setting predicts the hardest hit -> compared with the real one (`place.sh`, `place_check.py`: tone only, 12 bands x 5 moments, each comparison free to pick its best alignment).

Off from the real hardest hit, dB (Unruly / SM):

| learned from | the softer hit, only turned up | guess, full setting | guess, half the setting |
|---|---|---|---|
| 90% | 1.8 / 1.4 | 2.1 / 2.6 | 2.1 / 1.8 |
| 80% | 2.7 / 1.9 | 2.9 / 4.2 | 1.9 / 2.3 |
| 65% | 4.9 / 4.2 | 3.5 / 5.4 | 2.5 / 2.4 |
| 45% | 6.2 / 5.7 | 5.3 / 5.4 | 3.4 / 3.1 |

For scale: real hardest hits differ from each other by 1.4 / 0.8 dB, and a copy of the hardest hit itself is off by 1.1 / 1.8.

## What it says
1. **The full muffled setting is about twice too strong for both drums.** It comes from one drum, Big Rusty, which changes more than most. With all of it, a guess is often no better than turning the hit up.
2. That holds going DOWN too. From the hardest hit to 45%: 7.5 / 7.8 dB off with the full setting, 3.8 / 4.1 with half, 5.9 / 5.1 with no change of tone. So soft hits so far have been made too dull for drums like these.
3. **With half, guessing up works about as well as guessing down.** From 65% and 45% it clearly beats turning the hit up. From 90% there is nothing to gain: the hits are already nearly alike.
4. Half is the best share on both drums separately, so it wasn't picked to suit one of them. Still only two drums.

## Second use: the JMIND kick at 80% (muffled, half)
Page: `research/listen/JMIND kick placed at 80 percent.html`, everything by velocity, against the earlier copy (sample = hardest, full setting). **User's verdict:** "this is great and working more or less how i imagined."
Built with `anykick.py one jmind_one muffled at80 1 4.2`, then `crush_fit.py jmind jmind_one_at80 13150 8 jmind_crush_at80`; page `velocity_page.py`; checks `strengths.py`.

| velocity | slap 2-4 kHz against the lows, earlier | now | share of the first 80 ms at the ceiling, earlier | now |
|---|---|---|---|---|
| 100% | -10.3 dB | -6.7 | 33% | 49% |
| 80% (the sample's spot now) | -16.2 | -9.8 | 1% | 33% |
| 60% | -20.5 | -12.2 | 0% | 3% |
| 30% | -26.0 | -15.6 | 0% | 0% |

A clipped sample needed two extra rules for hits above its own spot (`anykick.harder`); without them the pitch at 95-100% was wrong (about 60 Hz at 10 ms instead of about 105):
1. **Match the drum before the ceiling, not after.** The thump is already at the ceiling and can't get louder, so matching the clipped result blew up the ringing tones instead. Below 200 Hz nothing is corrected at all.
2. **Hold the bend at the sample's own amount above its spot.** The low ringing tones were learned around that exact pitch drop; with a stronger bend they stop fitting and drown the thump. So for clipped samples harder hits do not bend more. Below the spot the bend shrinks as before.

**How much of this is specific to JMIND?** Its pitch (58 Hz) was also written into `overdrive.py`; fixed since, see the DEMON kick below. Otherwise no rule looks for this sample, but the whole route for clipped samples was built on it and has met no other. Given by hand: the start point (4.29 ms, to skip the tick), "clipped", rate and bits from the file, and the first guesses for bend and fall in `anysound.sh` (start=73, fall=68, drive 2.5). Unruly and SM Drums needed none of the clipped rules. Next proof: a sample it has never seen, with nothing adjusted.

The peak stays at the ceiling from about 60% up, so the hardest hits get denser and brighter, not louder. If accents should stand out more, that is the plugin's separate volume curve.

## Third use: DEMON.IT sample 1, the first clipped sample it had never seen
A synth kick in 808 style (the user's words), 8 bit, 11163 Hz, 0.29 s, **63% of it at the ceiling** (nearly a square wave), pitch falling slowly from about 300 to 33 Hz. Exported with `itkick.py` (now reads packed samples too). Page: `research/listen/DEMON kick placed at 80 percent.html`. **User's verdict:** "the end result is extremly close to the sample", but concerned about new rules for every sample. Fixed or shrinking pitch drop: not answered yet.
Next test kicks: ordinary ones, which the user is looking for. DEMON sample 39 is out: "super quirky", warbly trail at the end, no way to say what success would sound like.
`SKIP_PAGE=1 AT=80 CRUSH="11163 8" bash anysound.sh ../out/jmind/01_demon_kick_C-5_no_interp.wav demon 0 clip x`; the version with a fixed drop: `anykick.py one demon_one muffled at80fix 1 4.2 .5 0`, then `crush_fit.py`.

**Untouched it failed:** 58% of the thump unexplained (JMIND 15%), wrong pitch, no boom. (That run is kept in `out/kicks/asis/`.) Five hidden assumptions from earlier kicks, each replaced by a rule that reads the sample. JMIND's layers and its 80% copy rebuild to exactly the same sound with all of them in (difference 0.0), except the first: new JMIND runs would now start from their own guesses (12% unexplained instead of 15%).

| what went wrong | rule now |
|---|---|
| first guesses for the pitch drop were JMIND's (three times too fast), 58 Hz written in | `glide.py` reads drop, speed and resting pitch from the time between zero crossings, which survives clipping. Unexplained 58% -> 10% |
| a ringing tone of size 10 billion, measured on the tail, exploding at the start | no tone more than 30 times louder than the sound it was measured on; tail tones not louder at the start than the sample is at that pitch (`ringany.py`) |
| the deepest band measured in the first 60 ms, but this kick gets there at 90 ms: boom turned down 40 dB | if under a fifth of 25-60 Hz arrives in 60 ms, measure until 90% has (`lows_until`; other kicks 59-98%, this one 0%) |
| sample cut off while still loud, copy hummed on | `dead_stop`: the copy stops there too, at every velocity |
| soft hits hummed at 156 Hz: overtones of the clipping, learned as ringing | with a dead stop there is no quiet tail behind the thump, so that layer is left out (-11 -> -31 dB against the lows) |

At its own spot: 95-99% the same wave below 200 Hz, 61% at 200-400; levels per band off by 0-1.6 dB; mids off 0.13 octaves without the effect (JMIND 0.51).

**New control, `follow`:** 1 = the pitch drop shrinks on softer hits (real drums; at 30% this kick starts near 80 instead of 130 Hz), 0 = the same drop at every velocity (drum machines). Both are on the page. Above the sample's spot the drop is held either way.

## Limits
- One hit per place. Real strengths were used, so this shows what happens when the user places the sample correctly; a wrong guess is not tested.
- Tone levels only. Pitch bend and ring detail are not scored.
- The first comparison was unfair (a fixed start point) and made guesses look worse than they are: 11.4 dB instead of 5.4 in the worst case.

## Next, with the user's go
- Done: half is now the starting value for muffled kicks (`anykick.HOWMUCH`; open stays at full, untested). The JMIND copies were made before that, with the full setting.
- Useful range for placing a sample: about 75-100%. By the numbers 65% still beat turning the hit up, but the ear decides.
- In the plugin: "how much the tone changes" as a knob per sound.
- Learn the settings from several drums instead of one.
- Test wrong placement: a 100% hit called 80%, and the other way round.

## The tom-like ring on quiet hits (23 Dec 2026)
**User on Unruly, learned from the 100% hit:** "the ringing from your 67% and lower in the guess version sounds much higher pitched than on the real drum, almost like a tom sound. actually, i suspect the ring is just too high throughout the range, but it's masked by the louder slap". Both parts are right.

**1. Quiet hits.** 90-93% of the guess's ring at 24-45% was ONE tone at 201 Hz (real drum: 28-31%, spread over 105-190 Hz); 190-260 Hz was 10-13 dB too loud.
Cause: the beater push is a smooth pulse, which has blind spots (frequency x contact time about 1.75; at 8.5 ms that is 206 Hz). In the recorded hit this tone sat in one, so the fit gave it a huge size (25, its neighbours 0.4-5). A softer hit has a longer contact AND a smaller pitch bend, and both move the tone out of the blind spot: up to 19 dB louder against the thump. The matching then cut 200-400 Hz by up to 40 dB and still couldn't get rid of it.

**Fix (`noise.steady`, `STEADY=1` for `anykick.py`, off by default until the user has heard it):** thump tones above the push's main range keep exactly the recorded hit's sound while the beater is on the skin, turned down along the push's overall slope (`SLOPE`). After that they glide as much as the softer hit does. The low tones are not touched. No rule per kick; the recorded hit itself stays the same.
Tried and dropped: correcting only the size (lows wrong near 100%), size plus phase (worse), fixed contact time only (tone still 8 dB too loud, the bend gets it out), size and phase after the push (deep lows 3-7 dB down).

Unruly from hit 8, real / before / fixed (ear-weighted centre of the ring at 30-90 ms, and share of the strongest tone at 90-250 ms):

| | 24% | 45% | 67% | 80% | 100% |
|---|---|---|---|---|---|
| pitch, Hz | 156 / 197 / 164 | 153 / 193 / 169 | 156 / 176 / 176 | 166 / 175 / 183 | 184 / 197 / 198 |
| strongest tone, % | 31 / 93 / 48 | 28 / 90 / 46 | 21 / 70 / 42 | 27 / 35 / 38 | 27 / 32 / 32 |
| 190-260 Hz, copy minus real, dB | 13 -> 2 | 12 -> 3 | 10 -> 5 | 3 -> 2 | 0 -> 0 |

Average miss over 40-500 Hz and all velocities, dB: Unruly 3.8 -> 2.9, SM Drums 3.6 -> 3.6, HQ Rock from 75% 3.6 -> 3.4, HQ Rock from 100% 4.8 -> 5.2 (worse). JMIND and DEMON practically unchanged.

**2. All velocities.** The hit-to-hit variation raises the ring's pitch: Unruly at 100%, 30-90 / 90-250 ms: recorded hit 190 / 202 Hz, all four real takes 171-190 / 189-202, copy without variation 185 / 198, copy with variation 198 / 215. HQ Rock did the same (130 -> 140). NOT fixed yet.

**HQ Rock's quiet hits are a special case.** From hard to about 12 dB softer, 200-400 Hz falls 0-13 dB against the thump in the other six sets (anechoic, damped, Big Rusty, Big Rusty open, SM, Unruly), which is what the muffled setting has. HQ Rock's softest hit falls 22-28 dB. Its loudness was evened out, so it was probably played much softer than 12%-steps suggest. Don't bend the setting to fit it.

Pages: `Unruly kick, tom ring fixed.html`, `HQ Rock kick, tom ring fixed.html`. **User's verdict:** "unruly is better, but hq rock is definitely a bit worse than before. the soft to loud hits now have little variation in them. but let's leave it for now." So `STEADY=1` stays OFF by default; HQ Rock is parked.
