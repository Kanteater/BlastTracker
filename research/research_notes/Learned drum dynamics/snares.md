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

## Built (24 December 2026)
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

## First verdict and two fixes (24 December 2026)
The user: "the snares sound almost exactly like the real thing, and the dynamics are very believable". But the echo-free recipe sounded grainy or distorted, worst in beats, and the overtones of the echo-free and birch snares rang too loud on quieter hits. Both were measurable.

**Grain: the ring was partly made of hiss.** Between 200 and 1200 Hz equal hits of the real drums are 68-95 % alike (`alike.py`), so that range rings; the recipes made 50-99 % of it from noise, new on every hit.
- Tones above 100 Hz cost the fitter too much. `cost()` is now 6 / 5 / 8 / 18 nats at 100 / 500 / 1500 / 3000 Hz (was 7 at 100 up to 18 from 500 on).
- The pitch was nailed down when the first guess said "no drop". The echo-free drum slides from about 190 to 180 Hz, so its overtones could not be followed. Now it is always free.
- A finished recipe can be worked on further: `python fit.py <name> <start> <passes> <steps> <recipe>`.
- Hiss in the echo-free recipe: 81 -> 1 % at 300-420 Hz, 57 -> 8 % at 420-600 Hz. Still 40 % at 600-850 Hz.
- Average miss, before -> after: birch 1.1 -> 0.6 dB, SM Drums 1.4 -> 0.9, Naked Drums 1.2 -> 0.8, echo-free 1.4 -> 0.9. The fitter now needs 50-115 tones and 6-7 minutes per drum.
- On the SM Drums kick the new fitter also gets closer (0.9 -> 0.7 dB, `smT.npz`). The kick recipes in use were not replaced.

**The gap before the wires.** Real snares go quiet up high for a few ms between the stick's crack and the wires. The recipes had up to 16 dB too much there. `wires.read()` now takes the gap and the start of the wires from the recording.

**Overtones follow velocity more than the rest of the drum** (`ringing.py`, `behave.choked`). Loudest overtones against the heard loudness, extra dB per dB of strength after 70-150 ms: echo-free 0.7, birch 0.3, SM Drums 0.2, average of 12 drums 0.2. The echo-free drum with its wires off: -0.2, so it is probably the wires that choke the ring on soft hits. Drums differ, so it is an amount per sound ("choke"): echo-free 1, birch 1.2, SM Drums 0, unknown drums 0.7. Too loud on soft hits (early / 70-150 / 130-250 ms), before -> after: birch 1.9 / 4.7 / 7.3 -> 0.7 / 0.2 / 2.2 dB; echo-free 0.6 / 3.7 / 2.5 -> 2.4 / -0.2 / -0.9.
- Not solved: on its very hardest hits the echo-free drum rings 4-8 dB longer than the recipe.

Page: `listen/Snares, grain and ringing.html` (`snare_page2.py`), old against new.

## Second verdict and the loud hits (24 December 2026)
The user: "the ringing is solved", but the grain was still there: only on the loudest hits, mostly in the ring-out, and much weaker with the wires off. Then: "i suspect it's something about the way the recipe scales upwards". Right both times. Their verdict on the trial with these fixes: "\"new trial\" is working. let's do it".

**The rattle never stopped** (`settle.py`). On the real echo-free drum the wires' pulse is about 0.5 deep on every hit, soft or hard, then it settles: after about 37 / 45 / 85 / 115 ms at -12 / -7 / -0.5 / +3 dB against an 80 % hit. Naked Drums does much the same. The recipe made it deeper on hard hits and let it run through the whole ring-out. Now `wires.stop()` = 87 ms x 10^(.038 x dB), equal depth.

**Loud hits crack, they don't hiss** (`loud_growth.py`, `loudest.py`). Near the top the crack of nearly all 16 snares grows faster than the wires right after it. Echo-free, highs, from the 80 % hits to the hardest (+3.8 dB): crack +8 dB, wires at 10-80 ms +2, ring-out up to +15; the recipe did +5 / +4 / +4. Now `behave.snap()`, starting at about 76 % strength, with an amount per drum (`loud`): echo-free 0.7, Unruly 0.7, Big Rusty 0.4, Naked Drums 0.3, birch 0.2, SM Drums 0; unknown drums 0.5.
- `loudest.py` said 1.25 for Naked Drums, but its loud hits span only 3 dB; at 100 % that overshot, 0.3 fits best.
- The ring-out grows only about a third as much as measured on the echo-free drum, because the user found the full amount "too much" and none "too little": "a subtle increase would probably be good".

