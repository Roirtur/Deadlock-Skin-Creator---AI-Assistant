# Model: UVs and textures

Start from the fit file (`tools/names.py latest --step fit`). Another agent makes the weights from the same file right now: don't add, delete
or move any vertex, and leave the vertex groups alone.
Read docs/textures_icons.md. Decide the look before you make anything: the reference images first, then the brief's "Style".
"Deadlock": look at the style reference and at the hero's own original textures (reference/game_original/) next to each other, and note in 5
lines what they do with color, light and dark, edges, metal and cloth. Your textures do the same. Another style: do what the brief says.
Unwrap the new parts, check for stretched faces, bake AO and curvature in Cycles, make color, normal and roughness (at most 2048) and AO (512).
Colors come from the reference images. Look at the result at game distance (hero about 300 pixels high) too: it must still read clearly.
Portraits the effects step left open: render them from the textured model now (docs/textures_icons.md) and add them to work/build_lists/images_models.txt.
Sources go to source/textures/. Save with `names.py blend --series b --step textures`.

Report: textured front, side, back and 3/4 renders next to the reference images, and the 5 lines.
