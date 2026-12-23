# Openly licensed drum kits for learning strike dynamics

Researched 2026-12-21. No audio or archives were downloaded. Hit counts come from repository file listings and mapping
text, not marketing, unless marked otherwise.

- **[V]** I read it at the primary source (licence file, file listing, mapping text, maker's page or user guide)
- **[R]** reported by someone else and not confirmed
- **[I]** my inference

"5x4" means 5 strength layers with 4 repeats each.

## 1. Bottom line

- **Snares are well covered, kicks are not.** Open kits with counted hits and apparently natural levels add
  **8 kicks and 19 snares** to what we own. (7 kicks if two kits used the same 20" marching drum.)
- Three more DrumGizmo kits bring that to **12 kicks and 22 snares**, but their hit counts are unknown.
- **Karoryfer kits share drums.** Frankensnare, Unruly and Big Rusty list 16 snares between them, but only 13 are different.
  Split training and test sets by physical drum, not by kit, or the test will leak.
- **SM Drums is not shown to be public domain.** The author's own words are a custom "royalty free ... free use" licence.
  It says nothing about training models (section 4).
- None of the licences I read mentions model training. CC0 is the cleanest, then CC BY with credit.

## 2. Summary table

New drums only. Links and evidence are in section 3.

| # | Kit | Licence | New kicks (hits) | New snares (centre hits) | Mics | Level | Size |
|---|---|---|---|---|---|---|---|
| 1 | Frankensnare 2.100 | CC0 | 0 usable as kicks | **12** (6-11 layers x4) | top, bottom, overhead separate | likely natural [I] | 366 MB |
| 2 | Big Rusty Drums 1.100 | CC0 | 1 (14x4) | 0 (its 14x8, 10x4, is very likely Frankensnare's) | close, overhead, snare top/bottom | likely natural [I] | 620 MB |
| 3 | Unruly Drums 1.100 | CC0 | 1 (8x4, 3 wire settings) | 1 (14", 8x4); other 2 are Frankensnare's | top/bottom or in/out, overhead | likely natural [I] | 676 MB |
| 4 | MuldjordKit 3 | CC BY 4.0 | 2 (25, 26 hits) | 1 (56 hits) | 16 channels | not stated | 2.54 GB |
| 5 | DRSKit 2.1 | CC BY 4.0 | 1 (22 and 24 hits) | 1 (49 hits) | 13 channels | not stated | 2.80 GB |
| 6 | Swirly Drums 1.104 | CC0 | 1 (22x4), maybe Unruly's drum | 1, **brushes only** (12x4) | 2 per drum | likely natural [I] | 869 MB |
| 7 | Gogodze Phu Vol II | CC0 | 1 (6x4) | 1 (6x4) | 7 separate | likely natural [I] | 140 MB |
| 8 | Virtuosity Drums 0.925 | CC0 | 1 (4x4) | 1 (36 steps, no repeats) | 6 positions | likely natural [I] | 1.23 GB |
| 9 | silkfist Pearl Brass 14x8 | CC0 | 0 | 1 (4x4) | mono | looks natural [V, waveform] | small |
| 10 | CrocellKit 1.1 | CC BY 4.0 | 1 (unknown) | 1 (unknown) | 15 channels | not stated | 5.65 GB |
| 11 | Aasimonster 2.1 | CC BY 4.0 | 2 (unknown) | 1 (unknown) | 16 channels | not stated | 2.42 GB |
| 12 | ShittyKit 1.2 | CC BY 4.0 | 1 (unknown) | 1 (unknown) | 8 channels | not stated | 370 MB |
| 13 | quartertone (Freesound) | CC BY 4.0 | 1 (16x1, 6 tunings) | 2 (16x1, 7 tunings each) | stereo mix | **looks normalised** | per pack |
| 14 | sandyrb (Freesound) | CC BY 4.0 | 0 | 6 (8-10 x1) | up to 11 | mostly **re-set by hand** [I] | per pack |
| 15 | Salamander | Public domain | 1, maybe 2 (about 32 hits) | 1, maybe 2 (about 45) | one stereo mix | **normalised** (author) | 388 MB |
| 16 | Judd Madden kit | informal "no copyright" | 1 | 1 (up to 11 layers [R]) | stereo with room | not stated | 62 MB |

### What the licence classes allow (my reading, not legal advice)

| Class | (a) Private analysis | (b) Training | (c) Shipping a model or derived settings |
|---|---|---|---|
| CC0 / public domain | yes | yes, no copyright condition; not named in the text | yes |
| CC BY 4.0 | yes | allowed with credit, per Creative Commons and Freesound | yes, keep a public credits list |
| CC BY-SA | yes | yes | risk: the result may have to carry the same licence |
| Custom "royalty free" | probably | **silent** | **silent**: ask first |
| NC / ND | avoid | avoid | avoid |

Creative Commons says credit and share-alike conditions apply only when works or adaptations are
[publicly shared](https://creativecommons.org/using-cc-licensed-works-for-ai-training-2/) [V]. Sharing a ShareAlike-based
model would mean using the same licence, if that condition is followed. More on this in `own_data_and_licensing.md`.

## 3. The kits

### Karoryfer Samples (all CC0 1.0)

The CC0 text is in each repository [V]. Release assets exist and sizes come from GitHub's release data [V].
The guides and shop pages don't state sample rate, bit depth or processing. The mappings give each layer full playback gain at its
top, which suggests the files carry their own natural level [I]. **Check this on the first download.**
The Big Rusty guide (2019) still carries a "Copyright 2019 Karoryfer Lecolds" line; the repository licence is CC0.

**Frankensnare** - [release zip](https://github.com/sfzinstruments/karoryfer.frankensnare/releases/download/v2.100/Frankensnare_2100.zip),
[page](https://shop.karoryfer.com/pages/free-frankensnare), [licence](https://github.com/sfzinstruments/karoryfer.frankensnare/blob/HEAD/license).
Four repeats throughout; top, bottom and overhead are separate files [V]. The drums, from its user guide [V]:

| Snare | Centre layers | Snare | Centre layers |
|---|---|---|---|
| 10x6 Gretsch ash | 6 | 14x5 Ton (Poland, 1950s-60s), skin heads | 6 |
| 12x5 Pearl steel | 7 | 16x7 sapele | 11 |
| 13x9 birch, converted RMIF tom | 6 | 20x6 poplar | 6 |
| 14x5 DW maple | 7 | 20x12 alder | 7 |
| 14x6.5 Pearl Masters maple | 11 (muted: 7) | 22x5 mahogany | 8 |
| 14x8 Pearl Free Floating aluminium | 11 | 14x8 Szpaderski birch | 9 |

- Most also have sidesticks (4-7 layers); some have rimshots or brushes.
- Oddities, not counted: objects on an 18x16 tom, rice and paperclips in a 22x14 kick, stacked snares, and two sets of snares
  buzzing around a kick (3 and 7 layers).

**Big Rusty Drums** - [release zip](https://github.com/sfzinstruments/karoryfer.big-rusty-drums/releases/download/v1.100/Big_Rusty_Drums_1100.zip),
[page](https://shop.karoryfer.com/pages/free-big-rusty-drums). About 2.3 GB unpacked.
- Kick 24x18 Szpaderski: 14x4 damped, 6x4 undamped.
- Snare 14x8: centre 10x4, edge 7x4, rimshot 6x4, sidestick 4x4, mallet and brush 8x4.
- Toms 14x14, 15x15, 18x16, and a 22x16 RMIF kick played as a tom: 6-8 layers x4, plus mallets and brushes.

**Unruly Drums** - [release zip](https://github.com/sfzinstruments/karoryfer.unruly-drums/releases/download/v1.100/Unruly_Drums_1100.zip).
- Kick: 20" marching drum with snare wires, 8x4 in each of 3 wire settings. The "clean" setting is the ordinary one.
- Snares: 14" Trixon (1960s), 13" converted tom, 22". Centre 8-9 layers x4, edge 7x4, rimshot 6x4 on the 13" and 14".
- All three were also hit with wires off (6-7 layers x4). Good for **separating the drum from its wire buzz**.
- The guide says the kit is not hit hard enough for extreme metal.

**Swirly Drums** - [release zip](https://github.com/sfzinstruments/karoryfer.swirly-drums/releases/download/v1.104/Swirly.Drums_1104.zip).
**The snare is brushes only, and the guide calls it a brushed kit**, so treat the toms as brushed too.
- Kick 20" marching: 22x4 with separate beater-side and front mics. The deepest open kick here. A cajon "kick" is 13x4.
- Snare: centre 12x4, edge 10x4. Toms 8, 10, 12, 13, 16": 9-12 layers x4. Djembe and darbuka 12x4, bongos 10x4.

**Gogodze Phu Vol II** - [repository and release](https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii).
Kick 6x4, snare 6x4, 3 toms 5x4, in 7 separate mics. The readme says "you can do whatever you want with it". Vol I is hand drums and a cajon.

**Shared drums:**
- 22x5 snare: the Frankensnare guide says it is the same drum as in Unruly, tuned higher [V].
- 13x9 snare: both guides describe a converted RMIF tom with a "pixelated" bottom mic, so very likely the same [I].
- 14x8 Szpaderski snare: both guides mention its broken original wires, so very likely the same as Big Rusty's [I].
- 20" marching kick in Swirly and Unruly: may be the same drum. Not settled.

### Virtuosity Drums (Versilian Studios with Karoryfer, CC0)

[Repository and release](https://github.com/sfzinstruments/virtuosity_drums), v0.925, 2026-04-21 [V].
- Jazz kit. The drummer played freely louder and softer instead of in fixed layers, giving "up to 36 dynamic levels with no round robins" (guide) [V].
- Files: snare centre 36, off-centre 36, cross-stick 16, rimshot 12; kick 4x4 with snare wires on and off; toms 16 steps each.
- Good for a continuous strength curve, useless for repeat-to-repeat variation.

### DrumGizmo kits (all CC BY 4.0, stated on each kit's wiki page [V])

The zips answered on 2026-12-21 [V]. Close mics are separate channels, with real bleed. Each drum is a list of individual hits with a
"power" value, not fixed layers. Whether levels were changed is not stated.

| Kit | Download | Drums | Counts |
|---|---|---|---|
| [MuldjordKit 3](https://drumgizmo.org/wiki/doku.php?id=kits:muldjordkit) | [zip](https://drumgizmo.org/kits/MuldjordKit/MuldjordKit3.zip) | Tama Superstar: 2 kicks, snare, 4 toms | kicks 25 and 26, snare 56, toms 9-11 |
| [DRSKit 2.1](https://drumgizmo.org/wiki/doku.php?id=kits:drskit) | [zip](https://drumgizmo.org/kits/DRSKit/DRSKit2_1.zip) | kick, snare, 3 toms | kick 22 and 24 (two techniques), snare 49, toms 18-24 |
| [CrocellKit 1.1](https://drumgizmo.org/wiki/doku.php?id=kits:crocellkit) | [zip](https://drumgizmo.org/kits/CrocellKit/CrocellKit1_1.zip) | kick (double pedal), snare, 4 toms | unknown |
| [Aasimonster 2.1](https://drumgizmo.org/wiki/doku.php?id=kits:the_aasimonster) | [zip](https://drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip) | 2 kicks, snare, 4 toms | unknown |
| [ShittyKit 1.2](https://drumgizmo.org/wiki/doku.php?id=kits:shittykit) | [zip](https://drumgizmo.org/kits/ShittyKit/ShittyKit1_2.zip) | 18" kick, 14x5 snare, 2 toms | unknown |

- The Muldjord and DRS counts come from SFZ ports of **version 1.0** ([Muldjord](https://github.com/sfzinstruments/DrumGizmo.MuldjordKit),
  [DRS](https://github.com/sfzinstruments/DrumGizmo.DRSKit)). The current versions may differ.
- The ports are smaller (329 MB and about 718 MB), so they are a cheap first look.
- The unknown counts are only inside the zips. Reading just a zip's index would answer it without a full download. I did not, since archives were off limits.
- Aasimonster: the page lists snare top and bottom mics but no snare in its drum list, so its 1 snare is my inference [I].
- `artstar-beta.zip` and `snare-position.zip` are on the same server. I found no licence for either, so don't use them yet.

### Freesound packs (need a free Freesound login to download)

Licences were read on the pack pages and on two files per pack for most of these [V]. Packs can mix licences, so log every file.
Uploaders can now state [generative AI preferences](https://blog.freesound.org/?p=2417). I saw none on the 7 sound pages I
checked, but they may not be shown there. Ask Freesound or check while logged in.

- **silkfist_engineering**, [Pearl Brass 14x8](https://freesound.org/people/silkfist_engineering/packs/45075/): CC0, 2026, 44.1 kHz/16-bit mono.
  Ghost, light, hard and rim x4. Waveforms grow with strength.
- **quartertone**: CC BY 4.0, 48 kHz/24-bit stereo.
  - Tama birch 14x8 (e.g. [pack 8833](https://freesound.org/people/quartertone/packs/8833/)) and Pearl brass 13x3, each at 7 tunings.
  - Each snare pack: 3 wire settings x 5 playing styles x 16 strengths, 1 hit each (counted fully for one pack).
  - [Kick 22x16](https://freesound.org/people/quartertone/packs/8586/): 6 tunings x 16 strengths. Also 4 toms.
  - Soft and hard waveforms are nearly the same height, so the level is probably lost. **Best source here for tuning.**
- **sandyrb**: CC BY 4.0, 48 kHz/24-bit, mostly 1 hit per strength.
  - [Pearl steel 13x3](https://freesound.org/people/sandyrb/packs/5979/) (10 strengths x 11 mics), Tama 13x3 (5988), Mapex 14x5.5 (5982),
    Tama Artwood 14x8 (5963), PDP birch 14x5 (5985, 9 files), [Ludwig 14x6](https://freesound.org/people/sandyrb/packs/5503/) (10 strengths x 8 mics).
  - Most have evenly stepped levels that look set by hand. The Ludwig looks closer to natural.
- **Minor:** [cSonor kick](https://freesound.org/people/gerudobombshell/packs/5756/) (CC0, 37 files),
  [CVLTIV8R Ludwig brass 14x6.5](https://freesound.org/people/CVLTIV8R/packs/43639/) (CC0, 288 files, processed),
  [pjcohen Dry Snare](https://freesound.org/people/pjcohen/packs/21517/) (CC BY, 26 files), Matias.Reccius X-Act kit (2863, CC0, 12+ snare hits, 1 kick hit).

### Others that are open

- **Salamander Drumkit** (Alexander Holm): [author, 2022-03-04](https://rytmenpinne.wordpress.com/2022/03/04/good-news-everyone/):
  "I've decided to public domain all my sampled instruments!" [V]. The [archive.org copy](https://archive.org/details/SalamanderDrumkit) still
  shows the older CC BY-SA 3.0. The author says samples were normalised, so use it for tone only.
- **Judd Madden kit**: ["No copyright attached or anything, use it for anything you like."](https://juddmadden.com/drum-samples.html) [V].
  An informal statement, not CC0. 118 samples, 32-bit WAV, room sound baked in. No repeats [R].

### Copyleft or unclear: keep apart

| Kit | Terms | Contents |
|---|---|---|
| [AVL Drumkits](http://www.bandshed.net/avldrumkits/) | CC BY-SA 3.0; its PDF says music and "other non-sample-library works can be licensed freely" [V] | about 5 layers, no repeats |
| [Sam's Sonor](https://github.com/sfzinstruments/SamsSonor) | CC BY-SA 4.0 [V] | kick 8 files, snare about 10 per hand, single hits |
| [Tchimera](https://github.com/michaelwillis/tchimera-drum-kit) (Tchackpoum samples) | readme: music CC0, derived kits CC BY-SA 4.0 [V] | kick 12x2 open, 10x2 damped; snare 15x2 centre, 14x2 edge, 12x2 rim |
| Tchackpoum Ludwig Black Cortex | "Creative Commons", no variant named (archived page); site unreachable today | kick 10x2, snare 13x4, 5 toms 9-11 x2 |

Tchackpoum has good data. Asking the maker (contact@tchackpoum.com) could unlock 2 kicks and 2 snares.

### Checked and not usable

| Source | Why |
|---|---|
| Pianobook | [Terms](https://www.pianobook.co.uk/terms-conditions/) forbid distributing derivatives and use as samples in a sampler |
| [Orange Tree](https://www.orangetreesamples.com/license-agreement) | Forbids any other sample-based product; silent on training |
| [99Sounds](https://99sounds.org/license/) | Free to use in projects, no redistribution; not open |
| JustAddDrums Terminator snare | 6x8, tempting, but "royalty-free" behind a mailing list; terms not read |
| MT Power Drum Kit | Closed plugin; EULA text not reachable |
| DrumMic'a, ML Drums, Analogue Drums free kits | Pages gone or unreachable; terms not seen |
| Strike Sound Home Kit | Terms not found |
| Michael Kingston / jRigg | Searches found nothing |
| StemGMD | CC BY 4.0, but the audio comes from Apple's Logic kits, so its origin is a concern |

## 4. SM Drums: what the licence really is

**Finding: a custom, non-exclusive "free use" licence. I found no public-domain statement by the author.**

| Who and when | Words | Source |
|---|---|---|
| Scott McLean ("SMM"), who recorded the kit. Post last edited 2014-10-08 | "I'm offering these drums and cymbal samples to the public royalty free (free of charge) to use in any audio/video production for both commercial and private use. This is a "free use" license." | [archived 2014-10-11](https://web.archive.org/web/20141011090711/http://forum.cockos.com/showthread.php?t=147296) [V] |
| Same post, last edited 2016-03-02 | Same text, headed "(Nonexclusive, royalty free license.)" | [archived 2019-09-21](https://web.archive.org/web/20190921150439/https://forum.cockos.com/showthread.php?t=147296) [V] |
| Suleiman Ali, collaborator, 2015-03-06 | "ALL of the content on this website is for FREE royalty free use by anyone for anything." He also invites mirroring | [KVR thread](https://www.kvraudio.com/forum/viewtopic.php?t=433571) [V] |

- McLean's post is about his own package (no velocity layers). It links the velocity versions as another sample set from the same drums.
  Ali [repeated the same notice](https://www.kvraudio.com/forum/viewtopic.php?t=425849) for his velocity kit on 2014-11-26 [V].
- McLean says a licence agreement is inside his download. I have not seen it. **Our local copy contains no licence terms** [V].
- "Public Domain" comes from the [SFZ Instruments page](https://sfzinstruments.github.io/drums/sm_drums/), not from the author.
- "Any audio/video production" covers music. It does not clearly cover a trained model or a plugin. Ali's "for anything" is broader, but he isn't the only rights holder.

**Who to ask for written confirmation:**
1. **Scott McLean**, Cockos forum user SMM: recorded and owns the samples.
2. **Tod Stillwell**, Cockos user Tod, todsvirtualinstruments.com: edited the version we have.
3. **Suleiman Ali**, KVR user Burzukh_Studios: made the multi-mic version.

**Our copy is the weaker version for this job.** Ali says Tod's kit is "completely differently edited / normalized", while his own is
"unprocessed and un-normalized to preserve their natural dynamics", with up to 127 layers and separate mics.
- Un-normalised [MegaReaper kit](https://drive.google.com/file/d/1u1ug6arg2u9mXxhuGp6LlA9XKNMVRkAR/view) and
  [Multi-Mic samples](https://drive.google.com/file/d/0B8sahgYlFzKrS0dDR2NuQm8wR0U/view), 1.4 GB. Links listed by the authors; I did not test them.
- McLean's own package adds a second kick, a 1969 Ludwig 14x18.
- Our copy has 1 real kick and 2 real snares. Its third snare is a processed version of the 1965 one, per the manual.

**Already owned, for the count:** SM Drums 1 kick, 2 snares; Naked Drums (CC BY 4.0) 1 kick, 2 snares, 5 toms.

## 5. Second tier

- **[VCSL](https://github.com/sgossner/VCSL)** (CC0, about 3.9 GB): many different struck objects, few layers each [V].
  Three modern concert snares at 3-5 layers x2, rope-tension snares 3-4 x2, concert bass drum 4x2, toms, timpani, congas, bongos 3x2,
  anvil, brake drum, cajon, vibraphone, xylophone. Useful for breadth, not for dynamics.
- **VSCO 2 CE** (CC0): 220 percussion files, 28 timpani files.
- **Karoryfer extras** (CC0): the hand drums in Swirly (10-12 layers x4) are the best non-kit set.
- **[E-GMD](https://magenta.tensorflow.org/datasets/e-gmd)** (CC BY 4.0): 43 Roland TD-17 kits including 808 and 909 styles. Played patterns, not single hits.
- **808/909 sets with several accents:** I found none with a clear open licence.

## 6. Totals

| Set | New kicks | New snares |
|---|---|---|
| A. Counted hits, level apparently kept (rows 1-9) | 8 (7 if the marching kick repeats) | 19 (18 with sticks, 1 brushes) |
| B. Plus DrumGizmo kits with unknown counts (rows 10-12) | 12 | 22 |
| C. Plus sets with level problems or thin data (rows 13-16 and the minor packs) | 16 | 35 |
| C plus what we own | 18 | 39 |

- Set C's extras: kicks from quartertone, Salamander, cSonor and Judd Madden; snares from sandyrb 6, quartertone 2, and one each from
  Salamander, Judd Madden, CVLTIV8R, pjcohen and X-Act.
- These are counts of drums as described by their makers, corrected for the shared drums above.

## 7. Ranked shortlist

1. **Frankensnare.** 12 snares, separate mics, 4 repeats, CC0, 366 MB. Nothing else comes close for snares.
2. **Big Rusty Drums.** The best stick-and-pedal kit: kick 14x4, and deep toms.
3. **Unruly Drums.** A new snare, a kick, and wires-on/wires-off pairs.
4. **MuldjordKit and DRSKit.** 3 kicks and 2 snares with many hits. Start with the small ports.
5. **Swirly Drums.** For its 22x4 kick. The snare is brushes only.
6. **Gogodze Phu Vol II and Virtuosity.** One kick and one snare each.
7. **CrocellKit, Aasimonster, ShittyKit.** 4 kicks. Check the zip indexes before downloading 8 GB.
8. **SM Drums MegaReaper.** The un-normalised version of drums we already have. Private analysis only until the licence is confirmed.
9. **Freesound:** silkfist, then quartertone for tuning, then sandyrb.

Rows 1-3 are 1.66 GB zipped, all CC0, and give 2 new kicks and 13 new snares.

**The kick shortage is the real gap.** Even set B has only 12, so recording a few kicks ourselves would help more than another snare pack.

## 8. Not checked or not settled

- Sample rate, bit depth and processing of the Karoryfer and DrumGizmo kits. Easy to read from the files once downloaded.
- Individual Hydrogen kits (licences vary by kit), MusicRadar packs, The Metal Kick Drum samples.
- University of Iowa percussion: the site's security certificate failed here, so I did not read its terms.
- 2025-26 releases: two searches found no new open multi-layer acoustic kit. The search tool then hit its usage limit, so this is not exhaustive.
- The Cockos forum shows a bot check, so its posts were read from archive.org copies.
- `researcher.md`, which the task asked me to read first, could not be opened (outside the permitted folders).
