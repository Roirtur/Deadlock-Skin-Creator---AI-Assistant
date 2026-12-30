# Sounds: plan

Read docs/sound_effects.md. The originals are in reference/game_sounds/, the map of who uses them in work/game_data/sound_map.json.
- Leave out files other heroes use and files that never play.
- Measure the originals (`tools/sound/measure.py reference/game_sounds --skin <hero>/<skin>`): length, loudness, peak, and whether the game loops it. The name doesn't tell:
  write "loop" in the plan where the tool says so.
- The user's own sound files or videos, if the brief has any, decide the direction: measure them first.
Write reports/sound_plan.md from the brief's sound mood: file, ability and moment, what it should sound like, where it comes from (a prompt, or
the user's file), number of takes. Count the generations and set the limit: `tools/steps.py set sounds.generations <n>` (0 if only the user's files
are used; a sound that has to be made again later needs one more, so plan a few spare ones and say so). The tool stops there. Don't generate anything yet.

Report: the plan in a few lines per ability, the shared files left out, the number of generations.
