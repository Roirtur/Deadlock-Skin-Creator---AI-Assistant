# Steps

One short prompt per step, run by the commands in `.claude/commands/`. `<hero>` = the hero's codename, `<skin dir>` = `<hero>/<skin>`.
Everything else comes from the skin's brief.md, skin.json and SKIN.md.

## Waves and lanes
`steps.json` lists every step with its wave, its lane and what must be finished before it. `tools/steps.py` reads it and is the only
tool that changes a skin's step list.
- A **wave** ends with one stop where the user looks at everything it made and approves it.
  1 plans · 2 shapes and sounds · 3 test build · 4 release
- A **lane** is one agent working on its own files. All lanes of a wave work at the same time.

| lane | agent | does |
|---|---|---|
| model_a | skin-modeler | setup, export test, plan, its body regions, fit pass, weights, final export |
| model_b | skin-modeler | its body regions, the gun, effect models and icons, UVs and textures |
| effects | skin-effects | effects plan, particles |
| sound | skin-sound | sound plan, sounds, voice lines |
| build | skin-integrator | takes everything out of the game, compiles, makes the test build, puts it into the game, release |

Model, effects, sound and voice steps are only there when the brief asks for them. A skin without model steps keeps the hero's own model. Statuses: `todo`, `running`, `waiting for user`, `done`.

## Rules for every step
- Read first: brief.md, SKIN.md, then what the prompt names. Do only what the step names.
- **The user's images, drawings and videos decide.** Look at them before you start and again before you finish. What they show wins over
  any text and any idea of your own. Agents can't watch a video: use its frames in `reference/frames/`.
- **Style**: the brief's "Style" section. "Deadlock" (the default): the look of the game's own heroes. Look at
  `tools/style_reference.py page all <hero> <two or three similar heroes>`. Any other style: follow the brief and its images only, and
  leave the style reference closed.
- Never look at another custom skin. The guard refuses it; don't look for a way around.
- Names of work files, test builds and releases come only from `tools/names.py`. Never make up a number, never overwrite a file.
- skin.json changes only with `tools/steps.py set KEY VALUE`, lists with `add KEY VALUE [VALUE ...]`. Never touch its "steps", and don't write progress.md: the main session does both.
- Work only on your own lane's files. Something wrong in another lane's work: say so in your report.
- A fix starts from the newest file of that step and changes only what the user named. **Body regions and the gun** are one series per lane: start from the
  lane's newest region file, whatever region it is named after, so the regions built later stay in it, and change only the parts of yours. If an earlier step was redone, start from its new
  file and put your earlier work back on it: keep the scripts in `source/scripts/`, so this is quick.
- A file that step game_01_extract should have taken out is missing (the area was added later): take it out the way that prompt says.
- Steps before UVs and textures make plain meshes: no textures, no glow, no fire. What the brief wants as an effect is never put into a texture.
- Files that go into the game are listed in `work/build_lists/<area>.txt` (game paths, one per line), for the build step.
- Move old files with `tools/trash.py PATH --reason "..."`, never delete.
- End with a short report: what was made (paths), what to look at, every problem with numbers, what wasn't checked. A few plain renders
  go to `reports/renders/<step id>/`. No HTML pages, no long reports.