**Freak hits** (`freaks.py`). One 95 % hit "sounds like a different drum": 360 Hz stuck out by 11 dB. Overtones up to 6 % apart were chained into one group, so 360 and 420 Hz moved together, and the random numbers had no limit. Now a group is what lies within 4.5 % of its strongest tone (`behave.spots`), and no draw goes past 1.7 times the usual spread (`behave.tame`). Snares only; the kicks are sample-identical to before.

**Two more kits.** Unruly Drums 14-inch (average miss 0.4 dB) and Big Rusty 14-inch (0.6 dB; never used to learn a rule). Overtone amount (choke): Unruly 0, Big Rusty 0.3.

At 100 % against the real hardest hits, all bands, average miss before -> after: echo-free 2.1 -> 2.0 dB, birch 1.7 -> 1.5, SM Drums 1.6 -> 1.2, Naked Drums 2.4 -> 1.9, Unruly 1.6 -> 1.5, Big Rusty 1.3 -> 1.1.

Known and not done: the first spike of the real crack, about 1 ms long, is 3-7 dB too weak in the highs, because the noise smears it out. On loud hits the echo-free drum's 278 Hz overtone is about 6 dB too weak.

Page: `listen/Snares, all six kits.html` (`snare_kits_page.py`), new against before against the real drum.

## Third verdict: the click and the ring (24 December 2026)
The user on the six kits: "a big improvement. the freak variations are gone, and the crusty grindy sound is mostly gone too", but the attack "doesn't have quite the same transient crack as the real drums", and Naked Drums' overtones are "too loud and ringy" and hold a steady, "tonal" pitch where the real ones drop. Right on all counts. Agreed plan, built as a trial:

**A click of its own** (`tick.py`, `tune_snares.py`). A real strike starts with one spike of about 1 ms that is nearly the same in every take of the echo-free, birch and Naked drums (less so on the others). Hiss needs time to build up, so the recipe smeared it over 3 - 10 ms, 3 - 6 dB too weak at 3 - 8 kHz. Now it is a pulse made from ten loudness values over pitch, no waveform stored. `tune()` turns the pulse and the hiss right after it up and down until the strike is as sharp as in the average of the real takes; what is left is mostly under 1 dB. It follows velocity by the same rules as the rest. A first version read from one hit only took away more hiss than it gave back on three drums.

**The ring of a typical hit** (`ring.py`). The hit Naked Drums was fitted to has a 390 Hz overtone 7 - 10 dB louder than other hits of the same strength. With several takes, every overtone is now corrected to their average (at most 14 dB). A single sample stays as it is.

**Overtones slide down** (`slide` in `behave.hit`). Naked Drums, hardest layer against 130 ms and later: 292 -> 264 Hz, 435 -> 384 Hz, 9 - 13 % within about 0.2 s; at 80 % only about 5 %. The recipe did 6 % at any strength. The extra slide goes with force squared, 12 /s, and only adds the difference to the fitted hit. Only on Naked Drums (0.11): on the echo-free, birch and SM drums the overtones really are steady, and on Unruly and Big Rusty they are too crowded to follow for certain.

**A mistake found.** Naked Drums' files are all about equally loud, so picking its softer hits by loudness gave the softest layer for both 80 and 40 %. Its own velocity map (25 % per layer) is used now. With that, its overtones aren't choked on soft hits at all (choke 0.7 -> 0), its loud hits crack more (0.3 -> 0.6), and it gets duller on soft hits about twice as fast as a usual snare (`amount` 2).

Average miss against the real drum, all bands, before -> after (first 30 ms / 30 - 120 / 120 - 350):
- 100 %: echo-free 1.8 -> 1.6 / 1.1 -> 0.9 / 3.5 -> 3.0 dB, birch 1.3 -> 1.2 / 1.5 -> 1.2 / 2.0 -> 1.7, SM 1.6 -> 1.4 / 1.2 -> 1.3 / 1.9 -> 1.4, Naked 2.8 -> 3.0 / 2.3 -> 2.0 / 3.0 -> 2.4, Unruly 1.8 -> 1.6 / 1.3 -> 1.2 / 1.4 -> 1.6, Big Rusty 1.0 -> 0.7 / 1.4 -> 1.4 / 1.6 -> 1.6.
- 40 %: mostly a little better; Naked Drums still furthest off (4.2 -> 3.9 / 2.6 -> 2.3 / 3.8 -> 3.1).
- Still weak: Unruly's click is 5 dB too weak at 1 - 2 kHz. The kicks are sample-identical to before.

