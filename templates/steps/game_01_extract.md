# Game files: take everything out of the game once

Read docs/compile_pack.md. The other agents work from what you extract here, so nobody has to look twice.
The folder of a hero is not always its name: find the real paths in the game files, never guess.
- Only if the skin has model or effects steps: the hero model: `tools/vpk.py extract --filter <folder of model.vmdl>/ --decompile` into reference/game_original/vmdl/ (.vmdl, mesh DMX, animations,
  materials), and the model as .glb with Source2Viewer-CLI into reference/game_original/ (docs/model.md "Setup").
- scripts/abilities.vdata and soundevents/, decompiled, into work/game_data/. Find the hero's abilities there.
- Write the effect models that show the hero itself (a ghost, a preview at a target) into work/game_data/hero_copies.txt, or "none".
- Only if the skin has effects steps: the hero's own particle folders, decompiled, into work/game_effects/.
- Only if it has sounds steps: the hero's own sounds as WAV into reference/game_sounds/, and the map of who uses each file
  (`tools/sound/shared.py`) as work/game_data/sound_map.json.
- Only if it has voice steps: the hero's own voice lines, decompiled (MP3), into reference/game_voice/ (skin.json voice.originals), and their game paths, one per
  line, in source/voice/files.txt (skin.json voice.files). Files elsewhere in sounds/vo/ with the hero's name are other heroes talking: leave them.
- Only if it has model or effects steps: HUD portraits, hero-select images and ability icons of the hero, as PNG, into reference/game_images/.
Set in skin.json with `tools/steps.py set` (the mesh list with `add model.meshes <name> <name> ...`): model.vmdl, model.dir, model.work_vmdl, model.ship_as, model.meshes, model.materials_regex,
model.game_original, sounds.hero_events, sounds.hero_regex, sounds.event_prefix, voice.events, voice.game_path, voice.files, voice.originals (what applies).
With effects steps also: effects.dir work/game_effects. The real particle folders go into SKIN.md.
From now on reference/ is read-only.

Report: the real folders found, how many files of each kind, and anything missing.
