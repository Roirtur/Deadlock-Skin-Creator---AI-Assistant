# Textures and icons

## The look
1. The user's reference images decide.
2. Then the brief's "Style". "Deadlock" is the default: the look of the game's own heroes. Any other style the user names replaces it completely;
   then the style reference stays closed.
3. No style is built into this workflow. Never bring in a look from an older skin or a habit of your own.

For the Deadlock look, compare before you make anything:
- `tools/style_reference.py page all <hero> <similar heroes>` (all playable heroes in one PDF, made from the game's own files; the command gives the pages as
  images). The renders use plain light and can't show special game materials: a flat white part means that, so go by the hero card there.
- the hero's own original textures in reference/game_original/, opened as flat images.

Write down what they do with color, value (how light or dark), edges, metal and cloth, and do the same. Read values from the images; don't guess.

## Skin textures
- Bake guide maps (AO, curvature, shadow masks) in Blender Cycles from the final shapes; bake again after any shape change, or an old shadow stays.
- Make each texture set with one script (settings on top), so it can be made again after a fix.
- Check the UVs of cut faces first: they can be stretched over the whole texture.
- To bring a reference drawing onto the model: FTW3DForge Image Projector (docs/model.md "Add-ons"), then bake.
- Look at the result at game distance. Very light or very dark areas shift in game: compare with the hero's original values.
- Size: color, normal and roughness 2048, AO 512. The biggest texture in a material sets the size of all of them.

## HUD and hero-select images
- Copy size, alpha, padding and outline from the hero's own files in reference/game_images/. Seen so far: card 280x380 and vertical 120x200 (transparent),
  small icons 128x128 and 50x50; a glow icon uses opacity as brightness and has its own `.vtex` (BC7, 6 mips).
- They compile in a separate CSDK addon (`csdk.extra_addons` in skin.json): `panorama/images/heroes/`, with their PNG or PSD sources.
  `tools/compile.py` names them in `panorama/image_compiler.vdata` itself (the compiler takes images no other way) and checks the results. `tools/steps.py add csdk.extra_addons <hero>_<skin>_images`, then `tools/compile.py ... --addon <hero>_<skin>_images`.
- The game's files are called `*_psd.vtex_c`, ours compile as `*_png.vtex_c`. Rename in the build list: `<compiled name> -> <game name>`. One glow file has a
  hash in its name: copy the exact name from the game (`tools/vpk.py index --filter panorama/images/heroes/`).
- Ability icons work the same way. Replace only the hero's own files.