Page: `listen/Snares, click and ring.html` (`snare_kits_page.py`), new against before against the real drum, and each fix alone.

## Hands-off: one sample in, no numbers per drum (24 December 2026)
The user on the click and the ring: "sounds good!", but "i want to make sure we haven't veered off into make specific rules for each drum". Fair: the engine has no rule for any one drum, but some numbers per drum (choke, loud, slide, amount, wire length), the hit to copy and the takes to average had been chosen by hand, most of all on Naked Drums. "The goal here is to have it be as drag-and-drop as possible, with a bit of manual tweaking at the end for polishing or mixing up the sound."

**Benchmark:** the approved six are locked in `research/out/recipe/benchmark-snares-2026-12-24/` (recipes, sounds, real hits, code = commit 178a5cb). Never write there.

**`drop.py <file> <name> [strength %]`** does everything by itself: cuts the sample (starts at the strike, ends 60 dB down), three fits side by side, best one stays, wires, click tuned to this one recording. What one hit can't show is a typical snare, the average of the six kits: choke 0.4, loud 0.5, slide 0, amount 1, the ring as it is in the sample.

**Test:** one hit per kit at about 80 %, drawn at random, never the one used before (echo-free 4_2, birch 7_2, SM 28_4, Naked 4_7, Unruly 4_2, Big Rusty 8_3). Not fully blind: the velocity rules were learned partly from the echo-free drum and other snares, and the typical values come from these six kits. SM Drums, birch and Big Rusty were never used to learn the velocity rules.

**Three things only this test brought out** (all fixed for every sound, none for one drum):
- *A swallowed line.* Since commit 0cc28c7 a comment in `fit.py` had cut off the rest of its line, so the first of the three starts threw away the pitch drop it had just measured (`bend_guess`). It only matters where the pitch clearly drops: of the six, Naked Drums. For the other five the guess is "no drop", so nothing changes, in the benchmark either. It did not cause the failure below: with the line repaired the first start still found only 31 % of Naked's lows, another start saved it.
- *Length.* With 1.5 s of sound all three starts lost Naked Drums' main note (lows as a wave 7, 0 and 68 %; it built a 115 Hz note with a big drop and filled the rest with noise). With 0.8 s: 91, 99 and 51 %; with 0.4 s: 96, 99 and 90 %. Now 0.8 s at most, as in the benchmark. The program also checks itself: under 80 % it tries three more starts.
- *The click was tuned to the wires.* `tick.attack` took the loudest moment of the first 15 ms as the spike. On SM Drums that was the wires, so the click got 17 - 21 dB too loud above 8 kHz, in the benchmark too (left as approved). The other five are within about 5 dB. The earlier remark that SM Drums' click is too weak up high was this mistake.

**Results** (`drop_check.py`; average miss against the average real hit, all bands and moments, dB; floor = half the real hits against the other half):

| | Echo-free | Birch | SM | Naked | Unruly | Big Rusty | all |
|---|---|---|---|---|---|---|---|
| 100 % hands-off | 2.6 | 1.5 | 1.7 | 2.2 | 1.4 | 1.3 | **1.8** |
| 100 % same, with my numbers per drum | 2.3 | 1.6 | 1.4 | 2.2 | 1.3 | 1.3 | 1.7 |
| 100 % benchmark | 1.8 | 1.4 | 1.4 | 2.5 | 1.5 | 1.2 | 1.6 |
| 80 % hands-off | 1.8 | 1.0 | 1.3 | 1.1 | 0.9 | 1.1 | **1.2** |
| 80 % benchmark | 1.0 | 0.9 | 1.1 | 1.4 | 0.7 | 0.8 | 1.0 |
| 40 % hands-off | 2.0 | 1.9 | 2.1 | 2.9 | 1.8 | 2.2 | **2.1** |
| 40 % same, with my numbers per drum | 2.5 | 2.1 | 2.0 | 2.6 | 1.7 | 2.2 | 2.2 |
| 40 % benchmark | 2.5 | 2.6 | 1.7 | 3.1 | 2.2 | 2.1 | 2.4 |
| floor | 0.6 | 0.7 | 0.7 | 0.5 | 0.4 | 0.8 | 0.6 |

- The numbers per drum hardly matter (0.1 dB on average). The typical snare will do.
- What is left at 80 % is mostly the sample itself: each recipe is about as far from its own sample as one real hit is from the average hit. The echo-free sample happens to ring 8 - 9 dB less than usual at 250 - 320 Hz, and so does its recipe, so its hard hits ring too short. One sample can't show that; the Ring knob is for it.
- Hit to hit the recipes vary a little more than the real drums (0.7 - 1.2 dB against 0.4 - 0.7).
- 3 - 5 minutes per sample.

