# Model: small fix on the finished model

For a change that keeps the meshes as they are: moving vertices of a part, its size or proportions, weights, colors, textures. The feedback is in your brief; "small" names the
step it belongs to.
- Start from the newest finished file: `tools/names.py latest --step complete`. Make the change with one script, source/scripts/small_fix_<n>.py, in background Blender,
  and save with `tools/names.py blend --step complete`. Changed textures: also their sources in source/textures/.
- It needs new, deleted or newly cut faces, or a new unwrap: change nothing, save nothing, and say so in the report. Then it is done the normal way.
- Check: the same number of vertices and faces per mesh, at most 4 weights per vertex, bones unchanged; moved parts don't poke through in idle, run and crouch.
- Export like docs/model.md "Export": rename to the original mesh names, DMX files into work/export/, read them back, save with `names.py blend --step export`, set skin.json model.blend.
  An effect model that shows the hero itself (work/game_data/hero_copies.txt) is exported again too if it shows the changed part.

Report: before and after next to the reference on one sheet, the counts, and what changed in which files.
