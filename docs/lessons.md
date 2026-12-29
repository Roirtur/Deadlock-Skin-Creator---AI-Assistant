# Lessons from earlier skins

Technical lessons only. They say how things work, never how a skin should look: the look comes from the brief and its images.

## Shared files
- **A hero's name in a path proves nothing.** A file in one hero's folder can belong to another hero, and items use hero sounds. Check every user of a file
  before replacing it: all `.vsndevts`, `abilities.vdata`, other heroes' particles, maps and menus. Do it before the first plan, not halfway.
- Some textures are drawn by many particles: replacing the texture isn't enough, every particle that draws it needs the change.
- A one-time permission for a shared file is written down with the exact file list, because it covers nothing else.
- Some files never play. The event map (`tools/sound/shared.py`) shows which ones are worth making.

## Model
- Changing the hero (KEPT, LAYERED, RIGID, NEW) keeps bones, weights and UVs valid. The concept is a guide: clean movement beats an exact fit, and the bones
  set the arm length.
- Work by body region, not by method. Where the concept is very different from the hero, build new parts; reshaping the old ones keeps the old look.
- The game's .glb usually has the right vertex count already. Merging by distance then destroys thousands of vertices. Compare with the DMX first.
- Game meshes hold exact copies of zero-area triangles; Blender keeps one of each. Compare faces with `distinct_tris`, not `tris`.
- Resetting normals removes the original hard edges: mark them sharp first.
- The DMX exporter crashed an open Blender session: export from a background Blender. The add-on's DMX importer fails on game files: read them with its file reader.
- Try the CSDK first for the model and check the compiled file for `m_animGraph2Refs`. CS2 is only the way out: it has no `pbr.vfx`, so then only the `.vmdl_c`
  comes from there.
- ModelDoc rounds angles and writes default keys when it saves again: compare .vmdl files by value (`tools/model/check_vmdl.py`).
- Automatic LODs: keep targetError 0.01 and permissive = false. Looser values make thin parts vanish.
- The head turns up to about 60 degrees against the collar in the idle. A wide stiff piece on the head tears away from the body: use overlapping parts whose
  weights go step by step from one bone to the next.
- Cloth over legs: solve the weights over the game's poses instead of guessing them by height. Look for legs poking through from above and behind too, with the
  legs in a bright color. An opening at the waist needs a closed lid inside.

## Textures
- Look at the hero's original textures before you make new ones. Values that look dark enough in Blender can look light grey in game.
- One 4096 map in a material makes all its maps 4096. 2048 (AO 512) looked the same at a quarter of the size.

## Effects
- Compile unchanged particle systems first: when they come back the same, changing them with a script is safe.
- References can be in the engine's own VPK (`game/core/pak01_dir.vpk`); `tools/refcheck.py` looks in both.
- Test builds find things previews don't.

## Sounds
- Loops need a loop marker in the WAV, or they don't loop in game (`tools/compile.py` writes it).
- Loudness and a hard start fight each other on very loud shots: report those files, don't squash them.
- Bass nobody hears: measure what the ear hears (A-weighted, also without anything under 100 Hz). Preview with the other sounds the game plays at that moment.
  A pitch that falls fast, then slowly, reads as an explosion; a flat one only as loud.
- Ask the user early to put the takes they like into a folder: mixes from those are accepted much faster than takes picked by measuring.
- Keep raw takes, the chosen take per file and the prompts. Generation limits per minute depend on the plan.

## Voice lines
- A WAV master + `encoding.txt` brings the loudness curve back. An MP3 source gets no curve; a `.vsnd` isn't a valid source.
- The MP3 encoder adds up to 2.5 dB of peak: measure the decoded compiled file, never the WAV, and lower the ceiling of single files.
- Choose the effect on short lines too (pings, names): echo and octave layers cover a larger part of a short word.
- Lowering the pitch alone blurs short names. What helps is in docs/voice_lines.md.
- Very loud originals can't keep their loudness at -1 dBTP: 1-2 LU quieter is fine.
- Lines may be up to ~130 ms longer than the event's fixed duration; events can't be edited. Keep tails inside the free space at the end of the line.

## Workspace
- Stage folders, extracted VPKs and decompiled files grow to gigabytes and can all be made again. Move them to the trash at each release.
- Keep the game originals you measured against: a patch can change them.
- Packing the same stage gives the same VPK, byte for byte. That proves a rebuild.
- A script that adds to a file builds the whole new text first and only then writes it.
