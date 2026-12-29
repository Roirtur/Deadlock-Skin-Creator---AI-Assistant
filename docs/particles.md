# Particles and effect models

## Before you change anything
1. The hero's particles, decompiled, are in work/game_effects/ (step game_01_extract).
2. For every texture, material and model a system uses, check who else uses it. Shared files are never replaced (add them to `effects.never_edit`);
   change the particle that uses them instead. A hero's name in a path doesn't prove the file is only theirs.
3. Compile one decompiled system unchanged in the CSDK and compare: the content must be the same.

## Changing them
- One script per ability writes the new `.vpcf` files to source/effects/ at their game paths; `tools/compile.py --src source/effects` puts them into the addon. `tools/particles/kv3.py` reads KV3; `tools/particles/diff.py A B` shows what changed.
- New child systems and textures get new hero-prefixed names, so they can't clash with game files.
- Particle counts and caps stay at the original totals.
- Effect models: low-poly in Blender, exported as DMX, compiled in the addon. Compare their brightness with the reference in a preview render.
- A model that shows the hero itself (a ghost, a preview at a target) is made again from the skin's meshes whenever they change.
- A game file reused with a new model: check its BasicMovement gravity, or it may sink into the floor.
- `m_flMaxDrawDistance` doesn't stop a post-processing effect far away: use C_OP_SetControlPointToPlayer + C_OP_DistanceBetweenCPsToCP and the result as the
  emitter's particle count.
- Effect textures and colors follow the reference images and the brief's "Style" (docs/textures_icons.md "The look").

## Check
- Compile log 0 failed. What enemies must read is never bigger, brighter, longer or more than the original. A few plain previews next to the references.
- List the compiled files in work/build_lists/particles.txt; the test build step puts them in.
