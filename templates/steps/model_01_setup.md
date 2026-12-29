# Model: set up and clean the hero file

Read docs/model.md. Use the files in reference/game_original/.
- Import the .glb in Blender and compare the vertex and face counts with the mesh DMX files (`tools/model/dmx_counts.py`).
  Save it as source/blend/<hero>_base.blend and never edit it. Set skin.json model.base_blend.
- Make a working copy (`tools/names.py blend --step setup`) and clean it: delete the glTF_not_exported collection, the Icosphere and all
  actions; delete all $cloth bones and $cloth vertex groups (they can crash ModelDoc; the only bones ever deleted); mark the hard edges
  sharp, then Reset Vectors on normals; armature to rest pose; the hero faces the same way as the reference views; scale the armature and
  meshes by 39.37 and apply all transforms.
- Merge by distance 0.0001 only if the import has more vertices than the DMX. Never resize, move, rename or delete any other bone.
- Look at every image of the brief and write in SKIN.md what each one shows.

Report: bones, vertices and faces before and after, and one front and one side render.
