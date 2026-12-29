# Model: weights

Start from the fit file (`tools/names.py latest --step fit`). Another agent makes the UVs and textures from the same file right now: don't
add, delete or move any vertex, and leave UVs and materials alone. A shape that has to change: say so in the report.
Kept and layered parts: Robust Weight Transfer from the body. Rigid parts: one bone. Then Limit Total Weights = 4 and normalize.
Make the animation test file source/blend/<hero>_anim_test.blend with the game's animations (idle, run, jump, crouch, melee, reload, every
ability cast), play them on your file, and fix stretching and poke-through. Save with `names.py blend --step weights`.

Report: a few frames of the worst poses and what still moves badly, with numbers.
