# Test build: everything together, into the game

The skin has no model steps: leave out 1, and in 3 only join the lists and run `tools/stage.py --empty --add <that file> --out <stage folder>`.
1. Model: docs/model.md "Into the game". Copy the original .vmdl as the work .vmdl in the skin's CSDK addon, point it at the new DMX files, take
   out LODs and cloth parts of the old outfit, keep skeleton, hitboxes, attachments, physics and animations (`tools/model/check_vmdl.py`: it must end without an error).
   Make the materials (pbr.vfx, file names skin_<part>), compile, then add ModelDoc's automatic LODs and compile again.
   Compile the effect models that show the hero too, if there are any, and list them in work/build_lists/hero_copies.txt.
2. Names: `tools/names.py build` gives the stage folder and the VPK name.
3. Stage: `tools/model/stage_model.py --out work/<stage name>_model`, then join all lists of work/build_lists/ into one file outside that folder
   and run `tools/stage.py --base work/<stage name>_model --add <that file> --out <stage folder>` (no lists: without --add).
4. `tools/refcheck.py --stage <stage folder>`: no missing file. Then `tools/vpk.py pack --stage <stage folder> --out <VPK>`.
5. `tools/install.py install --vpk <VPK>`. If Deadlock is running, say so: the user closes it first.
The CSDK can't compile the model: read its log and docs/model.md, then say what you tried.

Report: the VPK, which slot it is in, other mods that change the same files, the LOD settings, and a short list of what to look at in game.
