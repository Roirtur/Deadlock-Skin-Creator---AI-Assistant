# Effects: models, sprites, icons and portraits

Read docs/textures_icons.md. Make what reports/effects_plan.md lists for the modeler, from the reference images and in the brief's style.
- Effect models: low-poly, exported as DMX, compiled in the addon, with the same bones, attachments and animations as the original.
  Work files: `tools/names.py blend --series effects --step <name>`.
- Sprites: same size and alpha as the file they replace; a new hero-prefixed name when the original is shared.
- Ability icons and HUD portraits: made from the brief's images in the exact format of the game's files (size, alpha, padding, outline).
  A portrait the brief has no image for: leave it open and say so, the textures step renders it from the finished model.
  The skin has no model steps: the hero looks as before, so a portrait changes only if the brief shows one.
  The textures step is already done: render it now from `tools/names.py latest --step complete`.
Compile them (docs/textures_icons.md, docs/compile_pack.md) and list them in work/build_lists/images_models.txt.
Sources go to source/effects/.

Report: each one next to its reference image and next to the game's original.
