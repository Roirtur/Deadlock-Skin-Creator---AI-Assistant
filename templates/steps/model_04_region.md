# Model: one body region

Build the region of this step as plan.md says, and nothing else.
Start file: your lane's newest region file, or the plan file if there is none yet or if the plan file is newer (file date): then the plan was changed, and
regions that stay the same are taken over from your older files. A region made again: also the newest region file, and only this region's parts are replaced.
- model_a: `tools/names.py latest --step region`, new parts in the collection `lane_a`, save with `names.py blend --step region_<name>`.
- model_b: the same commands with `--series b`, new parts in the collection `lane_b`.
Methods: KEPT (sculpt a duplicate, vertices stay the same) · LAYERED (extracted faces or a new grid + Solidify + Shrinkwrap) · RIGID (low-poly,
one bone) · NEW (new parts around the hero's own bones, when the concept is very different from the hero's shape).
Don't cut the original meshes: mark the faces your parts replace in a true/false face attribute called `drop`. The fit pass deletes them.
Object names must be different from the other lane's: start them with the region's name. Never move, add or delete bones.
Check the UVs of every cut part right away.
Then compare with the reference images from the front, side and back, and do up to 2 more rounds on what is clearly off.

Report: front, side and back renders next to the reference (without the `drop` faces), one 3/4 of the whole hero, and what is still off.
