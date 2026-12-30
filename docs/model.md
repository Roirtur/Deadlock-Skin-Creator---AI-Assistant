# Model pipeline

What went wrong before and why: docs/lessons.md. `<blender>` = the path "blender" in tools/defaults.local.json.

## Rules
- Modify the hero, don't model from zero. NEVER move, rename or delete hero bones; never change hitboxes, attachments or camera values. One exception: the setup step deletes all
  `$cloth` bones and `$cloth` vertex groups, because they can crash ModelDoc.
- The working file is what `tools/names.py latest` gives. A view is missing: use the hero's own shape for it and say so. Left = the hero's own left.
- Object names: lowercase letters, digits and underscores; the original mesh names only at the final export.

## Setup
1. The hero's files are in reference/game_original/ (step game_01_extract): `vmdl/` holds the .vmdl, mesh DMX files, animation clips and materials
   (`tools/vpk.py extract --skin H/S --filter <model folder>/ --out reference/game_original/vmdl --decompile`), and the .glb comes from
   `tools/bin/s2v/Source2Viewer-CLI.exe -i <game>/citadel/pak01_dir.vpk -f <model.vmdl>_c -o <skin>/reference/game_original/ --gltf_export_format glb`.
2. Import the .glb with Blender's glTF import and compare with the mesh DMX (`tools/model/dmx_counts.py`): vertices = DMX verts, faces = DMX distinct_tris.
   Game meshes repeat some zero-area triangles; Blender keeps one of each, nothing visible is lost. Save as `source/blend/<hero>_base.blend`, never edit it.
3. Working copy: scale to the game's size (39.37; check the rest-pose bone heads against the original DMX, a small extra factor has been needed before), merge by
   distance 0.0001 only if the import has more vertices than the DMX, mark hard edges sharp before you reset the normals.
4. Reference views as locked planes (collection `reference_views`), registered to the hero (orthographic-registration).
5. `plan.md`: parts, order, triangle budget, who builds what. If views disagree: front and side decide, top only for placement, bottom only for soles.

## Methods
- KEPT: sculpt a duplicate of the body part; vertex count, UVs and weights stay the same.
- LAYERED: extracted faces + Solidify + Shrinkwrap. Body faces too coarse to cut cleanly: a new grid projected onto the body + Solidify.
- RIGID: hard parts, one bone each. Long parts across a joint get a weight blend.
- NEW: where the concept is very different from the hero's shape, new parts around the hero's own bones; the old faces they replace go.
- Watch for: non-manifold, loose, zero-area or flipped faces, unapplied transforms, unweighted vertices, more than 4 weights, bones, hitboxes or attachments
  changed, stretching and poke-through in the game animations, parts in front of the crosshair.
- The concept is a guide; a nice skin beats an exact copy.

## Two modelers
Two agents work at the same time and never in the same .blend file.
- Both start from the plan file. model_a saves in the normal series (`<hero>_v07_region_head.blend`), model_b in series b (`<hero>_b_v02_region_legs.blend`).
  New parts of model_b are all in the collection `lane_b`. Neither cuts the original meshes: faces to remove get the face attribute `drop` (true/false).
- `tools/model/merge_lanes.py -- parts` (before the fit pass) puts both together on model_a's armature and joins the `drop` marks.
- After the fit pass the shapes don't change any more. model_a makes the weights, model_b the UVs and textures, from the same fit file.
- `tools/model/merge_lanes.py -- surface` (before the export) puts UVs, materials and sharp edges of model_b's file onto model_a's meshes. It refuses if a
  vertex was moved, added or deleted.
- The open Blender window (MCP) is model_a's. model_b works in background Blender.

## Add-ons
| Add-on | Use it for | Command |
|---|---|---|
| Blender Source 2 Tools | DMX export for the game | scene export settings, then `bpy.ops.export_scene.smd` from a background Blender |
| Robust Weight Transfer | weights from the body onto new parts | `bpy.ops.object.skin_weight_transfer`, `bpy.ops.object.rwt_inpaint` |
| MeshDataTransfer | weights, UVs, shape keys between similar meshes | `bpy.ops.object.transfer_mesh_data` |
| Mio3 UV | straighten, align and pack UV islands | its `bpy.ops.uv.mio3_*` operators |
| FTW3DForge Image Projector | put a reference drawing on the model and bake it | `bpy.ops.object.setup_projection_preview`, `bpy.ops.object.bake_projection` |
| glTF 2.0 | import of the game's model | `bpy.ops.import_scene.gltf` |
| Cycles | baking AO, curvature, normals | `bpy.ops.object.bake` |

Don't use Rigify (it adds bones) or PolyQuilt (it only works by mouse).

## Weights
- Robust Weight Transfer from the body; Limit Total Weights = 4; test with the game animations in the animation test file, pointed at the newest work file.
- Delete body faces only if they are never visible in any frame (keep the ones that touch visible faces).

## Export (final stage only)
- Rename objects and collections to the original mesh names from the .vmdl (lowercase letters, digits, underscores).
- Blender Source 2 Tools: DMX, Binary 9, Model 22, one collection per original mesh, from a background Blender (the open session crashed).
- Read back bones (parents, positions), positions, UVs, weights, normals with the add-on's file reader (its DMX importer fails).
- The exporter has one material folder per scene; a mesh whose original material is in another folder needs its path set by hand.

## Into the game
- CSDK addon (`csdk.addon` in skin.json): copy the original .vmdl as the work .vmdl; remove LOD meshes and cloth proxy/chains/nodes that point at the old
  outfit; keep skeleton, hitboxes, attachments, physics and animations identical (`tools/model/check_vmdl.py`). Copy the original animation DMX files too.
- Materials: `pbr.vfx` with the settings from the hero's own .vmat; normal and roughness are separate inputs. File names must match `model.materials_regex`.
- If the CSDK can't compile the model, compile only the model in CS2 (its Workshop Tools have to be installed): the materials there are placeholders, and only
  the `.vmdl_c` comes from CS2 (`cs2.addon` in skin.json).
- `tools/model/stage_model.py` collects the compiled model + materials into a stage and checks every reference.
- LODs: ModelDoc's automatic LODs (thresholds 14 and 35 have worked), targetError 0.01, permissive = false.
