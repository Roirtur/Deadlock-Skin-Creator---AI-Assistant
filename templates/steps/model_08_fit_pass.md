# Model: join both halves and fit

Join the work of the two modelers (docs/model.md "Two modelers"): A = `tools/names.py latest --step region` (none: the plan file),
B = `tools/names.py latest --series b --step region` (none: nothing to join).
A region file older than the plan file (file date) doesn't count: that lane has no region any more. OUT = `tools/names.py blend --step joined`:
`<blender> --background A --python tools/model/merge_lanes.py -- parts B OUT`
Then compare the whole hero with the reference images and fix what stands out: the border between the halves, proportions, gaps, parts poking
through each other, uneven edges. Keep the outline readable (hitboxes don't change).
Delete the `drop` faces and the body faces nobody can ever see (keep the ones that touch visible faces). Save with `names.py blend --step fit`.
From here on the shapes are final: weights and textures are now made at the same time from this file.

Report: front, side, back and 3/4 renders next to the reference, and what you changed.