Page: `listen/Snares, hands-off.html` (`drop_page.py`), hands-off against the benchmark against the real drum.

**Verdict:** "honestly, these sound great and on average better than the previous benchmark". The numbers say about even: 2.16 dB against 2.11 for single hits against single real hits (one real hit against another: 1.28). Hands-off is closer on Naked Drums at every strength, on soft hits in general and on SM Drums' click; the benchmark on loud hits, most of all the echo-free ring. So this measure doesn't hear all that the user hears. Saved, locked: `research/out/recipe/hands-off-snares-2026-12-24/`.

## First new sample: Znare from jmind.it (hands-off)
Page: `Znare from jmind.html`. Two versions, fitted separately: C-5, and A-4 (how the song plays it, 169 times). 80 s each. Clean recipe against the sample at 80 %: mostly within 1 dB per octave and moment, 3 at worst. **Verdict:** "this is a good result", but "the wire rattle is really overdone and decay longer and more linearly than the sample"; fine as a first fit if the decay can be dialed.

General things it brought to `drop.py`: samples straight from an .it file at any note (`itsample.py`); a sample cut off while it still sounds is fitted only up to there; flat tops and the sampler's rate become pedals after the fit; the main note is looked for from 75 Hz up instead of 110 (the six kits keep theirs).

Measured after the verdict: the sample's hiss holds until about 160 ms, drops 6 dB within 30 ms and stops dead at 287 ms (C-5); the recipe goes down in a straight line and rings some 300 ms on. No rattle pulse was found (depth 0), so all of it is hiss. 20 % of the energy over 1.3 kHz lies above half the sampler's own rate: sampler grit, which the engine counts as wires. **Knobs for it** (`knobs.py`, live page `Znare, wire knobs.html`): level (`wires`), decay (`loose`, one curve for all of the wires) and, new, a gate (`gate`: when they start to drop; `release`: how long until they are 40 dB down, .1 s unless set). The user on the gate at .1 s: "it cuts off a bit too abruptly, but i think this is the right direction" (had it at 335 ms on C-5). Untouched they change nothing. Closest to the sample with .1 s release: decay 100 %, gate 280 ms (C-5; the sample stops at 287) and 300 ms (A-4; it stops at 342): the hiss is then off by 0.8 and 1.4 dB instead of 1.7 and 2.7, counting the silence after its end.

**The user's setting for Znare:** gate where the sample stops, release 240 ms: "sounds natural-ish", "plausibly snare like". And: "the sample is longer when lower so that setting will [have] to correlate". So the setting is stored as `gate=end` (`drop.py set <name> gate=end release=.24`, kept in `<name>_set.json`, put on by `open_()`): 287 ms at C-5, 342 at A-4. A-4 was heard at 280, not yet at 342.

**Idea:** fit tracker samples without the sampler's steps and let the crunch put them back.

## Five FL Studio snares (hands-off, private test only)
Page: `FL snares.html` (sliders per snare; the metal snare also with its real hits). Not judged yet. One sample each, nothing set: HQ Metal hit 6 of 8 (171 s), 808 (53 s), 909 (64 s), Ring Snare (97 s), Industrial 3 (93 s). At 80 % against their samples: within 1 dB per octave and moment nearly everywhere; worst 3 dB (808 at 500 Hz late, 909 at 1 kHz), Industrial 4 dB short at 8 kHz in the first 30 ms.

New general rule: a sample that stops while it still sounds starts from the user's Znare setting (gate at its end, release 240 ms): 909 and Industrial here.

**HQ Metal against its other seven hits** (`drop_real.py`; the kit is levelled, so strengths are guessed as even steps): recipe 3.1 dB off, the sample with only its volume changed 2.9. So by this measure our snare behaviour gains nothing on this kit. Down to about 40 % both stay about 2-3 dB off; the softest two real hits are 7-13 dB hissier over 2 kHz in the first 30 ms, which the recipe doesn't do (5-6 dB off). At 100 % the real one gains 7 dB at 1 kHz in the attack, ours 1. Nothing was tuned to it: kits like this misled us with the kicks.

## Next
1. More new samples through `drop.py`; does the crack fade or stay on soft hits (no answer yet)?
2. Then FL Studio snares, a tracker snare, and the explosion told that it is a snare: "we'll try fl studio and others after it's confirmed working on these".
