# Sound effects

## Before choosing files
1. The game's sound events and abilities, decompiled, are in work/game_data/ (step game_01_extract).
2. `tools/sound/shared.py --skin H/S --evt work/game_data --out work/game_data/sound_map.json`: which events play each hero file, which files are shared
   (used by other heroes' events) and which are never played. Replace a shared file only with the user's explicit permission
   and write that permission in SKIN.md.
3. The originals are in `reference/game_sounds/`: targets are measured against them, and a game patch can change them.

## Checks (each run once per batch, again only if the file changed)
| Check | Limit |
|---|---|
| Enemy cues (weapon fire, whizby, footsteps, foley, enemy-heard ability sounds) | never louder, longer or with a higher peak than the original |
| No broken files | 16-bit PCM, same rate and channels as the original; true peak at most -1 dBTP; loops loop (marker set), nothing else does |
| Compile | 0 failed |
| Paths | each output replaces exactly one original game path; no shared file without written permission |
Information only (never chased): length and loudness of the other sounds vs the original. The user's ears decide the rest: every batch
ends with a listening folder.
`tools/sound/measure.py <files or folder> --skin H/S` gives length, loop, LUFS (lines under 0.4 s padded: estimates), true peak, start and last sample.

## Making the sounds
- Edit with numpy/scipy + ffmpeg: cut, fade, gain, pitch, limiter (at most 8 dB of reduction), high-pass; no identical copies
  inside a group (fixed seed). Generated sound effects are allowed for sounds, never for voice: keep the raw generations,
  the chosen take per sound (`pick.json`) and the prompts; move unused takes to the trash (`tools/trash.py`) after the release.
- Loudness and attack can conflict (limiter): report the files that miss, with numbers.
- Back up the approved folder before re-processing any file; process only the files that change.

## Into the game
- `tools/compile.py --skin H/S --src <folder with game paths> --list <files> --name <version>`: it looks up in the game which
  originals loop and gives those the WAV `smpl` loop marker. Names don't tell (`_lp`, `_loop`, `_lp_01`, and some with such a name don't loop). Without an `encoding.txt` sounds are stored as PCM.
- Then docs/compile_pack.md. After packing, check inside the VPK: decoded samples equal to the WAV, loop points set
  (`Source2Viewer-CLI -i x.vsnd_c -b DATA` prints LoopStart/LoopEnd).
