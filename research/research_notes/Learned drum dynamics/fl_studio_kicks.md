# FL Studio's stock kicks (2026-12-23)

- Source: `/Applications/FL Studio 2026.app/Contents/Resources/FL/Data/Patches/Packs` (readable from the sandbox, not writable; originals untouched). About 5000 sounds.
- Format: many "wav" files are Ogg Vorbis inside a WAV wrapper (format tag 0x674F or 0x6750), so ordinary players refuse them. Others are WavPack, FLAC or plain WAV.
- `drumlab/flwav.py <folder> <out> [pattern]` converts all of them to 24 bit WAV. All 677 files with kick-like names are in `~/dev/FL Kicks` (outside the repo). Every Ogg file checked with a second decoder: same audio.
  The rest (snares!) converts the same way when needed.
- **Licence not checked.** Treat as private tests only: nothing of it goes into the repo or the plugin, and check the terms before anything learned from it ships.

## Kits with several velocities of one kick (page: `research/listen/FL Studio kicks with velocities.html`, `fl_page.py`)
"Lows gone" = time until 25-110 Hz has dropped 20 dB. Slap = 2-6 kHz in the first 11 ms against the lows.

| Kit | velocities | lows gone | slap, softest -> hardest | notes |
|---|---|---|---|---|
| Groove Bias | 12 | 50 ms | -48 -> -17 dB | every hit normalised |
| Rock (close mic) | 22 | 60 ms | -41 -> -24 | peaks -21 -> -2 dB, so loudness looks natural |
| Jayce Lewis direct 1 / 2 | 5 / 5 | 60 / 80 ms | -41 -> -14 | also overhead and room mics |
| HQ Rock | 8 | 70 ms | -46 -> -17 | room included; "kick 1" and "kick 2" are nearly the same recordings (85-100% alike) |
| HQ Metal | 8 | 100 ms | -21 -> -13 | already bright on soft hits, changes least |
| HQ Jazz | 8 | 130 ms | -45 -> -17 | |
| HQ Funk | 8 | 240 ms | -51 -> -33 | ringy |

The strength order comes from the file numbers and fits the rising slap. Not checked yet: whether a kit mixes takes or processing between layers (run `audit.py` / `stray.py` first).
Use: give each method ONE hit, untouched, and compare its guesses with the other real hits. None of these kicks was used for any setting so far.
