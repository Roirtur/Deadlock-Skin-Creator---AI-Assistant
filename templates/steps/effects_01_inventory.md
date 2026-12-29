# Effects: plan

Read docs/particles.md. The hero's files are in work/game_effects/, work/game_data/abilities.vdata and reference/game_images/.
- For every effect idea of the brief, follow the ability to each file it uses: particle systems, effect models, materials, textures, icons.
- For each file, check who else uses it (other heroes, items, maps, menus). Shared files are never changed: add them with
  `tools/steps.py add effects.never_edit <full game path>` and change the hero's own particle that uses them instead.
- Effects that are always on, and screen effects: find how the game's own heroes do it, and write down the way with an example file.
- Take the simplest way per file: texture swap, model swap, or a .vpcf edit. No way with skin files alone: say so, never swap in something else.
- Take one of the hero's particle systems, compile it unchanged in the CSDK addon and compare it with the original.
Write reports/effects_plan.md: file, ability or "always on", what it becomes, how, shared or not. List first the models, sprites, icons and
portraits the modeler has to make, with size and alpha of the original. Don't change anything yet.

Report: the plan in a few lines per ability, the shared files, the result of the compile test, and every idea without a way.
