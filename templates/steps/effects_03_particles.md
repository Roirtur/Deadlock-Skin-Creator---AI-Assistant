# Effects: particles

Follow reports/effects_plan.md, ability by ability. Change the decompiled .vpcf files with one script (`tools/particles/kv3.py`;
`tools/particles/diff.py` shows what changed) and write the new files to source/effects/ at their game paths. Only renderers, textures, models, colors, sizes, counts
and new visual children change; child systems, control points and names stay. Particle caps stay at the original totals.
What enemies must read (projectiles, trails, impacts, area markers) is never bigger, brighter or longer than the original.
Effects that are always on stay attached in every animation, never make the hero look bigger than its hitbox and never dazzle or hide the
crosshair. A screen effect is one short moment, never a strobe.
Compile (`tools/compile.py --src source/effects --list work/build_lists/particles.txt --name particles`): that list names the files.

Report: a preview frame per effect next to its reference (always on: also in a run frame), limits that were hard to keep, and what to look at
in game per ability.
