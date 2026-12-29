# Model: final checks and export

Join weights and textures: A = `tools/names.py latest --step weights`, B = `tools/names.py latest --series b --step textures`:
`<blender> --background A --python tools/model/merge_lanes.py -- surface B OUT`, OUT = `tools/names.py blend --step complete`.
If it refuses, one of them changed the shapes: say which mesh and stop.
Check once and fix: triangles near the original, no loose, zero-area, flipped or non-manifold faces, transforms applied, every vertex weighted
with at most 4 bones, bones and attachments unchanged. A quick look at the worst animation frames with the textures on.
Then rename objects and collections to the original mesh names from the .vmdl and export the DMX files (DMX, Binary 9, Model 22, one collection
per original mesh, background Blender) into work/export/. Read them back and compare with the originals.
An effect model that shows the hero itself (work/game_data/hero_copies.txt) is made again from these meshes and exported too.
Save with `names.py blend --step export`. Set skin.json model.blend and model.export.

Report: the checks and counts in a few lines, and a final set of plain renders.
