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

**How much of this is specific to JMIND?** One leftover is truly JMIND's: `overdrive.py` has its pitch, 58 Hz, written in as the starting point for the thump. TO FIX before the next clipped sample: take the pitch `thump.py` found. Otherwise no rule looks for this sample, but the whole route for clipped samples was built on it and has met no other. Given by hand: the start point (4.29 ms, to skip the tick), "clipped", rate and bits from the file, and the first guesses for bend and fall in `anysound.sh` (start=73, fall=68, drive 2.5). Unruly and SM Drums needed none of the clipped rules. Next proof: a sample it has never seen, with nothing adjusted.

The peak stays at the ceiling from about 60% up, so the hardest hits get denser and brighter, not louder. If accents should stand out more, that is the plugin's separate volume curve.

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
